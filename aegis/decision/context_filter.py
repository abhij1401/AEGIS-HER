"""
AEGIS-HER Context Filter

Filters known benign activities to help reduce false-positive alerts.
"""

from enum import Enum
from typing import Any, Dict, Optional


class BenignActivityType(str, Enum):
    WALKING = "walking"
    RUNNING = "running"
    STANDING = "standing"
    SITTING = "sitting"
    TALKING = "talking"
    UNKNOWN = "unknown"


class ContextFilter:

    def __init__(self, confidence_threshold: float = 0.75):
        if not 0.0 <= confidence_threshold <= 1.0:
            raise ValueError("Confidence threshold must be between 0 and 1")

        self.confidence_threshold = confidence_threshold

    def evaluate(
        self,
        activity: str,
        confidence: float,
        emergency_signal: bool = False,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:

        activity = str(activity).lower().strip()
        confidence = float(confidence)

        if not 0.0 <= confidence <= 1.0:
            raise ValueError("Confidence must be between 0 and 1")

        metadata = metadata or {}

        benign_activities = {item.value for item in BenignActivityType}

        is_known_benign = activity in benign_activities
        is_high_confidence = confidence >= self.confidence_threshold

        # Never suppress an explicit emergency signal.
        if emergency_signal:
            filtered = False
            reason = "Explicit emergency signal detected"

        elif is_known_benign and is_high_confidence:
            filtered = True
            reason = "High-confidence known benign activity"

        else:
            filtered = False
            reason = "Activity requires further assessment"

        return {
            "activity": activity,
            "confidence": confidence,
            "filtered": filtered,
            "requires_review": not filtered,
            "emergency_signal": emergency_signal,
            "reason": reason,
            "metadata": metadata,
        }

    def is_benign(self, activity: str, confidence: float) -> bool:
        result = self.evaluate(activity, confidence)
        return result["filtered"]