
"""
AEGIS-HER Unified Inference Service

Loads the four existing trained models:
1. Video violence detection
2. Audio environmental sound classification
3. Hand gesture classification
4. Suspicious activity image classification

Supports:
- Uploaded video files
- Uploaded audio files
- Uploaded gesture images
- Preprocessed gesture .npy files
- Uploaded suspicious activity images
- Live webcam frame processing
- Audio waveform processing

All inference runs using existing checkpoints.
No model training or checkpoint modification.
"""

import argparse
import json
import time
from collections import deque
from pathlib import Path

import cv2
import librosa
import numpy as np
import torch

from PIL import Image
from torchvision import transforms

from aegis.perception.model_loader import ModelLoader


# ============================================================
# CONFIGURATION
# ============================================================

FRAME_COUNT = 25
FRAME_SIZE = 128

AUDIO_RATE = 16000
AUDIO_SECONDS = 5
AUDIO_SAMPLES = AUDIO_RATE * AUDIO_SECONDS

MODEL_NAMES = ("video", "audio", "gesture", "suspicious")


# ============================================================
# UNIFIED INFERENCE
# ============================================================

class UnifiedInference:

    def __init__(self, device=None):

        print("[INFO] Loading AEGIS-HER models...")

        self.loader = ModelLoader(device=device)
        self.models = self.loader.load_all()
        self.device = self.loader.device

        # Live video buffer
        self.video_frames = deque(maxlen=FRAME_COUNT)
        self.frame_counter = 0
        self.inference_interval = 5

        # Suspicious activity preprocessing
        self.suspicious_transform = transforms.Compose([
            transforms.Resize((128, 128)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.5, 0.5, 0.5],
                std=[0.5, 0.5, 0.5]
            )
        ])

        # Gesture preprocessing
        self.gesture_transform = transforms.Compose([
            transforms.Grayscale(num_output_channels=1),
            transforms.Resize((128, 128)),
            transforms.ToTensor()
        ])

        print("[PASS] All four models loaded.")
        print("[INFO] Device:", self.device)

    # ========================================================
    # COMMON PREDICTION
    # ========================================================

    def _predict(self, model_name, tensor):

        loaded = self.loader.get(model_name)

        tensor = tensor.to(loaded.device)

        with torch.inference_mode():

            logits = loaded.model(tensor)

            probabilities = torch.softmax(
                logits,
                dim=1
            )[0]

        confidence, index = torch.max(
            probabilities,
            dim=0
        )

        index = index.item()

        top_values, top_indices = torch.topk(
            probabilities,
            k=min(3, len(loaded.labels))
        )

        label = loaded.labels[index]

        top_predictions = [
            {
                "label": loaded.labels[i.item()],
                "confidence": round(v.item(), 4)
            }
            for v, i in zip(top_values, top_indices)
        ]

        return label, confidence.item(), top_predictions

    # ========================================================
    # STANDARD RESULT FORMAT
    # ========================================================

    @staticmethod
    def _result(
        modality,
        label,
        confidence,
        risk_score,
        start,
        details=None
    ):

        return {
            "modality": modality,
            "label": label,
            "confidence": round(float(confidence), 4),
            "risk_score": round(float(risk_score), 4),
            "timestamp": time.time(),
            "latency_ms": round(
                (time.perf_counter() - start) * 1000,
                2
            ),
            "details": details or {}
        }

    # ========================================================
    # VIDEO DETECTION
    # ========================================================

    def predict_video_frames(self, frames):

        start = time.perf_counter()

        if len(frames) != FRAME_COUNT:
            raise ValueError(
                f"Video prediction requires exactly "
                f"{FRAME_COUNT} frames."
            )

        processed = []

        for frame in frames:

            if frame is None:
                raise ValueError("Video contains an empty frame.")

            rgb = cv2.cvtColor(
                frame,
                cv2.COLOR_BGR2RGB
            )

            rgb = cv2.resize(
                rgb,
                (FRAME_SIZE, FRAME_SIZE)
            )

            processed.append(
                rgb.astype(np.float32) / 255.0
            )

        array = np.stack(processed, axis=0)

        # (25, 128, 128, 3)
        # -> (1, 3, 25, 128, 128)

        tensor = torch.from_numpy(array)

        tensor = tensor.permute(
            3, 0, 1, 2
        ).unsqueeze(0)

        label, confidence, top = self._predict(
            "video",
            tensor
        )

        risk = (
            confidence
            if label.lower() in (
                "violence",
                "violent",
                "fighting"
            )
            else 0.0
        )

        return self._result(
            "video",
            label,
            confidence,
            risk,
            start,
            {
                "top_predictions": top,
                "frames": FRAME_COUNT,
                "risk_note": "Model classification score; not calibrated risk"
            }
        )

    def process_live_video_frame(self, frame):

        if frame is None:
            return None

        self.video_frames.append(frame)

        self.frame_counter += 1

        if len(self.video_frames) < FRAME_COUNT:
            return None

        if self.frame_counter % self.inference_interval != 0:
            return None

        return self.predict_video_frames(
            list(self.video_frames)
        )

    def predict_video_file(self, file_path):

        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(file_path)

        capture = cv2.VideoCapture(str(file_path))

        if not capture.isOpened():
            raise ValueError(
                f"Cannot open video: {file_path}"
            )

        try:

            total = int(
                capture.get(cv2.CAP_PROP_FRAME_COUNT)
            )

            if total <= 0:
                raise ValueError(
                    "Video has no readable frames."
                )

            indices = np.linspace(
                0,
                total - 1,
                FRAME_COUNT,
                dtype=int
            )

            frames = []

            for index in indices:

                capture.set(
                    cv2.CAP_PROP_POS_FRAMES,
                    int(index)
                )

                success, frame = capture.read()

                if not success:
                    raise ValueError(
                        f"Could not read frame {index}."
                    )

                frames.append(frame)

            result = self.predict_video_frames(frames)

            result["details"]["source_file"] = str(file_path)

            return result

        finally:
            capture.release()

    def run_live_webcam(self, camera_index=0):

        capture = cv2.VideoCapture(camera_index)

        if not capture.isOpened():
            raise RuntimeError(
                "Could not open webcam."
            )

        print("[INFO] Webcam started.")
        print("[INFO] Press Q to stop.")

        self.video_frames.clear()
        self.frame_counter = 0

        try:

            while True:

                success, frame = capture.read()

                if not success:
                    print("[WARNING] Webcam frame unavailable.")
                    break

                result = self.process_live_video_frame(frame)

                display = frame.copy()

                if result is not None:

                    label = result["label"]
                    confidence = result["confidence"]

                    cv2.putText(
                        display,
                        f"{label}: {confidence * 100:.1f}%",
                        (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.8,
                        (0, 255, 0),
                        2
                    )

                    print(json.dumps(result, indent=4))

                else:

                    cv2.putText(
                        display,
                        "Collecting video frames...",
                        (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (255, 255, 0),
                        2
                    )

                cv2.imshow(
                    "AEGIS-HER - Video Detection",
                    display
                )

                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break

        finally:

            capture.release()
            cv2.destroyAllWindows()

    # ========================================================
    # AUDIO DETECTION
    # ========================================================

    def predict_audio_waveform(
        self,
        audio,
        sample_rate=AUDIO_RATE
    ):

        start = time.perf_counter()

        audio = np.asarray(
            audio,
            dtype=np.float32
        )

        if audio.ndim == 2:
            audio = audio.mean(axis=1)

        if audio.ndim != 1 or audio.size == 0:
            raise ValueError(
                "Audio must be a non-empty mono waveform."
            )

        if not np.all(np.isfinite(audio)):
            raise ValueError(
                "Audio contains invalid values."
            )

        if sample_rate != AUDIO_RATE:

            audio = librosa.resample(
                audio,
                orig_sr=sample_rate,
                target_sr=AUDIO_RATE
            )

        trimmed, _ = librosa.effects.trim(
            audio,
            top_db=30
        )

        if trimmed.size:
            audio = trimmed

        if len(audio) > AUDIO_SAMPLES:

            audio = audio[:AUDIO_SAMPLES]

        elif len(audio) < AUDIO_SAMPLES:

            audio = np.pad(
                audio,
                (0, AUDIO_SAMPLES - len(audio))
            )

        mel = librosa.feature.melspectrogram(
            y=audio,
            sr=AUDIO_RATE,
            n_fft=1024,
            hop_length=256,
            n_mels=64,
            power=2.0
        )

        log_mel = librosa.power_to_db(
            mel,
            ref=np.max
        )

        log_mel = (
            log_mel - log_mel.mean()
        ) / (
            log_mel.std() + 1e-6
        )

        tensor = torch.from_numpy(
            log_mel.astype(np.float32)
        ).unsqueeze(0).unsqueeze(0)

        label, confidence, top = self._predict(
            "audio",
            tensor
        )

        # ESC-50 is environmental sound classification.
        # It is NOT a trained emergency/distress classifier.
        # Therefore audio risk remains zero.

        return self._result(
            "audio",
            label,
            confidence,
            0.0,
            start,
            {
                "top_predictions": top,
                "risk_assessment": "not_available",
                "sample_rate": AUDIO_RATE,
                "dataset": "ESC-50"
            }
        )

    def predict_audio_file(self, file_path):

        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(file_path)

        audio, sample_rate = librosa.load(
            str(file_path),
            sr=None,
            mono=True
        )

        result = self.predict_audio_waveform(
            audio,
            sample_rate
        )

        result["details"]["source_file"] = str(file_path)

        return result

    # ========================================================
    # GESTURE DETECTION - PREPROCESSED NUMPY
    # ========================================================

    def predict_gesture_array(self, array_path):

        start = time.perf_counter()

        array_path = Path(array_path)

        if not array_path.exists():
            raise FileNotFoundError(array_path)

        image = np.load(array_path)

        if image.shape == (128, 128):
            image = image[..., np.newaxis]

        if image.shape != (128, 128, 1):
            raise ValueError(
                "Expected gesture array shape "
                f"(128, 128, 1), received {image.shape}"
            )

        if not np.all(np.isfinite(image)):
            raise ValueError(
                "Gesture array contains invalid values."
            )

        image = np.clip(
            image,
            0.0,
            1.0
        ).astype(np.float32)

        tensor = torch.from_numpy(
            image
        )

        # (128, 128, 1)
        # -> (1, 1, 128, 128)

        tensor = tensor.permute(
            2, 0, 1
        ).unsqueeze(0)

        label, confidence, top = self._predict(
            "gesture",
            tensor
        )

        return self._result(
            "gesture",
            label,
            confidence,
            0.0,
            start,
            {
                "top_predictions": top,
                "source_file": str(array_path),
                "risk_assessment": "not_available",
                "note": (
                    "Trained gesture labels do not include "
                    "SOS, HELP or EMERGENCY."
                )
            }
        )

    # ========================================================
    # GESTURE DETECTION - IMAGE
    # ========================================================


    # ========================================================
    # GESTURE DETECTION - LIVE FRAME WITH HAND ROI
    # ========================================================

    def predict_gesture_frame(
        self,
        frame_bgr,
        hand_roi=None
    ):

        if frame_bgr is None:
            raise ValueError("Empty camera frame.")

        if hand_roi is None:
            raise ValueError(
                "Provide hand_roi as (x1, y1, x2, y2). "
                "Automatic hand detection is not implemented."
            )

        x1, y1, x2, y2 = hand_roi

        height, width = frame_bgr.shape[:2]

        x1 = max(0, min(int(x1), width))
        x2 = max(0, min(int(x2), width))
        y1 = max(0, min(int(y1), height))
        y2 = max(0, min(int(y2), height))

        if x2 <= x1 or y2 <= y1:
            raise ValueError("Invalid hand ROI.")

        crop = frame_bgr[y1:y2, x1:x2]

        gray = cv2.cvtColor(
            crop,
            cv2.COLOR_BGR2GRAY
        )

        start = time.perf_counter()

        image = Image.fromarray(gray)

        tensor = self.gesture_transform(
            image
        ).unsqueeze(0)

        label, confidence, top = self._predict(
            "gesture",
            tensor
        )

        return self._result(
            "gesture",
            label,
            confidence,
            0.0,
            start,
            {
                "top_predictions": top,
                "hand_roi": [x1, y1, x2, y2],
                "risk_assessment": "not_available",
                "note": (
                    "A single hand pose is not an SOS "
                    "gesture sequence."
                )
            }
        )

    # ========================================================
    # SUSPICIOUS ACTIVITY DETECTION
    # Input: RGB image
    # ========================================================

    def predict_suspicious_image(self, image_path):

        start = time.perf_counter()

        image_path = Path(image_path)

        if not image_path.exists():
            raise FileNotFoundError(image_path)

        with Image.open(image_path) as image:

            image = image.convert("RGB")

            tensor = self.suspicious_transform(
                image
            ).unsqueeze(0)

        label, confidence, top = self._predict(
            "suspicious",
            tensor
        )

        normalized = label.lower()

        if normalized in (
            "fighting",
            "phone_snatching"
        ):

            risk = confidence

        elif normalized in (
            "running",
            "runing"
        ):

            risk = 0.15 * confidence

        else:

            risk = 0.0

        return self._result(
            "suspicious",
            label,
            confidence,
            risk,
            start,
            {
                "top_predictions": top,
                "source_file": str(image_path),
                "risk_note": (
                    "Heuristic score, not calibrated risk. "
                    "This is an image classifier, not a "
                    "temporal video action detector."
                )
            }
        )

    # ========================================================
    # MODEL STATUS
    # ========================================================

    def status(self):

        loaded_models = list(self.models.keys())

        return {
            "device": str(self.device),
            "loaded_models": loaded_models,
            "all_models_loaded": all(
                name in loaded_models
                for name in MODEL_NAMES
            ),
            "hardware_activation_authorized": False,
            "requires_human_confirmation": True
        }


# ============================================================
# COMMAND LINE INTERFACE
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="AEGIS-HER Unified Inference Service"
    )

    parser.add_argument(
        "--video",
        help="Path to video file"
    )

    parser.add_argument(
        "--audio",
        help="Path to audio file"
    )

    parser.add_argument(
        "--gesture",
        help="Path to gesture image or .npy file"
    )

    parser.add_argument(
        "--suspicious",
        help="Path to suspicious activity image"
    )

    parser.add_argument(
        "--webcam",
        action="store_true",
        help="Start live webcam video detection"
    )

    parser.add_argument(
        "--camera",
        type=int,
        default=0,
        help="Camera device index (default: 0)"
    )

    args = parser.parse_args()

    if not any([
        args.video,
        args.audio,
        args.gesture,
        args.suspicious,
        args.webcam
    ]):

        parser.print_help()
        return

    service = UnifiedInference()

    results = []

    # Video
    if args.video:

        results.append(
            service.predict_video_file(
                args.video
            )
        )

    # Audio
    if args.audio:

        results.append(
            service.predict_audio_file(
                args.audio
            )
        )

    # Gesture
    if args.gesture:

        gesture_path = Path(args.gesture)

        if gesture_path.suffix.lower() == ".npy":

            results.append(
                service.predict_gesture_array(
                    gesture_path
                )
            )

        else:

            results.append(
                service.predict_gesture_image(
                    gesture_path
                )
            )

    # Suspicious activity
    if args.suspicious:

        results.append(
            service.predict_suspicious_image(
                args.suspicious
            )
        )

    # Print results
    print("\n========== MODEL STATUS ==========")

    print(
        json.dumps(
            service.status(),
            indent=4
        )
    )

    if results:

        print("\n========== PREDICTIONS ==========")

        print(
            json.dumps(
                results,
                indent=4
            )
        )

    # Live webcam
    if args.webcam:

        service.run_live_webcam(
            camera_index=args.camera
        )


if __name__ == "__main__":
    main()
