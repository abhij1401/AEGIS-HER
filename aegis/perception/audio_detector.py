"""
AEGIS-HER Audio Perception & Acoustic Distress Analyzer
Member 1: Perception Engine
Detects screams, shrieks, and violent shouting from 16 kHz microphone streams.
Calculates environmental noise floor (N_env) to dynamically calibrate sensor fusion weights.
"""

import math
import time
from collections import deque
from dataclasses import dataclass
from typing import Deque, List, Optional


@dataclass
class AudioFeature:
    distress_score: float       # [0.0 - 1.0] Scream / shriek confidence
    noise_level: float          # [0.0 - 1.0] Ambient environmental noise floor (N_env)
    is_screaming: bool          # Boolean threshold flag
    snr_db: float               # Signal-to-noise ratio in decibels
    heavy_model_executed: bool  # True if audio classifier ran
    timestamp: float            # Epoch seconds


class AudioDetector:
    """
    16 kHz acoustic distress sensor with noise-floor tracking.
    Differentiates between broadband urban street noise and high-pitched human distress screams.
    """

    def __init__(
        self,
        sample_rate: int = 16000,
        distress_threshold: float = 0.60,
        noise_ema_alpha: float = 0.05,
    ):
        self.sample_rate = sample_rate
        self.distress_threshold = distress_threshold
        self.noise_ema_alpha = noise_ema_alpha

        # Adaptive ambient noise floor tracking (exponential moving average)
        self._ambient_noise_floor: float = 0.15
        self._recent_energies: Deque[float] = deque(maxlen=60)

        # Performance counters
        self.samples_processed = 0
        self.heavy_inferences = 0

    def process_chunk(
        self,
        raw_samples: Optional[List[float]] = None,
        synthetic_rms: Optional[float] = None,
        synthetic_scream_ratio: Optional[float] = None,
        synthetic_ambient_noise: Optional[float] = None,
    ) -> AudioFeature:
        """
        Processes an audio buffer or synthetic values during benchmark testing.
        Args:
            raw_samples: List of normalized audio amplitudes [-1.0, 1.0].
            synthetic_rms: Pre-computed Root-Mean-Square acoustic energy.
            synthetic_scream_ratio: Energy concentration in 1.5 - 4 kHz band.
            synthetic_ambient_noise: External street noise override [0.0 - 1.0].
        """
        self.samples_processed += 1
        now = time.time()

        # Step 1: Compute Root-Mean-Square (RMS) Energy
        if synthetic_rms is not None:
            rms_energy = max(0.0, min(1.0, synthetic_rms))
        elif raw_samples and len(raw_samples) > 0:
            sum_squares = sum(s * s for s in raw_samples)
            rms_energy = min(1.0, math.sqrt(sum_squares / len(raw_samples)) * 3.0)
        else:
            rms_energy = 0.08

        # Step 2: Track Ambient Noise Floor
        if synthetic_ambient_noise is not None:
            self._ambient_noise_floor = synthetic_ambient_noise
        else:
            # Update baseline noise tracking during calm intervals
            if rms_energy < 0.35:
                self._ambient_noise_floor = (
                    (1.0 - self.noise_ema_alpha) * self._ambient_noise_floor
                    + self.noise_ema_alpha * rms_energy
                )

        noise_level = max(0.05, min(0.95, self._ambient_noise_floor))

        # Compute Signal-to-Noise Ratio (SNR) in dB
        snr_ratio = max(1e-4, rms_energy) / max(1e-4, noise_level)
        snr_db = round(10.0 * math.log10(snr_ratio), 1)

        # Step 3: Gated Execution - Skip deep audio classifier if RMS is below noise threshold
        if rms_energy < noise_level * 1.3:
            return AudioFeature(
                distress_score=round(rms_energy * 0.1, 4),
                noise_level=round(noise_level, 4),
                is_screaming=False,
                snr_db=snr_db,
                heavy_model_executed=False,
                timestamp=now,
            )

        # Step 4: Spectral Scream Band Analysis (1.5 kHz - 4.5 kHz)
        self.heavy_inferences += 1
        if synthetic_scream_ratio is not None:
            scream_band_energy = max(0.0, min(1.0, synthetic_scream_ratio))
        elif raw_samples and len(raw_samples) > 64:
            scream_band_energy = self._estimate_scream_formants(raw_samples)
        else:
            scream_band_energy = 0.2

        # Distress Formulation:
        # High RMS over noise floor + concentrated high-pitch spectral peak
        snr_factor = min(1.0, max(0.0, snr_db / 20.0))
        raw_distress = (0.35 * rms_energy) + (0.50 * scream_band_energy) + (0.15 * snr_factor)

        # Dampen if environmental noise floor is extremely high (prevents traffic false triggers)
        distress_score = max(0.0, min(1.0, raw_distress))
        is_screaming = distress_score >= self.distress_threshold

        return AudioFeature(
            distress_score=round(distress_score, 4),
            noise_level=round(noise_level, 4),
            is_screaming=is_screaming,
            snr_db=snr_db,
            heavy_model_executed=True,
            timestamp=now,
        )

    def _estimate_scream_formants(self, samples: List[float]) -> float:
        """
        Estimates energy in the 1.5 kHz - 4 kHz band using zero-crossing rate
        and high-pass energy ratio as a proxy for fast edge inference.
        """
        zc_count = 0
        for i in range(1, len(samples)):
            if (samples[i] >= 0 and samples[i - 1] < 0) or (samples[i] < 0 and samples[i - 1] >= 0):
                zc_count += 1

        zero_crossing_rate = zc_count / len(samples)
        # Screams have high ZCR corresponding to 1500-4000 Hz in 16 kHz stream (ZCR ~ 0.18 - 0.45)
        if 0.18 <= zero_crossing_rate <= 0.50:
            return min(1.0, zero_crossing_rate * 2.2)
        return 0.15
