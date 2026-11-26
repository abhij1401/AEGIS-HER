
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader


# Configuration
ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "datasets/video/processed"
MODEL_DIR = ROOT / "models/video"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

DEVICE = torch.device("cpu")

EPOCHS = 15
BATCH_SIZE = 2
LEARNING_RATE = 0.001


# Dataset: existing preprocessed video sequences
class VideoDataset(Dataset):

    def __init__(self, metadata, label_map):
        self.metadata = metadata.reset_index(drop=True)
        self.label_map = label_map

    def __len__(self):
        return len(self.metadata)

    def __getitem__(self, index):

        row = self.metadata.iloc[index]

        video_path = ROOT / row["sequence_path"]

        video = np.load(video_path).astype(np.float32)

        # Expected shape: (25, 128, 128, 3)
        if video.ndim != 4 or video.shape[-1] != 3:
            raise ValueError(
                f"Invalid video shape: {video.shape}"
            )

        # Convert to (Channels, Frames, Height, Width)
        video = torch.from_numpy(video).permute(3, 0, 1, 2)

        label = self.label_map[row["label"]]

        return video, torch.tensor(label, dtype=torch.long)


# 3D CNN architecture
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


# Training
def train():

    train_csv = DATA_DIR / "train_metadata.csv"
    val_csv = DATA_DIR / "val_metadata.csv"

    train_df = pd.read_csv(train_csv)
    val_df = pd.read_csv(val_csv)

    required_columns = {"sequence_path", "label"}

    if not required_columns.issubset(train_df.columns):
        raise ValueError("Required columns missing from training metadata.")

    if not required_columns.issubset(val_df.columns):
        raise ValueError("Required columns missing from validation metadata.")

    labels = sorted(
        set(train_df["label"]) | set(val_df["label"])
    )

    label_map = {
        label: index
        for index, label in enumerate(labels)
    }

    train_dataset = VideoDataset(train_df, label_map)
    val_dataset = VideoDataset(val_df, label_map)

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0
    )

    model = VideoCNN(len(labels)).to(DEVICE)

    criterion = nn.CrossEntropyLoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=LEARNING_RATE
    )

    best_accuracy = 0.0

    print(f"Training videos: {len(train_dataset)}")
    print(f"Validation videos: {len(val_dataset)}")
    print(f"Classes: {labels}")
    print(f"Device: {DEVICE}")

    for epoch in range(EPOCHS):

        model.train()
        total_loss = 0.0

        for videos, targets in train_loader:

            videos = videos.to(DEVICE)
            targets = targets.to(DEVICE)

            optimizer.zero_grad()

            outputs = model(videos)
            loss = criterion(outputs, targets)

            loss.backward()
            optimizer.step()

            total_loss += loss.item()

        # Validation
        model.eval()

        correct = 0
        total = 0

        with torch.no_grad():

            for videos, targets in val_loader:

                outputs = model(videos.to(DEVICE))
                predictions = outputs.argmax(dim=1)

                correct += (
                    predictions.cpu() == targets
                ).sum().item()

                total += targets.size(0)

        accuracy = 100 * correct / total
        avg_loss = total_loss / len(train_loader)

        print(
            f"Epoch {epoch + 1}/{EPOCHS} | "
            f"Loss: {avg_loss:.4f} | "
            f"Validation Accuracy: {accuracy:.2f}%"
        )

        if accuracy > best_accuracy:

            best_accuracy = accuracy

            torch.save(
                model.state_dict(),
                MODEL_DIR / "video_model.pth"
            )

    with open(MODEL_DIR / "labels.json", "w") as file:
        json.dump(label_map, file, indent=4)

    print("\nVideo model training completed.")
    print(f"Best validation accuracy: {best_accuracy:.2f}%")
    print(f"Model saved in: {MODEL_DIR}")


if __name__ == "__main__":
    train()
