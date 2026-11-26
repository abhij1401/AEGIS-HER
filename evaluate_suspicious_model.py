import json
import time
from pathlib import Path

import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

ROOT = Path(__file__).resolve().parent
METADATA = ROOT / "datasets/main_dataset/processed/test_metadata.csv"
MODEL_PATH = ROOT / "models/suspicious/suspicious_model.pth"
LABELS_PATH = ROOT / "models/suspicious/labels.json"

DEVICE = torch.device("cpu")
BATCH_SIZE = 32
IMAGE_SIZE = 128


class SuspiciousCNN(nn.Module):
    def __init__(self, num_classes):
        super().__init__()

        self.features = nn.Sequential(
            nn.Conv2d(3, 16, 3, padding=1),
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

            nn.Conv2d(64, 128, 3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(),
            nn.AdaptiveAvgPool2d((1, 1))
        )

        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(0.4),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, num_classes)
        )

    def forward(self, x):
        return self.classifier(self.features(x))


transform = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.5, 0.5, 0.5],
        std=[0.5, 0.5, 0.5]
    )
])


class SuspiciousTestDataset(Dataset):
    def __init__(self, dataframe, class_names):
        self.df = dataframe.reset_index(drop=True)
        self.class_to_index = {
            name: index for index, name in enumerate(class_names)
        }

    def __len__(self):
        return len(self.df)

    def __getitem__(self, index):
        row = self.df.iloc[index]
        image_path = ROOT / row["source_path"]

        with Image.open(image_path) as image:
            image = image.convert("RGB")
            image = transform(image)

        label = self.class_to_index[row["label"]]
        return image, label


def main():
    print("\nAEGIS-HER | SUSPICIOUS ACTIVITY EVALUATION")
    print("=" * 48)

    if not METADATA.exists() or not MODEL_PATH.exists():
        raise FileNotFoundError("Test metadata or model checkpoint missing.")

    with open(LABELS_PATH) as file:
        class_names = json.load(file)

    df = pd.read_csv(METADATA)
    df = df[df["modality"] == "image"].copy()
    df = df[df["label"].isin(class_names)].copy()

    print("[INFO] Classes:", class_names)
    print("[INFO] Test images:", len(df))

    missing = [
        path for path in df["source_path"]
        if not (ROOT / path).is_file()
    ]

    if missing:
        raise FileNotFoundError(
            f"{len(missing)} source images are missing. "
            f"Example: {missing[0]}"
        )

    dataset = SuspiciousTestDataset(df, class_names)
    loader = DataLoader(
        dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0
    )

    model = SuspiciousCNN(len(class_names)).to(DEVICE)
    state = torch.load(
        MODEL_PATH,
        map_location=DEVICE,
        weights_only=True
    )
    model.load_state_dict(state, strict=True)
    model.eval()

    print("[PASS] Existing checkpoint loaded successfully.")

    actuals = []
    predictions = []
    batch_latencies = []

    with torch.no_grad():
        for images, labels in loader:
            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            start = time.perf_counter()
            outputs = model(images)
            elapsed = time.perf_counter() - start

            batch_latencies.append(
                elapsed * 1000 / images.size(0)
            )

            predicted = outputs.argmax(dim=1)

            actuals.extend(labels.cpu().tolist())
            predictions.extend(predicted.cpu().tolist())

    accuracy = accuracy_score(actuals, predictions)

    print("\n========== TEST RESULTS ==========")
    print(f"Evaluated images: {len(actuals)}")
    print(f"Accuracy: {accuracy * 100:.2f}%")

    print("\nClassification Report:")
    print(classification_report(
        actuals,
        predictions,
        labels=list(range(len(class_names))),
        target_names=class_names,
        zero_division=0,
        digits=3
    ))

    print("Confusion Matrix:")
    matrix = confusion_matrix(
        actuals,
        predictions,
        labels=list(range(len(class_names)))
    )
    print(matrix)

    print("\nAverage model inference latency:",
          f"{sum(batch_latencies) / len(batch_latencies):.2f} ms/image")

    results = df[["record_id", "source_path", "label"]].copy()
    results["actual"] = [
        class_names[index] for index in actuals
    ]
    results["predicted"] = [
        class_names[index] for index in predictions
    ]
    results["correct"] = results["actual"] == results["predicted"]
    results.to_csv("suspicious_evaluation_results.csv", index=False)

    print("\n[PASS] Results saved to suspicious_evaluation_results.csv")


if __name__ == "__main__":
    main()
