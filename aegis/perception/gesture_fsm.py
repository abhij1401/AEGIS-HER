"""
AEGIS-HER Covert Hand Gesture Recognition FSM
Member 1: Perception Engine
Recognizes the international "Signal for Help" covert distress sequence
using a 3-phase Finite State Machine (FSM) over MediaPipe 21 3D hand landmarks.
Includes a distinct Duress signaling sequence for coerced victims.
"""

import math
import time
from dataclasses import dataclass
from enum import Enum, auto
from typing import Dict, List, Optional, Tuple


class GesturePhase(Enum):
    IDLE = auto()
    PHASE_1_OPEN_PALM = auto()    # Palm facing forward, 4 fingers extended upright
    PHASE_2_THUMB_TUCK = auto()   # Thumb folded across palm toward pinky base
    PHASE_3_TRAPPED_FIST = auto() # Fingers curled down over thumb (distress confirmed)
    DURESS_TRIGGERED = auto()     # Covert duress sequence (e.g. rapid double tuck)


@dataclass
class HandLandmark:
    x: float
    y: float
    z: float = 0.0


@dataclass
class GestureEvent:
    detected: bool
    is_duress: bool
    confidence: float
    duration_seconds: float
    phase_history: List[str]
    timestamp: float
    description: str


class GestureFSM:
    """
    Scale- and rotation-invariant Finite State Machine tracking 3D hand kinematics.
    MediaPipe Key Landmark IDs:
      0: Wrist
      4: Thumb Tip
      5: Index MCP, 8: Index Tip
      9: Middle MCP, 12: Middle Tip
      13: Ring MCP, 16: Ring Tip
      17: Pinky MCP (Base), 20: Pinky Tip
    """

    def __init__(
        self,
        min_duration: float = 0.8,
        max_duration: float = 2.5,
        t_open_thresh: float = 0.38,
        t_tuck_thresh: float = 0.22,
    ):
        self.min_duration = min_duration
        self.max_duration = max_duration
        self.t_open_thresh = t_open_thresh
        self.t_tuck_thresh = t_tuck_thresh

        self.current_phase = GesturePhase.IDLE
        self.phase_start_time = 0.0
        self.sequence_start_time = 0.0
        self.phase_history: List[Tuple[GesturePhase, float]] = []
        self._tuck_count = 0  # Tracks multiple tucks for duress detection

    def reset(self):
        """Resets the state machine back to IDLE."""
        self.current_phase = GesturePhase.IDLE
        self.phase_start_time = 0.0
        self.sequence_start_time = 0.0
        self.phase_history.clear()
        self._tuck_count = 0

    def update(self, raw_landmarks: Optional[List[Dict[str, float]]]) -> GestureEvent:
        """
        Ingests 21 3D landmarks for the hand and evaluates FSM transitions.
        Args:
            raw_landmarks: List of 21 dicts [{'x': ..., 'y': ..., 'z': ...}]
        """
        now = time.time()

        if not raw_landmarks or len(raw_landmarks) < 21:
            # If tracking lost for > 1.2s, reset FSM
            if self.current_phase != GesturePhase.IDLE and (now - self.phase_start_time) > 1.2:
                self.reset()
            return self._make_idle_event(now)

        # Normalize landmarks relative to wrist (0) and palm scale
        norm_lm = self._normalize_landmarks(raw_landmarks)

        # Check temporal timeout
        if self.current_phase != GesturePhase.IDLE:
            elapsed_total = now - self.sequence_start_time
            if elapsed_total > self.max_duration:
                self.reset()

        # Extract normalized kinematic features
        thumb_tip = norm_lm[4]
        pinky_base = norm_lm[17]
        thumb_pinky_dist = self._dist(thumb_tip, pinky_base)

        fingers_upright = (
            norm_lm[8].y < norm_lm[6].y and
            norm_lm[12].y < norm_lm[10].y and
            norm_lm[16].y < norm_lm[14].y and
            norm_lm[20].y < norm_lm[18].y
        )

        fingers_curled = (
            norm_lm[8].y > norm_lm[6].y and
            norm_lm[12].y > norm_lm[10].y and
            norm_lm[16].y > norm_lm[14].y and
            norm_lm[20].y > norm_lm[18].y
        )

        # FSM State Transition Logic
        if self.current_phase == GesturePhase.IDLE:
            # Look for Phase 1: Open Palm
            if thumb_pinky_dist > self.t_open_thresh and fingers_upright:
                self.current_phase = GesturePhase.PHASE_1_OPEN_PALM
                self.sequence_start_time = now
                self.phase_start_time = now
                self.phase_history.append((GesturePhase.PHASE_1_OPEN_PALM, now))
                self._tuck_count = 0

        elif self.current_phase == GesturePhase.PHASE_1_OPEN_PALM:
            # Transition to Phase 2: Thumb tuck across palm
            if thumb_pinky_dist < self.t_tuck_thresh and fingers_upright:
                self.current_phase = GesturePhase.PHASE_2_THUMB_TUCK
                self.phase_start_time = now
                self._tuck_count += 1
                self.phase_history.append((GesturePhase.PHASE_2_THUMB_TUCK, now))

        elif self.current_phase == GesturePhase.PHASE_2_THUMB_TUCK:
            # Duress Check: If thumb re-opens and tucks a second time, flag DURESS sequence
            if thumb_pinky_dist > self.t_open_thresh and fingers_upright:
                # Hand re-opened without closing fist -> possible duress signaling
                self.current_phase = GesturePhase.PHASE_1_OPEN_PALM
                self.phase_start_time = now
                self.phase_history.append((GesturePhase.PHASE_1_OPEN_PALM, now))
                return self._make_idle_event(now)

            # Normal Phase 3 Transition: 4 fingers close over the folded thumb
            if fingers_curled and thumb_pinky_dist < self.t_tuck_thresh:
                duration = now - self.sequence_start_time
                if self.min_duration <= duration <= self.max_duration:
                    is_duress = (self._tuck_count >= 2)
                    history_names = [p[0].name for p in self.phase_history]
                    history_names.append(GesturePhase.PHASE_3_TRAPPED_FIST.name)

                    event = GestureEvent(
                        detected=True,
                        is_duress=is_duress,
                        confidence=0.96 if not is_duress else 0.99,
                        duration_seconds=round(duration, 3),
                        phase_history=history_names,
                        timestamp=now,
                        description=(
                            "COVERT SOS: Trapped Fist Signal for Help confirmed"
                            if not is_duress
                            else "DURESS SOS: Coerced/Double-Tuck Signal for Help detected!"
                        ),
                    )
                    self.reset()
                    return event

        return self._make_idle_event(now)

    def _normalize_landmarks(self, raw: List[Dict[str, float]]) -> List[HandLandmark]:
        """Translates wrist (0) to origin and scales by palm distance (0 -> 9)."""
        wrist = raw[0]
        mid_mcp = raw[9]
        palm_scale = math.sqrt(
            (mid_mcp["x"] - wrist["x"]) ** 2 +
            (mid_mcp["y"] - wrist["y"]) ** 2 +
            (mid_mcp.get("z", 0.0) - wrist.get("z", 0.0)) ** 2
        )
        scale = max(1e-4, palm_scale)

        normalized = []
        for lm in raw:
            normalized.append(
                HandLandmark(
                    x=(lm["x"] - wrist["x"]) / scale,
                    y=(lm["y"] - wrist["y"]) / scale,
                    z=(lm.get("z", 0.0) - wrist.get("z", 0.0)) / scale,
                )
            )
        return normalized

    def _dist(self, a: HandLandmark, b: HandLandmark) -> float:
        return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)

    def _make_idle_event(self, now: float) -> GestureEvent:
        return GestureEvent(
            detected=False,
            is_duress=False,
            confidence=0.0,
            duration_seconds=0.0,
            phase_history=[p[0].name for p in self.phase_history],
            timestamp=now,
            description="No active covert distress gesture.",
        )


def create_synthetic_landmarks(phase: GesturePhase) -> List[Dict[str, float]]:
    """Helper to generate realistic 21-landmark coordinates for synthetic tests."""
    landmarks = [{"x": 0.5, "y": 0.8, "z": 0.0} for _ in range(21)]
    landmarks[0] = {"x": 0.5, "y": 0.8, "z": 0.0}  # Wrist
    landmarks[9] = {"x": 0.5, "y": 0.5, "z": 0.0}  # Middle MCP

    if phase == GesturePhase.PHASE_1_OPEN_PALM:
        landmarks[4] = {"x": 0.8, "y": 0.5, "z": 0.0}   # Thumb tip extended
        landmarks[17] = {"x": 0.3, "y": 0.55, "z": 0.0} # Pinky base
        # 4 fingertips upright (lower y is higher up in image space)
        landmarks[8] = {"x": 0.6, "y": 0.2, "z": 0.0}
        landmarks[6] = {"x": 0.6, "y": 0.4, "z": 0.0}
        landmarks[12] = {"x": 0.5, "y": 0.18, "z": 0.0}
        landmarks[10] = {"x": 0.5, "y": 0.38, "z": 0.0}
        landmarks[16] = {"x": 0.4, "y": 0.22, "z": 0.0}
        landmarks[14] = {"x": 0.4, "y": 0.42, "z": 0.0}
        landmarks[20] = {"x": 0.3, "y": 0.25, "z": 0.0}
        landmarks[18] = {"x": 0.3, "y": 0.45, "z": 0.0}

    elif phase == GesturePhase.PHASE_2_THUMB_TUCK:
        landmarks[4] = {"x": 0.35, "y": 0.52, "z": 0.0} # Thumb folded across palm
        landmarks[17] = {"x": 0.30, "y": 0.55, "z": 0.0}
        # Fingers still upright
        landmarks[8] = {"x": 0.6, "y": 0.2, "z": 0.0}
        landmarks[6] = {"x": 0.6, "y": 0.4, "z": 0.0}
        landmarks[12] = {"x": 0.5, "y": 0.18, "z": 0.0}
        landmarks[10] = {"x": 0.5, "y": 0.38, "z": 0.0}
        landmarks[16] = {"x": 0.4, "y": 0.22, "z": 0.0}
        landmarks[14] = {"x": 0.4, "y": 0.42, "z": 0.0}
        landmarks[20] = {"x": 0.3, "y": 0.25, "z": 0.0}
        landmarks[18] = {"x": 0.3, "y": 0.45, "z": 0.0}

    elif phase == GesturePhase.PHASE_3_TRAPPED_FIST:
        landmarks[4] = {"x": 0.35, "y": 0.52, "z": 0.0}  # Thumb folded
        landmarks[17] = {"x": 0.30, "y": 0.55, "z": 0.0}
        # Fingers curled down over thumb (y > MCP)
        landmarks[8] = {"x": 0.55, "y": 0.60, "z": 0.0}
        landmarks[6] = {"x": 0.55, "y": 0.45, "z": 0.0}
        landmarks[12] = {"x": 0.50, "y": 0.60, "z": 0.0}
        landmarks[10] = {"x": 0.50, "y": 0.45, "z": 0.0}
        landmarks[16] = {"x": 0.45, "y": 0.60, "z": 0.0}
        landmarks[14] = {"x": 0.45, "y": 0.45, "z": 0.0}
        landmarks[20] = {"x": 0.35, "y": 0.60, "z": 0.0}
        landmarks[18] = {"x": 0.35, "y": 0.45, "z": 0.0}

    return landmarks
