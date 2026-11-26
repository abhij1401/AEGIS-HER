
import json
import time
import argparse
from pathlib import Path

import librosa
import numpy as np
import torch
import torch.nn as nn


# =====================================================
# PATHS AND CONFIGURATION
# =====================================================

ROOT = Path(__file__).resolve().parents[2]

MODEL_PATH = ROOT / "models/audio/audio_model.pth"
LABELS_PATH = ROOT / "models/audio/labels.json"

SAMPLE_RATE = 16000
DURATION = 5.0
SAMPLES = int(SAMPLE_RATE * DURATION)

N_MELS = 64
N_FFT = 1024
HOP_LENGTH = 256
SILENCE_TOP_DB = 30

DEVICE = torch.device("cpu")


# =====================================================
# AUDIO CNN - SAME AS TRAINING ARCHITECTURE
# =====================================================

class AudioCNN(nn.Module):

    def __init__(self, num_classes):

        super().__init__()

        self.features = nn.Sequential(
            nn.Conv2d(1, 16, 3, padding=1),
            nn.BatchNorm2d(16),
            nn.ReLU(),
            nn.MaxPool2d(2),

            nn.Conv2d(16, 32, 3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2),

            nn.Conv2d(32, 64, 3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),

            nn.AdaptiveAvgPool2d((1, 1))
        )

        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.3),
            nn.Linear(64, 64),
            nn.ReLU(),
            nn.Linear(64, num_classes)
        )

    def forward(self, x):
        return self.classifier(self.features(x))


# =====================================================
# AUDIO DETECTOR
# =====================================================

class AudioDetector:

    def __init__(self):

        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Audio model not found: {MODEL_PATH}"
            )

        if not LABELS_PATH.exists():
            raise FileNotFoundError(
                f"Audio labels not found: {LABELS_PATH}"
            )

        with open(LABELS_PATH, "r") as f:
            self.labels = json.load(f)

        if isinstance(self.labels, dict):
            self.labels = [
                label
                for label, index in sorted(
                    self.labels.items(),
                    key=lambda item: item[1]
                )
            ]

        self.model = AudioCNN(
            num_classes=len(self.labels)
        ).to(DEVICE)

        checkpoint = torch.load(
            MODEL_PATH,
            map_location=DEVICE,
            weights_only=True
        )

        self.model.load_state_dict(
            checkpoint,
            strict=True
        )

        self.model.eval()

        print("[PASS] Audio model loaded successfully.")
        print(f"[INFO] Classes: {len(self.labels)}")
        print(f"[INFO] Device: {DEVICE}")

    # -------------------------------------------------
    # AUDIO PREPROCESSING
    # -------------------------------------------------

    def preprocess_audio(self, audio):

        audio = np.asarray(audio, dtype=np.float32)

        if audio.ndim != 1:
            raise ValueError(
                "Audio must be mono (one-dimensional)."
            )

        if audio.size == 0:
            raise ValueError("Audio is empty.")

        if not np.all(np.isfinite(audio)):
            raise ValueError("Audio contains invalid values.")

        # Remove silence
        trimmed, _ = librosa.effects.trim(
            audio,
            top_db=SILENCE_TOP_DB
        )

        if trimmed.size > 0:
            audio = trimmed

        # Standardize to five seconds
        if len(audio) > SAMPLES:
            audio = audio[:SAMPLES]

        elif len(audio) < SAMPLES:
            audio = np.pad(
                audio,
                (0, SAMPLES - len(audio)),
                mode="constant"
            )

        # Extract Log-Mel spectrogram
        mel = librosa.feature.melspectrogram(
            y=audio,
            sr=SAMPLE_RATE,
            n_fft=N_FFT,
            hop_length=HOP_LENGTH,
            n_mels=N_MELS,
            power=2.0
        )

        log_mel = librosa.power_to_db(
            mel,
            ref=np.max
        )

        # EXACT normalization used during training
        log_mel = (
            log_mel - log_mel.mean()
        ) / (
            log_mel.std() + 1e-6
        )

        return log_mel.astype(np.float32)

    # -------------------------------------------------
    # PREDICTION FROM WAVEFORM
    # -------------------------------------------------

    def predict_waveform(
        self,
        audio,
        sample_rate=SAMPLE_RATE
    ):

        start = time.perf_counter()

        # Resample and convert to mono
        audio = librosa.resample(
            np.asarray(audio, dtype=np.float32),
            orig_sr=sample_rate,
            target_sr=SAMPLE_RATE
        )

        features = self.preprocess_audio(audio)

        tensor = torch.from_numpy(
            features
        ).unsqueeze(0).unsqueeze(0).to(DEVICE)

        with torch.no_grad():

            output = self.model(tensor)

            probabilities = torch.softmax(
                output,
                dim=1
            )[0]

            confidence, prediction = torch.max(
                probabilities,
                dim=0
            )

        predicted_index = prediction.item()

        label = self.labels[predicted_index]

        top_values, top_indices = torch.topk(
            probabilities,
            k=min(3, len(self.labels))
        )

        top_predictions = [
            {
                "label": self.labels[index],
                "confidence": round(value.item(), 4)
            }
            for value, index in zip(
                top_values,
                top_indices
            )
        ]

        latency = (
            time.perf_counter() - start
        ) * 1000

        return {
            "modality": "audio",
            "label": label,
            "confidence": round(confidence.item(), 4),

            # ESC-50 classification is not a calibrated
            # emergency-risk detector.
            "risk_score": 0.0,

            "timestamp": time.time(),
            "latency_ms": round(latency, 2),

            "details": {
                "top_predictions": top_predictions,
                "sample_rate": SAMPLE_RATE,
                "duration_seconds": DURATION,
                "model": "ESC-50 AudioCNN",
                "risk_assessment": "not_available"
            }
        }

    # -------------------------------------------------
    # PREDICTION FROM AUDIO FILE
    # -------------------------------------------------

    def predict_file(self, file_path):

        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(
                f"Audio file not found: {file_path}"
            )

        audio, sr = librosa.load(
            str(file_path),
            sr=SAMPLE_RATE,
            mono=True
        )

        result = self.predict_waveform(
            audio,
            sample_rate=sr
        )

        result["details"]["source_file"] = str(file_path)

        return result


# =====================================================
# COMMAND LINE TEST
# =====================================================

def main():

    parser = argparse.ArgumentParser(
        description="AEGIS-HER Audio Detector"
    )

    parser.add_argument(
        "audio_file",
        type=str,
        help="Path to an audio file"
    )

    args = parser.parse_args()

    detector = AudioDetector()

    result = detector.predict_file(
        args.audio_file
    )

    print("\n========== AUDIO DETECTION RESULT ==========")

    print("Prediction:", result["label"])

    print(
        "Confidence:",
        f"{result['confidence']:.2%}"
    )

    print(
        "Inference latency:",
        f"{result['latency_ms']:.2f} ms"
    )

    print("\nTop predictions:")

    for item in result["details"]["top_predictions"]:
        print(
            f"{item['label']}: "
            f"{item['confidence']:.2%}"
        )

    print("\n============================================")


if __name__ == "__main__":
    main()
