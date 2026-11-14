"""
Unit Tests for Multimodal Decision Fusion & Context Filter
"""

import sys
import unittest
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aegis.decision.context_filter import BenignActivityType, ContextFilter
from aegis.decision.fusion_engine import FusionEngine
from aegis.decision.severity_rules import SeverityClassifier, SeverityLevel
from aegis.perception.audio_detector import AudioDetector
from aegis.perception.video_detector import VideoDetector


class TestDecisionFusion(unittest.TestCase):
    def setUp(self):
        self.video_det = VideoDetector()
        self.audio_det = AudioDetector()
        self.fusion = FusionEngine()
        self.context_filter = ContextFilter()

    def test_dancing_suppression(self):
        vf = self.video_det.process_frame(synthetic_motion=0.80, synthetic_pattern="dancing")
        af = self.audio_det.process_chunk(synthetic_rms=0.35, synthetic_ambient_noise=0.20)

        filter_res = self.context_filter.evaluate(vf, af)
        self.assertTrue(filter_res.is_suppressed)
        self.assertEqual(filter_res.activity_type, BenignActivityType.DANCING)

        fused = self.fusion.fuse(vf, af)
        self.assertTrue(fused.is_suppressed)

        sev = SeverityClassifier.classify(fused)
        self.assertEqual(sev.level, SeverityLevel.LEVEL_0_BENIGN)

    def test_violent_struggle_escalation(self):
        vf = self.video_det.process_frame(synthetic_motion=0.90, synthetic_pattern="struggle")
        af = self.audio_det.process_chunk(synthetic_rms=0.85, synthetic_scream_ratio=0.88)

        fused = self.fusion.fuse(vf, af)
        self.assertFalse(fused.is_suppressed)
        self.assertGreaterEqual(fused.fused_score, 0.85)

        sev = SeverityClassifier.classify(fused)
        self.assertEqual(sev.level, SeverityLevel.LEVEL_3_CRITICAL)

    def test_noise_weight_adaptation(self):
        # Quiet environment
        af_quiet = self.audio_det.process_chunk(synthetic_rms=0.10, synthetic_ambient_noise=0.0)
        vf = self.video_det.process_frame(synthetic_motion=0.20)
        fused_quiet = self.fusion.fuse(vf, af_quiet)
        self.assertAlmostEqual(fused_quiet.w_video + fused_quiet.w_audio, 1.0, places=3)

        # Extremely noisy street environment -> should trust video more
        af_noisy = self.audio_det.process_chunk(synthetic_rms=0.85, synthetic_ambient_noise=0.90)
        fused_noisy = self.fusion.fuse(vf, af_noisy)
        self.assertGreater(fused_noisy.w_video, fused_quiet.w_video)


if __name__ == "__main__":
    unittest.main()
