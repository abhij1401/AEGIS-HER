"""
AEGIS-HER Live Video Detector
Uses the existing trained VideoCNN model.
Input: 25 RGB frames, 128x128, normalized to [0, 1].
"""

import json
import time
from collections import deque
from pathlib import Path

import cv2
import numpy as np
import torch
import torch.nn as nn


ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = ROOT / "models/video/video_model.pth"
LABEL_PATH = ROOT / "models/video/labels.json"

FRAME_COUNT = 25
FRAME_SIZE = 128
DEVICE = torch.device("cpu")


# Same architecture used during training
class VideoCNN(nn.Module):

    def __init__(self, num_classes):
        super().__init__()

        self.features = nn.Sequential(
            nn.Conv3d(3, 8, kernel_size=3, padding=1),
            nn.BatchNorm3d(8),
            nn.ReLU(),
            nn.MaxPool3d((1, 2, 2)),

            nn.Conv3d(8, 16, kernel_size=3, padding=1),
            nn.BatchNorm3d(16),
            nn.ReLU(),
            nn.MaxPool3d((2, 2, 2)),

            nn.Conv3d(16, 32, kernel_size=3, padding=1),
            nn.BatchNorm3d(32),
            nn.ReLU(),
            nn.MaxPool3d((2, 2, 2)),

            nn.AdaptiveAvgPool3d((1, 1, 1))
        )

        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.3),
            nn.Linear(32, num_classes)
        )

    def forward(self, x):
        return self.classifier(self.features(x))


class VideoDetector:

    def __init__(self):

        if not MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Video model not found: {MODEL_PATH}"
            )

        if not LABEL_PATH.exists():
            raise FileNotFoundError(
                f"Labels file not found: {LABEL_PATH}"
            )

        with open(LABEL_PATH, "r") as file:
            label_map = json.load(file)

        # Training saved labels as {label: index}
        self.labels = [
            label for label, index in
            sorted(label_map.items(), key=lambda item: item[1])
        ]

        self.model = VideoCNN(len(self.labels)).to(DEVICE)

        state_dict = torch.load(
            MODEL_PATH,
            map_location=DEVICE,
            weights_only=True
        )

        self.model.load_state_dict(state_dict, strict=True)
        self.model.eval()

        self.frames = deque(maxlen=FRAME_COUNT)
        self.frame_counter = 0
        self.inference_interval = 5

        print("[PASS] Video model loaded successfully.")

    @staticmethod
    def preprocess_frame(frame):

        if frame is None:
            raise ValueError("Received an empty frame.")

        # Webcam gives BGR; training used RGB.
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        frame = cv2.resize(
            frame,
            (FRAME_SIZE, FRAME_SIZE)
        )

        frame = frame.astype(np.float32) / 255.0

        return frame

    def predict(self, frames):

        if len(frames) != FRAME_COUNT:
            raise ValueError("Exactly 25 frames are required.")

        processed = [
            self.preprocess_frame(frame)
            for frame in frames
        ]

        # (25, 128, 128, 3) -> (1, 3, 25, 128, 128)
        video = np.stack(processed, axis=0)

        video = torch.from_numpy(video)
        video = video.permute(3, 0, 1, 2).unsqueeze(0)

        video = video.to(DEVICE)

        with torch.no_grad():

            outputs = self.model(video)
            probabilities = torch.softmax(outputs, dim=1)

            confidence, prediction = torch.max(
                probabilities,
                dim=1
            )

        index = prediction.item()
        label = self.labels[index]
        score = confidence.item()

        return {
            "modality": "video",
            "label": label,
            "confidence": round(score, 4),
            "risk_score": (
                score if label.lower() in
                ["violence", "violent", "fighting"]
                else 0.0
            ),
            "timestamp": time.time()
        }

    def process_frame(self, frame):

        self.frames.append(frame)
        self.frame_counter += 1

        if len(self.frames) < FRAME_COUNT:
            return None

        # Run inference every 5 frames to reduce CPU load.
        if self.frame_counter % self.inference_interval != 0:
            return None

        return self.predict(list(self.frames))

    def reset(self):

        self.frames.clear()
        self.frame_counter = 0


if __name__ == "__main__":

    detector = VideoDetector()

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():
        raise RuntimeError("Could not open webcam.")

    print("Webcam started. Press Q to stop.")

    try:
        while True:

            success, frame = camera.read()

            if not success:
                print("Could not read webcam frame.")
                break

            result = detector.process_frame(frame)

            if result is not None:

                print(
                    f"Prediction: {result['label']} | "
                    f"Confidence: {result['confidence']:.2%}"
                )

                cv2.putText(
                    frame,
                    f"{result['label']} ({result['confidence']:.2%})",
                    (10, 35),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 0),
                    2
                )

            cv2.imshow("AEGIS-HER Video Detection", frame)

            if cv2.waitKey(1) & 0xFF == ord("q"):
                break

    finally:
        camera.release()
        cv2.destroyAllWindows()
