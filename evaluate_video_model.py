
import time
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

from aegis.perception.video_detector import VideoDetector

BASE = Path("datasets/video/processed")
METADATA = BASE / "test_metadata.csv"

detector = VideoDetector()
df = pd.read_csv(METADATA)

y_true = []
y_pred = []
latencies = []
skipped = 0

print(f"\nEvaluating all {len(df)} test videos...\n")

for _, row in df.iterrows():
    video_path = (
        Path("datasets/video/raw/archive/Real Life Violence Dataset")
        / row["source_video"]
    )

    cap = cv2.VideoCapture(str(video_path))

    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    if not cap.isOpened() or total < 1:
        skipped += 1
        cap.release()
        continue

    frames = []

    indices = np.linspace(0, total - 1, 25, dtype=int)

    for index in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(index))
        success, frame = cap.read()

        if not success:
            break

        frames.append(frame)

    cap.release()

    if len(frames) != 25:
        skipped += 1
        continue

    start = time.perf_counter()
    result = detector.predict(frames)
    latency = (time.perf_counter() - start) * 1000

    y_true.append(row["label"])
    y_pred.append(result["label"])
    latencies.append(latency)

print("\n========== FINAL VIDEO EVALUATION ==========")

if not y_true:
    print("No videos evaluated. Check dataset paths.")
    raise SystemExit(1)

classes = ["NonViolence", "Violence"]

print(f"Total test videos: {len(df)}")
print(f"Successfully evaluated: {len(y_true)}")
print(f"Skipped: {skipped}")
print(f"Accuracy: {accuracy_score(y_true, y_pred):.2%}")

print("\nClassification Report:")
print(classification_report(
    y_true, y_pred, labels=classes, zero_division=0
))

print("Confusion Matrix:")
print(confusion_matrix(y_true, y_pred, labels=classes))

print(f"\nAverage latency: {np.mean(latencies):.2f} ms")
print(f"Average inference FPS: {1000 / np.mean(latencies):.2f}")

print("\nEvaluation completed.")
