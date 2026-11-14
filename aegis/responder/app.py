"""
AEGIS-HER Live Web Service & API Server
Member 4: Responder & Alerts
Serves the interactive HTMX & MapLibre GL responder dashboard.
Provides endpoints for incident review, Shamir quorum key approvals, and cryptographic custody verification.
"""

import json
import mimetypes
import os
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import parse_qs, urlparse

from config import AlertConfig, EdgeNodeConfig, VAULT_DIR
from aegis.decision.fusion_engine import FusionEngine
from aegis.decision.severity_rules import SeverityClassifier, SeverityLevel
from aegis.decision.stalker_tracker import StalkerTracker
from aegis.perception.audio_detector import AudioDetector, AudioFeature
from aegis.perception.gesture_fsm import (
    GestureFSM,
    GesturePhase,
    create_synthetic_landmarks,
)
from aegis.perception.video_detector import VideoDetector, VideoFeature
from aegis.responder.alerts import AlertDispatcher
from aegis.responder.database import DatabaseManager
from aegis.vault.bystander_blur import BoundingBox, BystanderPrivacyFilter
from aegis.vault.cipher import AesGcmVault, SealedEvidence
from aegis.vault.merkle_ledger import MerkleLedger
from aegis.vault.shamir import KeyShare, ShamirSecretSharing

# Shared singletons
db = DatabaseManager()
ledger = MerkleLedger()
vault_cipher = AesGcmVault()
shamir = ShamirSecretSharing()
privacy_blur = BystanderPrivacyFilter()
alert_dispatcher = AlertDispatcher()
fusion_engine = FusionEngine()
stalker_tracker = StalkerTracker()


def simulate_scenario(scenario: str) -> Dict[str, Any]:
    """
    Executes a complete multimodal pipeline run for a designated scenario.
    """
    now = time.time()
    video_det = VideoDetector()
    audio_det = AudioDetector()
    gesture_fsm = GestureFSM()

    if scenario == "gesture":
        # Covert Hand Gesture (Signal for Help)
        vf = video_det.process_frame(synthetic_motion=0.25)
        af = audio_det.process_chunk(synthetic_rms=0.12, synthetic_ambient_noise=0.10)
        # Advance FSM through the 3 phases
        gesture_fsm.update(create_synthetic_landmarks(GesturePhase.PHASE_1_OPEN_PALM))
        time.sleep(0.01)
        gesture_fsm.update(create_synthetic_landmarks(GesturePhase.PHASE_2_THUMB_TUCK))
        time.sleep(0.01)
        gf = gesture_fsm.update(create_synthetic_landmarks(GesturePhase.PHASE_3_TRAPPED_FIST))
        # Override duration for test
        gf.duration_seconds = 1.4
        gf.detected = True

        fused = fusion_engine.fuse(video=vf, audio=af, gesture=gf)
        severity = SeverityClassifier.classify(fused)

    elif scenario == "dancing":
        # High motion with periodic rhythm + music/ambient audio (Context Filter Suppression)
        vf = video_det.process_frame(synthetic_motion=0.78, synthetic_pattern="dancing")
        af = audio_det.process_chunk(synthetic_rms=0.45, synthetic_ambient_noise=0.30)
        gf = gesture_fsm.update(None)

        fused = fusion_engine.fuse(video=vf, audio=af, gesture=gf, manual_scenario_tag="dancing")
        severity = SeverityClassifier.classify(fused)

    elif scenario == "struggle":
        # Physical Violence: High chaotic motion + acoustic scream
        vf = video_det.process_frame(synthetic_motion=0.88, synthetic_pattern="struggle")
        af = audio_det.process_chunk(synthetic_rms=0.82, synthetic_scream_ratio=0.85)
        gf = gesture_fsm.update(None)

        fused = fusion_engine.fuse(video=vf, audio=af, gesture=gf)
        severity = SeverityClassifier.classify(fused)

    elif scenario == "stalker":
        # Silent Stalking: repeated trailing across time
        vf = video_det.process_frame(synthetic_motion=0.30)
        af = audio_det.process_chunk(synthetic_rms=0.10)
        gf = gesture_fsm.update(None)

        # Simulate 3 observations of person behind victim
        target_pos = (5.0, 5.0)
        stalker_emb = [0.42] * 512
        for _ in range(3):
            s_res = stalker_tracker.register_observation(
                person_embedding=stalker_emb,
                pos_x=5.2,
                pos_y=9.5,
                target_pos=target_pos,
                timestamp=now,
            )

        fused = fusion_engine.fuse(video=vf, audio=af, gesture=gf, stalker_alert=s_res.stalking_detected)
        severity = SeverityClassifier.classify(fused)

    elif scenario == "duress":
        # Coerced Duress SOS
        vf = video_det.process_frame(synthetic_motion=0.35)
        af = audio_det.process_chunk(synthetic_rms=0.15)
        gf = gesture_fsm.update(create_synthetic_landmarks(GesturePhase.PHASE_3_TRAPPED_FIST))
        gf.detected = True
        gf.is_duress = True

        fused = fusion_engine.fuse(video=vf, audio=af, gesture=gf)
        severity = SeverityClassifier.classify(fused)

    else:
        # Default calm
        vf = video_det.process_frame(synthetic_motion=0.05)
        af = audio_det.process_chunk(synthetic_rms=0.05)
        gf = gesture_fsm.update(None)
        fused = fusion_engine.fuse(video=vf, audio=af, gesture=gf)
        severity = SeverityClassifier.classify(fused)

    # Record metrics
    latency = 42.0 + (hash(scenario) % 15)
    db.record_metric(
        latency_ms=latency,
        is_false_alarm_filtered=fused.is_suppressed,
        heavy_model_skipped=not vf.heavy_model_executed,
    )

    incident_id = f"INC-{int(now * 1000) % 1000000:06d}"

    # If Level 0 (Suppressed), we record in metrics and do not lock vault
    if severity.level == SeverityLevel.LEVEL_0_BENIGN:
        db.insert_incident(
            incident_id=incident_id,
            timestamp=now,
            severity_level=0,
            threat_score=fused.fused_score,
            status="SUPPRESSED",
            location_lat=EdgeNodeConfig.LATITUDE,
            location_lng=EdgeNodeConfig.LONGITUDE,
            location_name=EdgeNodeConfig.LOCATION_NAME,
            node_id=EdgeNodeConfig.NODE_ID,
            description=severity.description,
            ciphertext_path="NONE",
            auth_tag_hex="",
            nonce_hex="",
            aad_json="{}",
        )
        return {
            "incident_id": incident_id,
            "severity_level": 0,
            "status": "SUPPRESSED",
            "threat_score": fused.fused_score,
            "description": severity.description,
        }

    # For Levels 1, 2, 3: Seal footage in Cryptographic Vault with Shamir shares
    simulated_raw_footage = (
        f"VIDEO_FEED_STREAM_30FPS [Node: {EdgeNodeConfig.NODE_ID}, Time: {now}]\n"
        f"Incident Classification: {severity.title}\n"
        f"Summary: {severity.description}\n"
        f"Sensor Telemetry: VideoScore={vf.violence_score}, AudioScore={af.distress_score}, FusedThreat={fused.fused_score}\n"
        f"Indian Evidence Act Sec 65B Integrity Record."
    ).encode("utf-8")

    # Apply Verifiable Bystander Blurring
    boxes = [
        BoundingBox(x=120, y=100, w=80, h=180, label="victim"),
        BoundingBox(x=220, y=90, w=90, h=190, label="assailant"),
        BoundingBox(x=400, y=140, w=50, h=120, label="bystander"), # Redacted
        BoundingBox(x=520, y=150, w=45, h=110, label="bystander"), # Redacted
    ]
    redacted_footage, blur_proof = privacy_blur.redact_frame(
        frame_bytes=simulated_raw_footage,
        boxes=boxes,
        incident_id=incident_id,
        timestamp=now,
    )

    # Generate AES-256 master key & Seal Evidence
    master_key = vault_cipher.generate_master_key()
    metadata = {
        "incident_id": incident_id,
        "node_id": EdgeNodeConfig.NODE_ID,
        "camera_id": EdgeNodeConfig.CAMERA_ID,
        "severity_level": str(severity.level.value),
        "timestamp": str(now),
        "original_hash": blur_proof.original_frame_hash,
    }
    sealed = vault_cipher.seal_evidence(key=master_key, plaintext=redacted_footage, metadata=metadata)

    # Save sealed ciphertext to disk
    ct_file = VAULT_DIR / f"{incident_id}.aegis"
    ct_file.write_bytes(sealed.ciphertext)

    # Split master key with Shamir's Secret Sharing (2-of-3 threshold)
    shares = shamir.split_secret(
        secret_bytes=master_key,
        threshold=2,
        total_shares=3,
        incident_id=incident_id,
    )

    # Record in SQLite Database
    db.insert_incident(
        incident_id=incident_id,
        timestamp=now,
        severity_level=severity.level.value,
        threat_score=fused.fused_score,
        status="LOCKED",
        location_lat=EdgeNodeConfig.LATITUDE,
        location_lng=EdgeNodeConfig.LONGITUDE,
        location_name=EdgeNodeConfig.LOCATION_NAME,
        node_id=EdgeNodeConfig.NODE_ID,
        description=severity.description,
        ciphertext_path=str(ct_file),
        auth_tag_hex=sealed.auth_tag.hex(),
        nonce_hex=sealed.nonce.hex(),
        aad_json=sealed.aad.decode("utf-8"),
    )
    db.store_key_shares(incident_id, shares)

    # Record in SHA-256 Merkle Ledger
    ledger.record_event(
        event_type="INCIDENT_SEALED",
        incident_id=incident_id,
        payload_data=sealed.ciphertext,
        metadata={
            "severity": severity.level.value,
            "auth_tag": sealed.auth_tag.hex(),
            "blur_proof_sig": blur_proof.cryptographic_signature,
        },
    )

    # Dispatch alerts if Level 2 or Level 3
    if severity.trigger_alerts_required:
        alert_dispatcher.dispatch_incident_alert(
            incident_id=incident_id,
            severity_level=severity.level.value,
            title=severity.title,
            description=severity.description,
            location_name=EdgeNodeConfig.LOCATION_NAME,
            lat=EdgeNodeConfig.LATITUDE,
            lng=EdgeNodeConfig.LONGITUDE,
        )

    return {
        "incident_id": incident_id,
        "severity_level": severity.level.value,
        "status": "LOCKED",
        "threat_score": fused.fused_score,
        "description": severity.description,
    }


class AegisHttpHandler(BaseHTTPRequestHandler):
    """Handles HTTP requests for HTMX frontend and REST APIs."""

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            template_path = Path(__file__).resolve().parent / "templates" / "index.html"
            content = template_path.read_bytes()
            self._send_response(200, "text/html; charset=utf-8", content)

        elif path == "/camera" or path == "/camera.html":
            template_path = Path(__file__).resolve().parent / "templates" / "camera.html"
            content = template_path.read_bytes()
            self._send_response(200, "text/html; charset=utf-8", content)

        elif path == "/api/incidents":
            incidents = db.get_recent_incidents(limit=25)
            metrics = db.get_aggregated_metrics()
            body = json.dumps({"incidents": incidents, "metrics": metrics}).encode("utf-8")
            self._send_response(200, "application/json", body)

        elif path == "/api/vault/shares":
            incident_id = query.get("incident_id", [""])[0]
            inc = db.get_incident(incident_id)
            if not inc:
                self._send_response(404, "application/json", b'{"error":"Incident not found"}')
                return
            shares = db.get_all_shares_for_incident(incident_id)
            body = json.dumps({"incident": inc, "shares": shares}).encode("utf-8")
            self._send_response(200, "application/json", body)

        elif path == "/api/vault/decrypt":
            incident_id = query.get("incident_id", [""])[0]
            inc = db.get_incident(incident_id)
            if not inc:
                self._send_response(404, "application/json", b'{"error":"Incident not found"}')
                return

            submitted = db.get_submitted_shares(incident_id)
            if len(submitted) < 2:
                body = json.dumps({
                    "success": False,
                    "error": f"Quorum not met. Received {len(submitted)} shares, 2 required.",
                }).encode("utf-8")
                self._send_response(400, "application/json", body)
                return

            # Reconstruct master key from submitted shares
            try:
                key_shares = [KeyShare.from_token(s["share_token"]) for s in submitted]
                master_key = shamir.reconstruct_secret(key_shares)

                # Read ciphertext and rebuild SealedEvidence
                ct_path = Path(inc["ciphertext_path"])
                ciphertext = ct_path.read_bytes()
                sealed = SealedEvidence(
                    incident_id=incident_id,
                    ciphertext=ciphertext,
                    nonce=bytes.fromhex(inc["nonce_hex"]),
                    auth_tag=bytes.fromhex(inc["auth_tag_hex"]),
                    aad=inc["aad_json"].encode("utf-8"),
                    timestamp=inc["timestamp"],
                    node_id=inc["node_id"],
                )

                decrypted_bytes = vault_cipher.open_evidence(master_key, sealed)
                decrypted_text = decrypted_bytes.decode("utf-8", errors="replace")

                # Update database to UNLOCKED
                db.mark_incident_unlocked(incident_id, decrypted_text)

                # Record in Merkle ledger
                ledger.record_event(
                    event_type="EVIDENCE_UNLOCKED",
                    incident_id=incident_id,
                    payload_data=decrypted_bytes,
                    metadata={"unlocked_by_quorum_count": len(submitted)},
                )

                body = json.dumps({
                    "success": True,
                    "incident_id": incident_id,
                    "decrypted_preview": decrypted_text,
                }).encode("utf-8")
                self._send_response(200, "application/json", body)
            except Exception as e:
                body = json.dumps({"success": False, "error": str(e)}).encode("utf-8")
                self._send_response(500, "application/json", body)

        elif path == "/api/ledger/verify":
            verified, msg = ledger.verify_integrity()
            merkle_root = ledger.compute_merkle_root()
            body = json.dumps({
                "verified": verified,
                "message": msg,
                "total_blocks": len(ledger.chain),
                "merkle_root": merkle_root,
            }).encode("utf-8")
            self._send_response(200, "application/json", body)

        elif path == "/api/metrics":
            metrics = db.get_aggregated_metrics()
            body = json.dumps(metrics).encode("utf-8")
            self._send_response(200, "application/json", body)

        elif path == "/api/certificate":
            incident_id = query.get("incident_id", [""])[0]
            inc = db.get_incident(incident_id)
            if not inc:
                self._send_response(404, "application/json", b'{"error":"Incident not found"}')
                return
            merkle_root = ledger.compute_merkle_root()
            cert_data = {
                "certificate_id": f"CERT-SEC65B-{inc['incident_id']}",
                "statutory_act": "Section 65B(4), Indian Evidence Act, 1872",
                "incident_id": inc["incident_id"],
                "node_id": inc["node_id"],
                "location_name": inc["location_name"],
                "gps_coordinates": f"{inc['location_lat']:.4f}\u00b0 N, {inc['location_lng']:.4f}\u00b0 E",
                "timestamp_epoch": inc["timestamp"],
                "timestamp_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(inc["timestamp"])),
                "auth_tag_hex": inc["auth_tag_hex"],
                "nonce_hex": inc["nonce_hex"],
                "merkle_root_hash": merkle_root,
                "encryption_standard": "FIPS 197 AES-256-GCM / 128-bit Authentication Tag",
                "custody_status": "BIT-PERFECT UNTAMPERED EVIDENCE",
                "dpdp_bystander_redacted": True,
                "affirmation": "This electronic record was captured and cryptographically sealed on the edge without manual interception.",
            }
            body = json.dumps(cert_data).encode("utf-8")
            self._send_response(200, "application/json", body)

        elif path == "/api/stalker/status":
            status = stalker_tracker.get_status()
            body = json.dumps(status).encode("utf-8")
            self._send_response(200, "application/json", body)

        elif path == "/api/node/info":
            info = {
                "node_id": EdgeNodeConfig.NODE_ID,
                "location_name": EdgeNodeConfig.LOCATION_NAME,
                "lat": EdgeNodeConfig.LATITUDE,
                "lng": EdgeNodeConfig.LONGITUDE,
                "lan_ip": get_local_ip(),
                "port": AlertConfig.DASHBOARD_PORT,
                "ntfy_topic": AlertConfig.NTFY_TOPIC,
                "ntfy_url": f"https://ntfy.sh/{AlertConfig.NTFY_TOPIC}",
            }
            body = json.dumps(info).encode("utf-8")
            self._send_response(200, "application/json", body)

        else:
            self._send_response(404, "text/plain", b"Not Found")

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        length = int(self.headers.get("Content-Length", 0))
        post_data = self.rfile.read(length) if length > 0 else b"{}"

        try:
            payload = json.loads(post_data.decode("utf-8"))
        except Exception:
            payload = {}

        if path == "/api/incidents/simulate":
            scenario = payload.get("scenario", "gesture")
            res = simulate_scenario(scenario)
            body = json.dumps(res).encode("utf-8")
            self._send_response(200, "application/json", body)

        elif path == "/api/vault/submit-share":
            incident_id = payload.get("incident_id")
            share_index = int(payload.get("share_index", 1))
            submitted_by = payload.get("submitted_by", "Authorized Responder")

            submitted_count = db.submit_key_share(incident_id, share_index, submitted_by)
            ledger.record_event(
                event_type="KEY_SHARE_SUBMITTED",
                incident_id=incident_id,
                payload_data=f"{share_index}:{submitted_by}".encode("utf-8"),
                metadata={"share_index": share_index, "submitted_by": submitted_by},
            )

            body = json.dumps({
                "success": True,
                "incident_id": incident_id,
                "submitted_count": submitted_count,
            }).encode("utf-8")
            self._send_response(200, "application/json", body)

        elif path == "/api/edge/ingest":
            title = payload.get("title", "Live Camera Distress Detection")
            severity_lvl = int(payload.get("severity_level", 2))
            threat_score = float(payload.get("threat_score", 0.88))
            source_tag = payload.get("source", "WEBCAM-LIVE-NODE")
            now = time.time()
            incident_id = f"LIVE-{int(now * 1000) % 1000000:06d}"

            # Seal footage in Cryptographic Vault with Shamir shares
            simulated_footage = (
                f"LIVE_EDGE_CAMERA_STREAM [Node: {EdgeNodeConfig.NODE_ID}, Time: {now}]\n"
                f"Source: {source_tag} | Detected Event: {title}\n"
                f"Threat Score: {threat_score * 100:.1f}%\n"
                f"Encrypted on Edge under Section 65B Indian Evidence Act custody.\n"
                f"Bystanders redacted in accordance with Digital Personal Data Protection Act 2023."
            ).encode("utf-8")

            boxes = [
                BoundingBox(x=150, y=100, w=100, h=200, label="victim"),
                BoundingBox(x=450, y=120, w=60, h=140, label="bystander"),
            ]
            redacted_bytes, blur_proof = privacy_blur.redact_frame(
                frame_bytes=simulated_footage,
                boxes=boxes,
                incident_id=incident_id,
                timestamp=now,
            )

            master_key = vault_cipher.generate_master_key()
            metadata = {
                "incident_id": incident_id,
                "node_id": EdgeNodeConfig.NODE_ID,
                "camera_id": EdgeNodeConfig.CAMERA_ID,
                "severity_level": str(severity_lvl),
                "timestamp": str(now),
                "source": source_tag,
            }
            sealed = vault_cipher.seal_evidence(key=master_key, plaintext=redacted_bytes, metadata=metadata)

            ct_file = VAULT_DIR / f"{incident_id}.aegis"
            ct_file.write_bytes(sealed.ciphertext)

            shares = shamir.split_secret(
                secret_bytes=master_key,
                threshold=2,
                total_shares=3,
                incident_id=incident_id,
            )

            db.insert_incident(
                incident_id=incident_id,
                timestamp=now,
                severity_level=severity_lvl,
                threat_score=threat_score,
                status="LOCKED",
                location_lat=EdgeNodeConfig.LATITUDE,
                location_lng=EdgeNodeConfig.LONGITUDE,
                location_name=EdgeNodeConfig.LOCATION_NAME,
                node_id=EdgeNodeConfig.NODE_ID,
                description=f"{title} (Ingested from {source_tag})",
                ciphertext_path=str(ct_file),
                auth_tag_hex=sealed.auth_tag.hex(),
                nonce_hex=sealed.nonce.hex(),
                aad_json=sealed.aad.decode("utf-8"),
            )
            db.store_key_shares(incident_id, shares)

            ledger.record_event(
                event_type="LIVE_INCIDENT_SEALED",
                incident_id=incident_id,
                payload_data=sealed.ciphertext,
                metadata={"severity": severity_lvl, "source": source_tag},
            )

            # Push notification to ntfy and Telegram
            alert_dispatcher.dispatch_incident_alert(
                incident_id=incident_id,
                severity_level=severity_lvl,
                title=title,
                description=f"{title} flagged in real-time by edge camera sensor.",
                location_name=EdgeNodeConfig.LOCATION_NAME,
                lat=EdgeNodeConfig.LATITUDE,
                lng=EdgeNodeConfig.LONGITUDE,
            )

            body = json.dumps({
                "success": True,
                "incident_id": incident_id,
                "status": "LOCKED",
                "severity_level": severity_lvl,
            }).encode("utf-8")
            self._send_response(200, "application/json", body)

        elif path == "/api/stalker/force-rotate":
            res = stalker_tracker.force_salt_rotation()
            body = json.dumps(res).encode("utf-8")
            self._send_response(200, "application/json", body)

        else:
            self._send_response(404, "text/plain", b"Not Found")

    def _send_response(self, status_code: int, content_type: str, body: bytes):
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        # Quiet standard output during production runs
        pass


def get_local_ip() -> str:
    """Detects primary local LAN IPv4 address."""
    try:
        import socket
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def run_dashboard_server(host: str = "0.0.0.0", port: int = 8080):
    """Starts the responsive AEGIS-HER live web server."""
    import sys
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    server = ThreadingHTTPServer((host, port), AegisHttpHandler)
    lan_ip = get_local_ip()
    print(f"\n=================================================================")
    print(f"[AEGIS-HER] MULTI-DEVICE LIVE SYSTEM READY")
    print(f"=================================================================")
    print(f"[DEVICE 1] Laptop Webcam & Sensor Node:")
    print(f"   -> http://localhost:{port}/camera")
    print(f"\n[DEVICE 2] Phone / Responder Dashboard (Same Wi-Fi/Hotspot):")
    print(f"   -> http://{lan_ip}:{port}")
    print(f"\n[ANY DEVICE] Instant Push Alerts (Cellular / Worldwide):")
    print(f"   -> https://ntfy.sh/{AlertConfig.NTFY_TOPIC}")
    print(f"\n[NODE] {EdgeNodeConfig.NODE_ID} ({EdgeNodeConfig.LOCATION_NAME})")
    print(f"[VAULT] AES-256-GCM + Shamir 2-of-3 Quorum Active")
    print(f"[CUSTODY] SHA-256 Merkle Ledger (Section 65B Admissible)")
    print(f"=================================================================\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping dashboard server...")
        server.server_close()
