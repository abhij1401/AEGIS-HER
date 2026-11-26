
from pathlib import Path
import json
import random

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader


# ---------------- CONFIGURATION ----------------

ROOT = Path(__file__).resolve().parents[1]

CSV_PATH = ROOT / "datasets/audio/raw/ESC-50/meta/esc50.csv"
FEATURE_DIR = ROOT / "datasets/audio/processed/features"

MODEL_DIR = ROOT / "models/audio"
MODEL_PATH = MODEL_DIR / "audio_model.pth"
LABELS_PATH = MODEL_DIR / "labels.json"

EPOCHS = 20
BATCH_SIZE = 16
LR = 0.001
SEED = 42

DEVICE = torch.device("cpu")


# ---------------- REPRODUCIBILITY ----------------

random.seed(SEED)
np.random.seed(SEED)
torch.manual_seed(SEED)


# ---------------- LOAD DATA ----------------

def load_data():

    df = pd.read_csv(CSV_PATH)

    df["feature_path"] = df["filename"].apply(
        lambda x: FEATURE_DIR / (Path(x).stem + ".npy")
    )

    missing = df[~df["feature_path"].apply(Path.exists)]

    if len(missing):
        raise FileNotFoundError(
            f"{len(missing)} feature files missing. "
            f"Examples: {missing['filename'].head().tolist()}"
        )

    classes = sorted(df["category"].unique())

    print(f"Samples: {len(df)}")
    print(f"Classes: {len(classes)}")
    print("Fold counts:", df["fold"].value_counts().sort_index().to_dict())

    return df, classes


# ---------------- DATASET ----------------

class AudioDataset(Dataset):

    def __init__(self, df, class_to_index):
        self.df = df.reset_index(drop=True)
        self.class_to_index = class_to_index

    def __len__(self):
        return len(self.df)

    def __getitem__(self, index):

        row = self.df.iloc[index]

        x = np.load(row["feature_path"]).astype(np.float32)

        if x.ndim == 3 and x.shape[0] == 1:
            x = x.squeeze(0)

        if x.ndim != 2:
            raise ValueError(f"Invalid feature shape: {x.shape}")

        x = (x - x.mean()) / (x.std() + 1e-6)

        x = torch.from_numpy(x).unsqueeze(0)

        y = self.class_to_index[row["category"]]
        y = torch.tensor(y, dtype=torch.long)

        return x, y


# ---------------- CNN FROM SCRATCH ----------------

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


# ---------------- EVALUATION ----------------

def evaluate(model, loader, criterion):

    model.eval()

    total_loss = 0
    correct = 0
    total = 0

    with torch.no_grad():

        for x, y in loader:

            x, y = x.to(DEVICE), y.to(DEVICE)

            output = model(x)

            loss = criterion(output, y)

            total_loss += loss.item() * y.size(0)

            predictions = output.argmax(dim=1)

            correct += (predictions == y).sum().item()
            total += y.size(0)

    return total_loss / total, 100 * correct / total


# ---------------- TRAINING ----------------

def main():

    print("=" * 55)
    print("AEGIS-HER | AUDIO MODEL TRAINING")
    print("=" * 55)

    df, classes = load_data()

    class_to_index = {
        name: i for i, name in enumerate(classes)
    }

    train_df = df[df["fold"].isin([1, 2, 3])]
    val_df = df[df["fold"] == 4]
    test_df = df[df["fold"] == 5]

    train_loader = DataLoader(
        AudioDataset(train_df, class_to_index),
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0
    )

    val_loader = DataLoader(
        AudioDataset(val_df, class_to_index),
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0
    )

    test_loader = DataLoader(
        AudioDataset(test_df, class_to_index),
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0
    )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    model = AudioCNN(len(classes)).to(DEVICE)

    criterion = nn.CrossEntropyLoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=LR
    )

    best_val_accuracy = 0

    print("\nTraining samples:", len(train_df))
    print("Validation samples:", len(val_df))
    print("Testing samples:", len(test_df))
    print("Device:", DEVICE)

    for epoch in range(EPOCHS):

        model.train()

        running_loss = 0
        correct = 0
        total = 0

        for x, y in train_loader:

            x, y = x.to(DEVICE), y.to(DEVICE)

            optimizer.zero_grad()

            output = model(x)
            loss = criterion(output, y)

            loss.backward()
            optimizer.step()

            running_loss += loss.item() * y.size(0)

            predictions = output.argmax(dim=1)

            correct += (predictions == y).sum().item()
            total += y.size(0)

        train_loss = running_loss / total
        train_accuracy = 100 * correct / total

        val_loss, val_accuracy = evaluate(
            model, val_loader, criterion
        )

        print(
            f"Epoch [{epoch+1}/{EPOCHS}] "
            f"Train Loss: {train_loss:.4f} "
            f"Train Acc: {train_accuracy:.2f}% "
            f"Val Loss: {val_loss:.4f} "
            f"Val Acc: {val_accuracy:.2f}%"
        )

        if val_accuracy > best_val_accuracy:

            best_val_accuracy = val_accuracy

            torch.save(model.state_dict(), MODEL_PATH)

    print("\nLoading best model for final testing...")

    model.load_state_dict(
        torch.load(MODEL_PATH, map_location=DEVICE)
    )

    test_loss, test_accuracy = evaluate(
        model, test_loader, criterion
    )

    with open(LABELS_PATH, "w") as f:
        json.dump(classes, f, indent=4)

    print("\n" + "=" * 55)
    print("AUDIO TRAINING COMPLETED")
    print("=" * 55)

    print(f"Best Validation Accuracy: {best_val_accuracy:.2f}%")
    print(f"Test Accuracy: {test_accuracy:.2f}%")
    print(f"Test Loss: {test_loss:.4f}")

    print("\nSaved model:", MODEL_PATH)
    print("Saved labels:", LABELS_PATH)


if __name__ == "__main__":
    main()
