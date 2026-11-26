
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader


# Configuration
ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "datasets/gesture/processed"
MODEL_DIR = ROOT / "models/gesture"

MODEL_DIR.mkdir(parents=True, exist_ok=True)

DEVICE = torch.device("cpu")
EPOCHS = 15
BATCH_SIZE = 32
LEARNING_RATE = 0.001


# Dataset using existing preprocessing metadata
class GestureDataset(Dataset):

    def __init__(self, metadata, label_map):
        self.metadata = metadata.reset_index(drop=True)
        self.label_map = label_map

    def __len__(self):
        return len(self.metadata)

    def __getitem__(self, index):

        row = self.metadata.iloc[index]

        image_path = ROOT / row["processed_path"]

        image = np.load(image_path).astype(np.float32)
        image = np.squeeze(image)

        if image.shape != (128, 128):
            raise ValueError(
                f"Invalid image shape: {image.shape}"
            )

        image = torch.from_numpy(image).unsqueeze(0)

        label = self.label_map[row["gesture_label"]]

        return image, torch.tensor(label, dtype=torch.long)


# CNN architecture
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


# Training
def train():

    train_csv = DATA_DIR / "train_metadata.csv"
    val_csv = DATA_DIR / "val_metadata.csv"

    train_df = pd.read_csv(train_csv)
    val_df = pd.read_csv(val_csv)

    required_columns = {"processed_path", "gesture_label"}

    if not required_columns.issubset(train_df.columns):
        raise ValueError("Required columns missing from training metadata.")

    if not required_columns.issubset(val_df.columns):
        raise ValueError("Required columns missing from validation metadata.")

    labels = sorted(
        set(train_df["gesture_label"]) |
        set(val_df["gesture_label"])
    )

    label_map = {
        label: index
        for index, label in enumerate(labels)
    }

    train_dataset = GestureDataset(train_df, label_map)
    val_dataset = GestureDataset(val_df, label_map)

    train_loader = DataLoader(
        train_dataset,
        batch_size=BATCH_SIZE,
        shuffle=True
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False
    )

    model = GestureCNN(len(labels)).to(DEVICE)

    criterion = nn.CrossEntropyLoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=LEARNING_RATE
    )

    best_accuracy = 0.0

    print(f"Training samples: {len(train_dataset)}")
    print(f"Validation samples: {len(val_dataset)}")
    print(f"Gesture classes: {len(labels)}")
    print(f"Device: {DEVICE}")

    for epoch in range(EPOCHS):

        model.train()
        total_loss = 0.0

        for images, targets in train_loader:

            images = images.to(DEVICE)
            targets = targets.to(DEVICE)

            optimizer.zero_grad()

            outputs = model(images)
            loss = criterion(outputs, targets)

            loss.backward()
            optimizer.step()

            total_loss += loss.item()

        # Validation
        model.eval()

        correct = 0
        total = 0

        with torch.no_grad():

            for images, targets in val_loader:

                outputs = model(images.to(DEVICE))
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
                MODEL_DIR / "gesture_model.pth"
            )

    with open(MODEL_DIR / "labels.json", "w") as file:
        json.dump(label_map, file, indent=4)

    print("\nGesture model training completed.")
    print(f"Best validation accuracy: {best_accuracy:.2f}%")
    print(f"Model saved in: {MODEL_DIR}")


if __name__ == "__main__":
    train()
