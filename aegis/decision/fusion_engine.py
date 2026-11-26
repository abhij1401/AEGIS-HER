
"""
AEGIS-HER Multimodal Fusion Engine

Combines normalized predictions from:
- Video
- Audio
- Gesture
- Suspicious activity

This is a decision-support prototype, not a validated
emergency detection or autonomous hardware controller.
"""

from collections import defaultdict
from datetime import datetime, timezone, timedelta
from threading import Lock


class MultimodalFusion:

    def __init__(
        self,
        window_seconds=5,
        alert_threshold=0.40,
        high_threshold=0.70
    ):
        self.window_seconds = window_seconds
        self.alert_threshold = alert_threshold
        self.high_threshold = high_threshold

        self.weights = {
            "video": 0.30,
            "audio": 0.30,
            "gesture": 0.15,
            "suspicious": 0.25
        }

        self.events = defaultdict(list)
        self.lock = Lock()

    @staticmethod
    def now():
        return datetime.now(timezone.utc)

    def normalize_risk(self, modality, label, risk_score=None):

        label = str(label).lower().strip()

        # Explicit risk scores supplied by trusted model adapters
        if risk_score is not None:
            return max(0.0, min(1.0, float(risk_score)))

        # Video model
        if modality == "video":
            if label in ("violence", "violent", "fighting"):
                return 1.0
            if label in ("nonviolence", "non-violence", "normal"):
                return 0.0

        # Suspicious activity model
        if modality == "suspicious":
            if label in ("fighting", "phone_snatching"):
                return 1.0
            if label in ("runing", "running"):
                return 0.15

        # Gesture model
        if modality == "gesture":
            if label in ("sos", "help", "emergency"):
                return 1.0

        # Audio model
        if modality == "audio":
            if label in (
                "scream", "screaming", "help",
                "distress", "emergency"
            ):
                return 0.9

        # Unknown classes are not treated as danger.
        return 0.0

    def add_prediction(
        self,
        modality,
        label,
        confidence,
        risk_score=None,
        timestamp=None,
        details=None
    ):

        if modality not in self.weights:
            raise ValueError(f"Unknown modality: {modality}")

        confidence = float(confidence)

        if not 0.0 <= confidence <= 1.0:
            raise ValueError("Confidence must be between 0 and 1")

        risk = self.normalize_risk(
            modality,
            label,
            risk_score
        )

        event_time = timestamp or self.now()

        event = {
            "modality": modality,
            "label": str(label),
            "confidence": confidence,
            "risk_score": risk,
            "timestamp": event_time,
            "details": details or {}
        }

        with self.lock:
            self.events[modality].append(event)
            self._remove_expired()

        return self.evaluate()

    def _remove_expired(self):

        cutoff = self.now() - timedelta(
            seconds=self.window_seconds
        )

        for modality in self.events:
            self.events[modality] = [
                event
                for event in self.events[modality]
                if event["timestamp"] >= cutoff
            ]

    def evaluate(self):

        with self.lock:

            self._remove_expired()

            active = {}

            for modality, predictions in self.events.items():

                if not predictions:
                    continue

                # Use the strongest recent evidence per modality.
                active[modality] = max(
                    predictions,
                    key=lambda event: (
                        event["risk_score"] *
                        event["confidence"]
                    )
                )

            if not active:
                return self._result(
                    0.0, "LOW", [], "No model evidence"
                )

            numerator = 0.0
            denominator = 0.0

            for modality, event in active.items():

                weight = self.weights[modality]

                evidence = (
                    event["risk_score"] *
                    event["confidence"]
                )

                numerator += weight * evidence
                denominator += weight

            risk = numerator / denominator if denominator else 0.0

            positive = [
                event for event in active.values()
                if event["risk_score"] >= 0.5
                and event["confidence"] >= 0.50
            ]

            # Independent modalities provide corroboration.
            corroborated = len(positive) >= 2

            if risk >= self.high_threshold and corroborated:
                level = "HIGH"
                message = "Multiple modalities indicate elevated risk"

            elif risk >= self.alert_threshold:
                level = "MEDIUM"
                message = "Potentially suspicious activity; review required"

            else:
                level = "LOW"
                message = "No strong combined risk evidence"

            return self._result(
                risk,
                level,
                list(active.values()),
                message,
                corroborated
            )

    @staticmethod
    def _result(
        risk,
        level,
        evidence,
        message,
        corroborated=False
    ):

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "risk_score": round(risk, 4),
            "risk_percentage": round(risk * 100, 2),
            "risk_level": level,
            "message": message,
            "corroborated": corroborated,
            "evidence": [
                {
                    "modality": event["modality"],
                    "label": event["label"],
                    "confidence": event["confidence"],
                    "risk_score": event["risk_score"]
                }
                for event in evidence
            ],
            "alert": level in ("MEDIUM", "HIGH"),
            "requires_human_confirmation": level in (
                "MEDIUM", "HIGH"
            ),
            "hardware_activation_authorized": False
        }
