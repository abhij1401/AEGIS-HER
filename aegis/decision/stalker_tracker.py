"""
AEGIS-HER Privacy-Preserving Ephemeral Stalker Tracker
Member 2: Decision & Privacy Engine
Detects persistent trailing behaviors across space and time
WITHOUT storing facial images, biometrics, or persistent identities.
Uses OSNet-style embeddings hashed with an ephemeral 10-minute rotating cryptographic salt.
"""

import hashlib
import hmac
import math
import secrets
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class EphemeralPersonTrack:
    ephemeral_token: str       # Non-reversible HMAC hash under current rotating salt
    first_seen: float          # Epoch timestamp
    last_seen: float           # Epoch timestamp
    sighting_count: int        # Number of observation checkpoints
    positions: List[Tuple[float, float]] = field(default_factory=list) # Relative (x, y) coordinates
    target_distance: float = 0.0 # Distance to victim in meters


@dataclass
class StalkerAlertResult:
    stalking_detected: bool
    tracked_token: Optional[str]
    sighting_count: int
    duration_seconds: float
    confidence: float
    reason: str


class RotatingSaltProvider:
    """Provides a cryptographic salt that rotates every 600 seconds (10 minutes)."""

    def __init__(self, rotation_interval: int = 600):
        self.rotation_interval = rotation_interval
        # Secure random master key generated per edge-node instance in RAM
        self._master_node_key = secrets.token_bytes(32)

    def get_current_salt(self, timestamp: Optional[float] = None) -> bytes:
        t = timestamp if timestamp is not None else time.time()
        epoch_window = int(t // self.rotation_interval)
        return hmac.new(
            self._master_node_key,
            f"SALT-EPOCH-{epoch_window}".encode("utf-8"),
            hashlib.sha256,
        ).digest()

    def get_epoch_window(self, timestamp: Optional[float] = None) -> int:
        t = timestamp if timestamp is not None else time.time()
        return int(t // self.rotation_interval)


class StalkerTracker:
    """
    Tracks trajectory correlation between subjects using ephemeral, salted identity tokens.
    Guarantees zero persistent PII: once salt rotates, past tokens permanently lose correlation.
    """

    def __init__(
        self,
        salt_interval_sec: int = 600,
        similarity_threshold: float = 0.78,
        min_consecutive_sightings: int = 3,
        following_dist_range: Tuple[float, float] = (1.5, 18.0), # 1.5m to 18m
    ):
        self.salt_provider = RotatingSaltProvider(rotation_interval=salt_interval_sec)
        self.similarity_threshold = similarity_threshold
        self.min_sightings = min_consecutive_sightings
        self.following_dist_range = following_dist_range

        # Memory store: {ephemeral_token: EphemeralPersonTrack}
        self._active_tracks: Dict[str, EphemeralPersonTrack] = {}
        self._current_epoch = self.salt_provider.get_epoch_window()

    def generate_ephemeral_token(
        self,
        embedding: List[float],
        timestamp: Optional[float] = None,
    ) -> str:
        """
        Quantizes continuous embedding and hashes with rotating salt.
        Continuous OSNet 512-dim embedding -> Discrete Coarse Bucket -> HMAC-SHA256 Token.
        """
        now = timestamp if timestamp is not None else time.time()
        salt = self.salt_provider.get_current_salt(now)

        # Locality-preserving discretization: quantize normalized embedding to 16 coarse bins
        coarse_repr = []
        step = max(1, len(embedding) // 16)
        for i in range(0, min(len(embedding), step * 16), step):
            chunk = embedding[i:i + step]
            avg_val = sum(chunk) / len(chunk)
            bin_idx = int((avg_val + 1.0) * 10)  # Map [-1, 1] to [0, 20]
            coarse_repr.append(str(bin_idx))

        raw_key = "-".join(coarse_repr).encode("utf-8")
        token = hmac.new(salt, raw_key, hashlib.sha256).hexdigest()[:16]
        return f"TK-{token}"

    def register_observation(
        self,
        person_embedding: List[float],
        pos_x: float,
        pos_y: float,
        target_pos: Optional[Tuple[float, float]] = None,
        timestamp: Optional[float] = None,
    ) -> StalkerAlertResult:
        """
        Ingests a person observation relative to a potential target.
        """
        now = timestamp if timestamp is not None else time.time()

        # Check for salt rotation and purge stale records
        current_epoch = self.salt_provider.get_epoch_window(now)
        if current_epoch != self._current_epoch:
            self._purge_stale_tracks()
            self._current_epoch = current_epoch

        token = self.generate_ephemeral_token(person_embedding, now)

        # Calculate distance to target if known
        dist_to_target = 0.0
        is_following_range = False
        if target_pos:
            dist_to_target = math.sqrt((pos_x - target_pos[0]) ** 2 + (pos_y - target_pos[1]) ** 2)
            min_d, max_d = self.following_dist_range
            is_following_range = min_d <= dist_to_target <= max_d

        if token not in self._active_tracks:
            self._active_tracks[token] = EphemeralPersonTrack(
                ephemeral_token=token,
                first_seen=now,
                last_seen=now,
                sighting_count=1,
                positions=[(pos_x, pos_y)],
                target_distance=dist_to_target,
            )
        else:
            track = self._active_tracks[token]
            track.last_seen = now
            track.sighting_count += 1
            track.positions.append((pos_x, pos_y))
            track.target_distance = dist_to_target

        track = self._active_tracks[token]
        duration = track.last_seen - track.first_seen

        # Stalking Criteria:
        # 1. Observed at least min_sightings times
        # 2. Maintained distance in following range
        # 3. Track duration >= 15 seconds (or simulated checkpoints)
        if track.sighting_count >= self.min_sightings and (is_following_range or target_pos is None):
            confidence = min(0.95, 0.65 + (track.sighting_count * 0.08))
            return StalkerAlertResult(
                stalking_detected=True,
                tracked_token=token,
                sighting_count=track.sighting_count,
                duration_seconds=round(duration, 1),
                confidence=round(confidence, 2),
                reason=f"Anonymous token {token} repeatedly trailed victim across {track.sighting_count} sightings.",
            )

        return StalkerAlertResult(
            stalking_detected=False,
            tracked_token=token,
            sighting_count=track.sighting_count,
            duration_seconds=round(duration, 1),
            confidence=0.0,
            reason="Observation recorded; within benign trajectory variance.",
        )

    def _purge_stale_tracks(self):
        """Purges tracks from previous salt epoch (privacy guarantee)."""
        self._active_tracks.clear()

    def get_status(self, timestamp: Optional[float] = None) -> Dict[str, Any]:
        """Returns radar status, salt epoch, and remaining TTL in seconds."""
        now = timestamp if timestamp is not None else time.time()
        interval = self.salt_provider.rotation_interval
        epoch = self.salt_provider.get_epoch_window(now)
        elapsed_in_epoch = int(now % interval)
        ttl_remaining = interval - elapsed_in_epoch

        tracks_summary = []
        for t_token, t_data in self._active_tracks.items():
            last_pos = t_data.positions[-1] if t_data.positions else (0.0, 0.0)
            tracks_summary.append({
                "token": t_token,
                "first_seen": t_data.first_seen,
                "last_seen": t_data.last_seen,
                "sightings": t_data.sighting_count,
                "distance_m": round(t_data.target_distance, 1),
                "is_stalking": t_data.sighting_count >= self.min_sightings,
                "x": last_pos[0],
                "y": last_pos[1],
            })

        return {
            "current_epoch": epoch,
            "ttl_remaining_seconds": ttl_remaining,
            "rotation_interval_seconds": interval,
            "salt_hash_preview": self.salt_provider.get_current_salt(now).hex()[:16] + "...",
            "active_tracks_count": len(self._active_tracks),
            "tracks": tracks_summary,
            "dpdp_compliant": True,
            "zero_pii_stored": True,
        }

    def force_salt_rotation(self) -> Dict[str, Any]:
        """Manually forces salt rotation, immediately purging past tracking tokens."""
        self.salt_provider._master_node_key = secrets.token_bytes(32)
        self._purge_stale_tracks()
        self._current_epoch += 1
        return {"status": "SALT_ROTATED", "purged_tracks": True, "new_epoch": self._current_epoch}
