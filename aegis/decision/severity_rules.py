"""
AEGIS-HER Severity Rules

Converts normalized risk scores into severity levels.
"""


class SeverityRules:

    LEVELS = ("LOW", "MEDIUM", "HIGH", "CRITICAL")

    def __init__(
        self,
        medium_threshold: float = 0.40,
        high_threshold: float = 0.70,
        critical_threshold: float = 0.90,
    ):

        thresholds = [
            medium_threshold,
            high_threshold,
            critical_threshold,
        ]

        if not all(0.0 <= value <= 1.0 for value in thresholds):
            raise ValueError("Thresholds must be between 0 and 1")

        if not (
            medium_threshold < high_threshold < critical_threshold
        ):
            raise ValueError("Thresholds must be in ascending order")

        self.medium_threshold = medium_threshold
        self.high_threshold = high_threshold
        self.critical_threshold = critical_threshold

    def classify(self, risk_score: float) -> str:

        risk_score = float(risk_score)

        if not 0.0 <= risk_score <= 1.0:
            raise ValueError("Risk score must be between 0 and 1")

        if risk_score >= self.critical_threshold:
            return "CRITICAL"

        if risk_score >= self.high_threshold:
            return "HIGH"

        if risk_score >= self.medium_threshold:
            return "MEDIUM"

        return "LOW"

    def evaluate(self, risk_score: float) -> dict:

        level = self.classify(risk_score)

        return {
            "risk_score": round(risk_score, 4),
            "risk_percentage": round(risk_score * 100, 2),
            "severity": level,
            "alert_required": level in ("MEDIUM", "HIGH", "CRITICAL"),
            "human_confirmation_required": level in (
                "MEDIUM", "HIGH", "CRITICAL"
            ),
            # Hardware must not activate automatically.
            "hardware_activation_authorized": False,
        }