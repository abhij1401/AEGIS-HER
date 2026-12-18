"""
AEGIS-HER Severity Levels (0 to 3) & Automated Response Rules
Member 2: Decision & Privacy Engine
Maps fused threat scores to tiered operational response actions.
"""

from dataclasses import dataclass
from enum import IntEnum
from typing import List

from .fusion_engine import FusedDecision


class SeverityLevel(IntEnum):
    LEVEL_0_BENIGN = 0    # Normal activity / suppressed dancing, sports, laughter
    LEVEL_1_LOW = 1       # Minor acoustic anomaly / loitering / non-violent argument
    LEVEL_2_MEDIUM = 2    # Covert "Signal for Help" SOS / Stalker tracking confirmed
    LEVEL_3_CRITICAL = 3  # Physical struggle / Violent assault / Coerced duress signal


@dataclass
class SeverityDecision:
    level: SeverityLevel
    level_code: int
    title: str
    color_hex: str
    badge_class: str
    description: str
    action_items: List[str]
    lock_footage_required: bool
    trigger_alerts_required: bool
    timestamp: float


class SeverityClassifier:
    """Classifies fused threats into Severity Levels 0-3 with specific protocol actions."""

    @staticmethod
    def classify(decision: FusedDecision) -> SeverityDecision:
        now = decision.timestamp

        # 1. Level 0: Suppressed Benign Activity
        if decision.is_suppressed or decision.fused_score < 0.25:
            return SeverityDecision(
                level=SeverityLevel.LEVEL_0_BENIGN,
                level_code=0,
                title="Level 0: Benign / Suppressed",
                color_hex="#10B981", # Green
                badge_class="bg-emerald-100 text-emerald-800 border-emerald-300",
                description=f"Normal public activity. {decision.suppression_reason}",
                action_items=[
                    "Drop temporary frame buffer from RAM.",
                    "Record false-alarm suppression in metrics.",
                    "No notification dispatched.",
                ],
                lock_footage_required=False,
                trigger_alerts_required=False,
                timestamp=now,
            )

        # 2. Level 3: Immediate Life-Safety Emergency
        # Triggered by violent struggle (score >= 0.82) OR duress SOS (covert SOS without duress belongs to Level 2)
        if decision.duress_sos_detected or (decision.fused_score >= 0.82 and not decision.covert_sos_detected):
            title = "Level 3: Critical Assault / Duress Emergency"
            desc = (
                "COERCED DURESS SOS SIGNAL DETECTED!"
                if decision.duress_sos_detected
                else "Violent physical struggle confirmed across audio and video sensors."
            )
            return SeverityDecision(
                level=SeverityLevel.LEVEL_3_CRITICAL,
                level_code=3,
                title=title,
                color_hex="#EF4444", # Red
                badge_class="bg-rose-100 text-rose-800 border-rose-300",
                description=desc,
                action_items=[
                    "Lock 30s incident footage in AES-256-GCM Vault.",
                    "Generate Shamir 2-of-3 threshold key shares (Police, Community, Guardian).",
                    "Dispatch high-priority push alert via ntfy & Telegram to Police & Responders.",
                    "Activate edge deterrent beacon/strobe (Lamp Ladder).",
                    "Record tamper-proof entry in SHA-256 Merkle Ledger.",
                ],
                lock_footage_required=True,
                trigger_alerts_required=True,
                timestamp=now,
            )

        # 3. Level 2: Covert Distress or Persistent Stalking
        if decision.covert_sos_detected or decision.stalker_alert or decision.fused_score >= 0.65:
            if decision.covert_sos_detected:
                title = "Level 2: Covert Signal for Help"
                desc = "Victim executed covert 3-phase hand gesture (Open Palm -> Thumb Tuck -> Trapped Fist)."
            elif decision.stalker_alert:
                title = "Level 2: Ephemeral Stalker Trail Confirmed"
                desc = "Same anonymous appearance token trailed victim across 3+ temporal windows."
            else:
                title = "Level 2: High Threat Anomaly"
                desc = "Significant kinetic or acoustic escalation observed."

            return SeverityDecision(
                level=SeverityLevel.LEVEL_2_MEDIUM,
                level_code=2,
                title=title,
                color_hex="#F59E0B", # Amber / Orange
                badge_class="bg-amber-100 text-amber-800 border-amber-300",
                description=desc,
                action_items=[
                    "Silently lock incident footage in AES-256-GCM Vault.",
                    "Split cryptographic key using Shamir 2-of-3 quorum scheme.",
                    "Dispatch silent rescue alert to nearby Community Responders & Guardian.",
                    "Keep camera tracking without alarming the perpetrator.",
                    "Record tamper-proof entry in SHA-256 Merkle Ledger.",
                ],
                lock_footage_required=True,
                trigger_alerts_required=True,
                timestamp=now,
            )

        # 4. Level 1: Low-Level Anomaly / Pre-Incident Monitoring
        return SeverityDecision(
            level=SeverityLevel.LEVEL_1_LOW,
            level_code=1,
            title="Level 1: Low Anomaly / Guard Check",
            color_hex="#3B82F6", # Blue
            badge_class="bg-blue-100 text-blue-800 border-blue-300",
            description="Isolated acoustic spike or minor physical disagreement.",
            action_items=[
                "Retain 15-second rolling video buffer in volatile memory.",
                "Notify nearby campus security kiosk for visual check.",
                "Do not seal vault unless threat escalates.",
            ],
            lock_footage_required=False,
            trigger_alerts_required=False,
            timestamp=now,
        )
