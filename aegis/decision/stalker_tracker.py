"""
AEGIS-HER Repeated Behaviour Tracker

Tracks repeated suspicious observations over a configurable time window.
Uses temporary tracking IDs supplied by the perception layer.
"""

from datetime import datetime, timezone, timedelta
from threading import Lock
from typing import Any, Dict, Optional


class StalkerTracker:

    def __init__(
        self,
        time_window_seconds: int = 60,
        suspicion_threshold: int = 3,
    ):

        if time_window_seconds <= 0:
            raise ValueError("Time window must be positive")

        if suspicion_threshold <= 0:
            raise ValueError("Suspicion threshold must be positive")

        self.time_window_seconds = time_window_seconds
        self.suspicion_threshold = suspicion_threshold

        self.tracks: Dict[str, list] = {}
        self.lock = Lock()

    @staticmethod
    def now():
        return datetime.now(timezone.utc)

    def update(
        self,
        track_id: str,
        suspicious: bool,
        timestamp: Optional[datetime] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> dict:

        if not track_id or not str(track_id).strip():
            raise ValueError("A valid tracking ID is required")

        event_time = timestamp or self.now()

        if event_time.tzinfo is None:
            raise ValueError("Timestamp must be timezone-aware")

        event = {
            "timestamp": event_time,
            "suspicious": bool(suspicious),
            "details": details or {},
        }

        with self.lock:
            history = self.tracks.setdefault(str(track_id), [])
            history.append(event)

            self._remove_expired(event_time)

            current_history = self.tracks.get(str(track_id), [])

            suspicious_count = sum(
                item["suspicious"] for item in current_history
            )

            repeated = (
                suspicious_count >= self.suspicion_threshold
            )

            return {
                "track_id": str(track_id),
                "observations": len(current_history),
                "suspicious_observations": suspicious_count,
                "repeated_suspicious_activity": repeated,
                "requires_review": repeated,
                "risk_signal": (
                    "REPEATED_SUSPICIOUS_ACTIVITY"
                    if repeated else "INSUFFICIENT_EVIDENCE"
                ),
                "hardware_activation_authorized": False,
            }

    def _remove_expired(self, reference_time: Optional[datetime] = None):

        reference_time = reference_time or self.now()

        cutoff = reference_time - timedelta(
            seconds=self.time_window_seconds
        )

        for track_id in list(self.tracks.keys()):

            self.tracks[track_id] = [
                event
                for event in self.tracks[track_id]
                if event["timestamp"] >= cutoff
            ]

            if not self.tracks[track_id]:
                del self.tracks[track_id]

    def get_status(self, track_id: str) -> dict:

        with self.lock:
            self._remove_expired()

            history = self.tracks.get(str(track_id), [])

            count = sum(
                event["suspicious"] for event in history
            )

            return {
                "track_id": str(track_id),
                "observations": len(history),
                "suspicious_observations": count,
                "repeated_suspicious_activity": (
                    count >= self.suspicion_threshold
                ),
            }

    def reset(self, track_id: Optional[str] = None):

        with self.lock:
            if track_id is None:
                self.tracks.clear()
            else:
                self.tracks.pop(str(track_id), None)