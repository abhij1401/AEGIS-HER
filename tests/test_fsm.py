"""
Unit Tests for Covert Hand Gesture FSM
"""

import sys
import unittest
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aegis.perception.gesture_fsm import (
    GestureFSM,
    GesturePhase,
    create_synthetic_landmarks,
)


class TestGestureFSM(unittest.TestCase):
    def setUp(self):
        self.fsm = GestureFSM(min_duration=0.0, max_duration=3.0)

    def test_complete_signal_for_help_sequence(self):
        # Phase 1: Open Palm
        lm1 = create_synthetic_landmarks(GesturePhase.PHASE_1_OPEN_PALM)
        e1 = self.fsm.update(lm1)
        self.assertFalse(e1.detected)
        self.assertEqual(self.fsm.current_phase, GesturePhase.PHASE_1_OPEN_PALM)

        # Phase 2: Thumb Tuck
        lm2 = create_synthetic_landmarks(GesturePhase.PHASE_2_THUMB_TUCK)
        e2 = self.fsm.update(lm2)
        self.assertFalse(e2.detected)
        self.assertEqual(self.fsm.current_phase, GesturePhase.PHASE_2_THUMB_TUCK)

        # Phase 3: Trapped Fist
        lm3 = create_synthetic_landmarks(GesturePhase.PHASE_3_TRAPPED_FIST)
        e3 = self.fsm.update(lm3)
        self.assertTrue(e3.detected)
        self.assertFalse(e3.is_duress)
        self.assertGreaterEqual(e3.confidence, 0.90)

    def test_idle_when_no_landmarks(self):
        e = self.fsm.update(None)
        self.assertFalse(e.detected)
        self.assertEqual(self.fsm.current_phase, GesturePhase.IDLE)


if __name__ == "__main__":
    unittest.main()
