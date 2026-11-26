
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "datasets/gesture/processed"
MODEL_PATH = ROOT / "models/gesture/gesture_model.pth"
LABELS_PATH = ROOT / "models/gesture/labels.json"

DEVICE = torch.device("cpu")


# Same architecture used during training
class GestureCNN(nn.Module):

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
            nn.MaxPool2d(2),

            nn.AdaptiveAvgPool2d((1, 1))
        )

        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.3),
            nn.Linear(64, num_classes)
        )

    def forward(self, x):
        return self.classifier(self.features(x))


def evaluate():

    print("\n" + "=" * 55)
    print("AEGIS-HER | GESTURE MODEL EVALUATION")
    print("=" * 55)

    # Load labels
    with open(LABELS_PATH, "r") as f:
        label_map = json.load(f)

    labels = [
        label for label, index in
        sorted(label_map.items(), key=lambda item: item[1])
    ]

    # Load saved model
    model = GestureCNN(len(labels)).to(DEVICE)

    checkpoint = torch.load(
        MODEL_PATH,
        map_location=DEVICE,
        weights_only=True
    )

    model.load_state_dict(checkpoint, strict=True)
    model.eval()

    print("[PASS] Gesture model loaded successfully.")
    print("[INFO] Classes:", len(labels))
    print("[INFO] Device:", DEVICE)

    # Load untouched test split
    test_path = DATA_DIR / "test_metadata.csv"

    if not test_path.exists():
        raise FileNotFoundError(test_path)

    df = pd.read_csv(test_path)

    if not {"processed_path", "gesture_label"}.issubset(df.columns):
        raise ValueError("Required metadata columns are missing.")

    label_to_index = {
        label: index for index, label in enumerate(labels)
    }

    actual = []
    predictions = []
    filenames = []
    latencies = []

    print("\nTest samples expected:", len(df))
    print("\nEvaluating test samples...")

    skipped = 0

    with torch.inference_mode():

        for index, row in df.iterrows():

            image_path = ROOT / row["processed_path"]

            if not image_path.exists():
                skipped += 1
                continue

            label = row["gesture_label"]

            if label not in label_to_index:
                skipped += 1
                continue

            image = np.load(image_path).astype(np.float32)
            image = np.squeeze(image)

            if image.shape != (128, 128):
                skipped += 1
                continue

            tensor = torch.from_numpy(image)
            tensor = tensor.unsqueeze(0).unsqueeze(0).to(DEVICE)

            start = time.perf_counter()
            output = model(tensor)
            latency = (time.perf_counter() - start) * 1000

            predicted = output.argmax(dim=1).item()

            actual.append(label_to_index[label])
            predictions.append(predicted)
            filenames.append(str(row["processed_path"]))
            latencies.append(latency)

            if len(actual) % 500 == 0:
                print(f"Evaluated {len(actual)} samples")

    if not actual:
        raise RuntimeError("No valid gesture test samples found.")

    # Metrics
    accuracy = accuracy_score(actual, predictions)

    print("\n" + "=" * 55)
    print("GESTURE MODEL EVALUATION RESULTS")
    print("=" * 55)

    print("Expected samples:", len(df))
    print("Evaluated samples:", len(actual))
    print("Skipped samples:", skipped)
    print(f"Accuracy: {accuracy * 100:.2f}%")

    print("\nClassification Report:\n")

    print(classification_report(
        actual,
        predictions,
        labels=list(range(len(labels))),
        target_names=labels,
        zero_division=0,
        digits=3
    ))

    print("Confusion Matrix:\n")

    print(confusion_matrix(
        actual,
        predictions,
        labels=list(range(len(labels)))
    ))

    print("\nLatency Results:")
    print(f"Average: {np.mean(latencies):.2f} ms")
    print(f"Minimum: {np.min(latencies):.2f} ms")
    print(f"Maximum: {np.max(latencies):.2f} ms")

    print(
        f"Model-only throughput: "
        f"{1000 / np.mean(latencies):.2f} samples/sec"
    )

    # Save detailed predictions
    results = pd.DataFrame({
        "image": filenames,
        "actual": [labels[i] for i in actual],
        "predicted": [labels[i] for i in predictions],
        "correct": [
            a == p for a, p in zip(actual, predictions)
        ],
        "latency_ms": latencies
    })

    output_path = ROOT / "gesture_evaluation_results.csv"
    results.to_csv(output_path, index=False)

    print("\nResults saved:", output_path)
    print("\nGesture evaluation completed.")


if __name__ == "__main__":
    evaluate()
