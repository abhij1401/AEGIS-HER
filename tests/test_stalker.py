"""
Unit Tests for Ephemeral Stalker Tracker
"""

import sys
import unittest
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from aegis.decision.stalker_tracker import StalkerTracker


class TestStalkerTracker(unittest.TestCase):
    def setUp(self):
        self.tracker = StalkerTracker(salt_interval_sec=600, min_consecutive_sightings=3)

    def test_ephemeral_token_generation_stability(self):
        emb = [0.35] * 512
        t1 = self.tracker.generate_ephemeral_token(emb, timestamp=1000.0)
        t2 = self.tracker.generate_ephemeral_token(emb, timestamp=1005.0)
        # Same epoch should produce identical token
        self.assertEqual(t1, t2)

    def test_salt_rotation_erases_correlation(self):
        emb = [0.35] * 512
        t1 = self.tracker.generate_ephemeral_token(emb, timestamp=1000.0)
        # 10 minutes later (new epoch)
        t2 = self.tracker.generate_ephemeral_token(emb, timestamp=1700.0)
        self.assertNotEqual(t1, t2)

    def test_persistent_trailing_detection(self):
        emb = [0.22] * 512
        target_pos = (10.0, 10.0)

        # Sighting 1
        r1 = self.tracker.register_observation(emb, 10.2, 14.5, target_pos, timestamp=100.0)
        self.assertFalse(r1.stalking_detected)

        # Sighting 2
        r2 = self.tracker.register_observation(emb, 10.3, 15.0, target_pos, timestamp=105.0)
        self.assertFalse(r2.stalking_detected)

        # Sighting 3 (meets min_consecutive_sightings=3)
        r3 = self.tracker.register_observation(emb, 10.1, 14.8, target_pos, timestamp=110.0)
        self.assertTrue(r3.stalking_detected)
        self.assertGreaterEqual(r3.confidence, 0.70)


if __name__ == "__main__":
    unittest.main()
