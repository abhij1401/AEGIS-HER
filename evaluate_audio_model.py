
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


# =====================================================
# CONFIGURATION
# =====================================================

ROOT = Path(__file__).resolve().parent

CSV_PATH = ROOT / "datasets/audio/raw/ESC-50/meta/esc50.csv"
FEATURE_DIR = ROOT / "datasets/audio/processed/features"

MODEL_PATH = ROOT / "models/audio/audio_model.pth"
LABELS_PATH = ROOT / "models/audio/labels.json"

DEVICE = torch.device("cpu")


# =====================================================
# SAME ARCHITECTURE AS TRAINING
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
# LOAD MODEL
# =====================================================

def load_model():

    with open(LABELS_PATH, "r") as f:
        labels = json.load(f)

    if isinstance(labels, dict):
        labels = [
            label
            for label, index in sorted(
                labels.items(),
                key=lambda item: item[1]
            )
        ]

    model = AudioCNN(len(labels)).to(DEVICE)

    checkpoint = torch.load(
        MODEL_PATH,
        map_location=DEVICE,
        weights_only=True
    )

    model.load_state_dict(checkpoint, strict=True)
    model.eval()

    print("[PASS] Audio model loaded successfully.")
    print("[INFO] Classes:", len(labels))
    print("[INFO] Device:", DEVICE)

    return model, labels


# =====================================================
# LOAD TEST DATA
# =====================================================

def load_test_data(labels):

    df = pd.read_csv(CSV_PATH)

    # Use only the original test fold
    test_df = df[df["fold"] == 5].copy()

    if test_df.empty:
        raise RuntimeError("No samples found in test fold 5.")

    class_to_index = {
        label: index
        for index, label in enumerate(labels)
    }

    features = []
    actual_labels = []
    filenames = []

    skipped = 0

    for _, row in test_df.iterrows():

        feature_path = (
            FEATURE_DIR / (Path(row["filename"]).stem + ".npy")
        )

        if not feature_path.exists():
            print("[SKIP] Missing:", feature_path)
            skipped += 1
            continue

        label = row["category"]

        if label not in class_to_index:
            print("[SKIP] Unknown label:", label)
            skipped += 1
            continue

        x = np.load(feature_path).astype(np.float32)

        if x.ndim == 3 and x.shape[0] == 1:
            x = x.squeeze(0)

        if x.ndim != 2:
            print("[SKIP] Invalid feature shape:", feature_path)
            skipped += 1
            continue

        # EXACT normalization used during training
        x = (x - x.mean()) / (x.std() + 1e-6)

        features.append(x)
        actual_labels.append(class_to_index[label])
        filenames.append(row["filename"])

    if not features:
        raise RuntimeError("No valid test features found.")

    print("\nTest samples expected:", len(test_df))
    print("Successfully loaded:", len(features))
    print("Skipped:", skipped)

    return features, actual_labels, filenames


# =====================================================
# EVALUATION
# =====================================================

def evaluate():

    print("\n" + "=" * 55)
    print("AEGIS-HER | AUDIO MODEL EVALUATION")
    print("=" * 55)

    model, labels = load_model()

    features, actual, filenames = load_test_data(labels)

    predictions = []
    latencies = []

    print("\nEvaluating test samples...")

    with torch.inference_mode():

        for index, feature in enumerate(features):

            tensor = torch.from_numpy(
                feature
            ).unsqueeze(0).unsqueeze(0).to(DEVICE)

            start = time.perf_counter()

            output = model(tensor)

            latency = (
                time.perf_counter() - start
            ) * 1000

            prediction = output.argmax(dim=1).item()

            predictions.append(prediction)
            latencies.append(latency)

            if (index + 1) % 50 == 0:
                print(
                    f"Evaluated {index + 1}/{len(features)} samples"
                )

    # =================================================
    # METRICS
    # =================================================

    accuracy = accuracy_score(actual, predictions)

    print("\n" + "=" * 55)
    print("AUDIO MODEL EVALUATION RESULTS")
    print("=" * 55)

    print("Total evaluated:", len(predictions))
    print(f"Accuracy: {accuracy * 100:.2f}%")

    print("\nClassification Report:\n")

    print(
        classification_report(
            actual,
            predictions,
            labels=list(range(len(labels))),
            target_names=labels,
            zero_division=0,
            digits=3
        )
    )

    print("Confusion Matrix:\n")

    matrix = confusion_matrix(
        actual,
        predictions,
        labels=list(range(len(labels)))
    )

    print(matrix)

    print("\nLatency Results:")

    print(f"Average: {np.mean(latencies):.2f} ms")
    print(f"Minimum: {np.min(latencies):.2f} ms")
    print(f"Maximum: {np.max(latencies):.2f} ms")

    print(
        f"Model-only throughput: "
        f"{1000 / np.mean(latencies):.2f} samples/sec"
    )

    # Save detailed results
    results = pd.DataFrame({
        "filename": filenames,
        "actual": [labels[i] for i in actual],
        "predicted": [labels[i] for i in predictions],
        "correct": [
            a == p for a, p in zip(actual, predictions)
        ],
        "latency_ms": latencies
    })

    output_path = ROOT / "audio_evaluation_results.csv"
    results.to_csv(output_path, index=False)

    print("\nDetailed results saved to:")
    print(output_path)

    print("\nEvaluation completed.")


if __name__ == "__main__":
    evaluate()
