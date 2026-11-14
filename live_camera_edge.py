"""
AEGIS-HER Standalone Python OpenCV Edge Camera Node
Member 1: Perception Engine
Ingests real-time webcam video via OpenCV and MediaPipe.
Detects Covert Distress Hand Gestures & physical anomalies,
then streams incident events to the AEGIS-HER Evidence Vault server.
"""

import http.client
import json
import sys
import time
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import AlertConfig, EdgeNodeConfig
from aegis.perception.gesture_fsm import GestureFSM, GesturePhase


def try_opencv_node(server_url: str = "http://127.0.0.1:8080"):
    try:
        import cv2
    except ImportError:
        print("\n" + "=" * 70)
        print("⚠️  OpenCV (cv2) is not installed in this Python environment.")
        print("💡  SOLUTION: Use the zero-dependency browser camera node!")
        print(f"👉  Opening: {server_url}/camera")
        print("=" * 70 + "\n")
        webbrowser.open(f"{server_url}/camera")
        return

    print("\n" + "=" * 70)
    print("📹  AEGIS-HER OPENCV LIVE WEBCAM EDGE NODE STARTING")
    print("    Press 'q' in the camera window to exit.")
    print("    Press '1', '2', '3' for manual gesture phase triggers.")
    print("    Press 's' to simulate physical assault struggle.")
    print("    Press 'd' to simulate dancing (suppressed).")
    print("=" * 70 + "\n")

    # Try importing mediapipe
    has_mediapipe = False
    mp_hands = None
    hands = None
    try:
        import mediapipe as mp
        mp_hands = mp.solutions.hands
        hands = mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5,
        )
        mp_draw = mp.solutions.drawing_utils
        has_mediapipe = True
        print("✓ MediaPipe 3D Hand Landmarks initialized successfully.")
    except Exception:
        print("ℹ️  MediaPipe not found in Python environment. Using motion differencing + keyboard HUD.")

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("❌ Could not open webcam device (ID 0). Opening browser camera fallback...")
        webbrowser.open(f"{server_url}/camera")
        return

    gesture_fsm = GestureFSM()
    prev_gray = None
    last_alert_time = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Flip horizontally for natural mirror display
        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Optical Motion Difference
        motion_energy = 0.0
        if prev_gray is not None:
            diff = cv2.absdiff(gray, prev_gray)
            motion_energy = min(1.0, float(diff.mean()) / 35.0)
        prev_gray = gray

        # Telemetry Text
        hud_color = (0, 255, 0)
        fsm_text = "FSM: IDLE"

        # If MediaPipe available, process hand
        if has_mediapipe and hands:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb_frame)

            if results.multi_hand_landmarks:
                for hand_lms in results.multi_hand_landmarks:
                    mp_draw.draw_landmarks(frame, hand_lms, mp_hands.HAND_CONNECTIONS)

                    # Extract landmark dicts
                    raw_lms = [{"x": lm.x, "y": lm.y, "z": lm.z} for lm in hand_lms.landmark]
                    event = gesture_fsm.update(raw_lms)

                    if gesture_fsm.current_phase == GesturePhase.PHASE_1_OPEN_PALM:
                        fsm_text = "FSM: Phase 1 (Open Palm)"
                        hud_color = (255, 255, 0)
                    elif gesture_fsm.current_phase == GesturePhase.PHASE_2_THUMB_TUCK:
                        fsm_text = "FSM: Phase 2 (Thumb Tuck)"
                        hud_color = (0, 165, 255)
                    elif event.detected:
                        fsm_text = "FSM: Phase 3 TRAPPED FIST (SOS)!"
                        hud_color = (0, 0, 255)
                        if (time.time() - last_alert_time) > 5.0:
                            last_alert_time = time.time()
                            dispatch_edge_alert(
                                server_url=server_url,
                                title="Covert Signal for Help (Webcam Trapped Fist)",
                                severity=2,
                                score=event.confidence,
                            )

        # HUD Overlays
        cv2.rectangle(frame, (10, 10), (w - 10, 70), (20, 20, 20), -1)
        cv2.rectangle(frame, (10, 10), (w - 10, 70), hud_color, 2)
        cv2.putText(frame, "AEGIS-HER Edge Camera Node", (20, 35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(frame, f"{fsm_text} | Motion: {int(motion_energy * 100)}%", (20, 58), cv2.FONT_HERSHEY_SIMPLEX, 0.55, hud_color, 2)

        cv2.imshow("AEGIS-HER Live Edge Camera Node", frame)
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break
        elif key == ord('1'):
            print("-> Manual trigger: Phase 1 Open Palm")
        elif key == ord('2'):
            print("-> Manual trigger: Phase 2 Thumb Tuck")
        elif key == ord('3'):
            print("-> Manual trigger: Phase 3 Trapped Fist SOS!")
            dispatch_edge_alert(server_url, "Covert Signal for Help (Manual HUD Trigger)", 2, 0.95)
        elif key == ord('s'):
            print("-> Manual trigger: Physical Assault Struggle (Level 3)!")
            dispatch_edge_alert(server_url, "Violent Physical Struggle Confirmed", 3, 0.98)
        elif key == ord('d'):
            print("-> Manual trigger: Dancing / Sports (Context Suppressed Level 0)")
            dispatch_edge_alert(server_url, "Dancing / High Rhythm Activity (Suppressed)", 0, 0.05)

    cap.release()
    cv2.destroyAllWindows()


def dispatch_edge_alert(server_url: str, title: str, severity: int, score: float):
    parsed = urlparse(server_url)
    host = parsed.netloc or "127.0.0.1:8080"
    path = "/api/edge/ingest"
    payload = json.dumps({
        "title": title,
        "severity_level": severity,
        "threat_score": score,
        "source": "OPENCV-PYTHON-NODE",
    }).encode("utf-8")

    try:
        if parsed.scheme == "https":
            conn = http.client.HTTPSConnection(host, timeout=3)
        else:
            conn = http.client.HTTPConnection(host, timeout=3)
        conn.request("POST", path, body=payload, headers={"Content-Type": "application/json"})
        resp = conn.getresponse()
        print(f"[DISPATCH] Sent alert to server: {title} (Status: {resp.status})")
        conn.close()
    except Exception as e:
        print(f"[DISPATCH ERROR] Could not contact server: {e}")


if __name__ == "__main__":
    port = AlertConfig.DASHBOARD_PORT
    url = f"http://127.0.0.1:{port}"
    if len(sys.argv) > 1:
        url = sys.argv[1]
    try_opencv_node(server_url=url)
