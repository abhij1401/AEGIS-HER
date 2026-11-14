"""
AEGIS-HER Multimodal Late-Decision Fusion Engine
Member 2: Decision & Privacy Engine
Cross-modally arbitrates video, acoustic, gesture, and stalker features.
Applies noise-adaptive weighting: trusts video more when environmental noise is high.
"""

from dataclasses import dataclass
from typing import Optional

from aegis.perception.video_detector import VideoFeature
from aegis.perception.audio_detector import AudioFeature
from aegis.perception.gesture_fsm import GestureEvent
from .context_filter import ContextFilter, FilterResult


@dataclass
class FusedDecision:
    fused_score: float             # [0.0 - 1.0] Unified threat probability
    w_video: float                 # Dynamic video weight
    w_audio: float                 # Dynamic audio weight
    is_suppressed: bool            # True if filtered out as benign
    suppression_reason: str        # Explanation of benign suppression
    covert_sos_detected: bool      # Signal for Help triggered
    duress_sos_detected: bool      # Coerced duress signal triggered
    stalker_alert: bool            # Stalker trajectory confirmed
    confidence: float              # Overall decision confidence
    timestamp: float               # Epoch seconds


class FusionEngine:
    """
    Arbitrates multi-sensor streams across a 1.5-second temporal sliding window.
    Weights video vs audio dynamically based on environmental noise floor (N_env).
    """

    def __init__(self, alpha_base_video_weight: float = 0.50):
        self.alpha = alpha_base_video_weight
        self.context_filter = ContextFilter()

    def fuse(
        self,
        video: VideoFeature,
        audio: AudioFeature,
        gesture: Optional[GestureEvent] = None,
        stalker_alert: bool = False,
        proximity_duration_sec: float = 0.0,
        manual_scenario_tag: Optional[str] = None,
    ) -> FusedDecision:
        """
        Calculates unified multimodal threat score and arbitration decision.
        """
        now = video.timestamp

        # 1. Check for immediate Covert Distress Gestures
        has_gesture = gesture is not None and gesture.detected
        is_duress = gesture is not None and gesture.is_duress

        # 2. Evaluate Context Filter (Anti-False-Alarm Suppressor)
        filter_res: FilterResult = self.context_filter.evaluate(
            video=video,
            audio=audio,
            proximity_duration_sec=proximity_duration_sec,
            manual_override_tag=manual_scenario_tag,
        )

        # If benign activity detected AND no covert gesture exists, suppress immediately
        if filter_res.is_suppressed and not has_gesture:
            return FusedDecision(
                fused_score=0.04,
                w_video=0.5,
                w_audio=0.5,
                is_suppressed=True,
                suppression_reason=filter_res.reason,
                covert_sos_detected=False,
                duress_sos_detected=False,
                stalker_alert=False,
                confidence=filter_res.confidence,
                timestamp=now,
            )

        # 3. Compute Environmental Noise-Aware Dynamic Weights
        # w_vid = alpha + (1 - alpha) * N_env
        # w_aud = (1 - alpha) * (1 - N_env)
        # Note: w_vid + w_aud == 1.0 always
        n_env = max(0.0, min(1.0, audio.noise_level))
        w_vid = self.alpha + (1.0 - self.alpha) * n_env
        w_aud = (1.0 - self.alpha) * (1.0 - n_env)

        # 4. Compute Fused Threat Score
        base_fused = (w_vid * video.violence_score) + (w_aud * audio.distress_score)

        # Cross-modal synergy boost: if both video and audio independently indicate violence
        if video.violence_score > 0.60 and audio.distress_score > 0.55:
            synergy_boost = 0.20
            fused_score = min(1.0, base_fused + synergy_boost)
        else:
            fused_score = base_fused

        # Covert Gesture Override
        if is_duress:
            fused_score = 0.99
        elif has_gesture:
            fused_score = max(fused_score, 0.76)
        elif stalker_alert:
            fused_score = max(fused_score, 0.70)

        return FusedDecision(
            fused_score=round(fused_score, 4),
            w_video=round(w_vid, 4),
            w_audio=round(w_aud, 4),
            is_suppressed=False,
            suppression_reason="Incident threat confirmed.",
            covert_sos_detected=has_gesture,
            duress_sos_detected=is_duress,
            stalker_alert=stalker_alert,
            confidence=0.92,
            timestamp=now,
        )
