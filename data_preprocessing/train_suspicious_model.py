
import json
import subprocess
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, transforms
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

# ---------------- CONFIGURATION ----------------

ROOT = Path(__file__).resolve().parent.parent

DATA_DIR = ROOT / "datasets/main_dataset/processed/images"
RAW_DIR = ROOT / "datasets/main_dataset/raw/Dataset for Human Activity Recognition"

MODEL_DIR = ROOT / "models/suspicious"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_DIR = DATA_DIR / "train"
TEST_DIR = DATA_DIR / "test"

IMAGE_SIZE = 128
BATCH_SIZE = 32
EPOCHS = 15
LEARNING_RATE = 0.001

DEVICE = torch.device("cpu")

torch.manual_seed(42)
np.random.seed(42)


# ---------------- EXTRACT DATASET ----------------

def extract_dataset():

    if not TRAIN_DIR.exists():
        print("Extracting training dataset...")
        TRAIN_DIR.mkdir(parents=True, exist_ok=True)

        subprocess.run(
            ["unrar", "x", "-o+", str(RAW_DIR / "train.rar"),
             str(DATA_DIR)],
            check=True
        )

    if not TEST_DIR.exists():
        print("Extracting testing dataset...")
        TEST_DIR.mkdir(parents=True, exist_ok=True)

        subprocess.run(
            ["unrar", "x", "-o+", str(RAW_DIR / "test.rar"),
             str(DATA_DIR)],
            check=True
        )

    print("Dataset extraction completed.")


# ---------------- IMAGE TRANSFORMS ----------------

train_transform = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomRotation(10),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.5, 0.5, 0.5],
        std=[0.5, 0.5, 0.5]
    )
])

eval_transform = transforms.Compose([
    transforms.Resize((IMAGE_SIZE, IMAGE_SIZE)),
    transforms.ToTensor(),
    transforms.Normalize(
        mean=[0.5, 0.5, 0.5],
        std=[0.5, 0.5, 0.5]
    )
])


# ---------------- CNN MODEL FROM SCRATCH ----------------

class SuspiciousCNN(nn.Module):

    def __init__(self, num_classes):

        super().__init__()

        self.features = nn.Sequential(

            nn.Conv2d(3, 16, kernel_size=3, padding=1),
            nn.BatchNorm2d(16),
            nn.ReLU(),
            nn.MaxPool2d(2),

            nn.Conv2d(16, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2),

            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(2),

            nn.Conv2d(64, 128, kernel_size=3, padding=1),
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
        x = self.features(x)
        return self.classifier(x)


# ---------------- EVALUATION ----------------

def evaluate(model, loader, criterion, class_names):

    model.eval()

    total_loss = 0
    predictions = []
    actuals = []

    with torch.no_grad():

        for images, labels in loader:

            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            outputs = model(images)

            loss = criterion(outputs, labels)
            total_loss += loss.item()

            predicted = outputs.argmax(dim=1)

            predictions.extend(predicted.cpu().numpy())
            actuals.extend(labels.cpu().numpy())

    accuracy = accuracy_score(actuals, predictions)

    return (
        total_loss / len(loader),
        accuracy,
        actuals,
        predictions
    )


# ---------------- MAIN TRAINING ----------------

def main():

    extract_dataset()

    train_dataset = datasets.ImageFolder(
        TRAIN_DIR,
        transform=train_transform
    )

    val_dataset = datasets.ImageFolder(
        TRAIN_DIR,
        transform=eval_transform
    )

    test_dataset = datasets.ImageFolder(
        TEST_DIR,
        transform=eval_transform
    )

    class_names = train_dataset.classes

    if class_names != test_dataset.classes:
        raise ValueError(
            "Training and testing classes do not match."
        )

    print("\nClasses:", class_names)
    print("Training images:", len(train_dataset))
    print("Testing images:", len(test_dataset))

    # Stratified validation split
    indices = np.arange(len(train_dataset))
    targets = np.array(train_dataset.targets)

    train_indices, val_indices = train_test_split(
        indices,
        test_size=0.15,
        random_state=42,
        stratify=targets
    )

    train_loader = DataLoader(
        Subset(train_dataset, train_indices),
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0
    )

    val_loader = DataLoader(
        Subset(val_dataset, val_indices),
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0
    )

    model = SuspiciousCNN(
        num_classes=len(class_names)
    ).to(DEVICE)

    criterion = nn.CrossEntropyLoss()

    optimizer = torch.optim.Adam(
        model.parameters(),
        lr=LEARNING_RATE
    )

    best_val_accuracy = 0.0

    print("\nStarting training from scratch...\n")

    for epoch in range(EPOCHS):

        model.train()

        total_loss = 0
        correct = 0
        total = 0

        for images, labels in train_loader:

            images = images.to(DEVICE)
            labels = labels.to(DEVICE)

            optimizer.zero_grad()

            outputs = model(images)
            loss = criterion(outputs, labels)

            loss.backward()
            optimizer.step()

            total_loss += loss.item()

            predictions = outputs.argmax(dim=1)

            correct += (predictions == labels).sum().item()
            total += labels.size(0)

        train_accuracy = correct / total

        val_loss, val_accuracy, _, _ = evaluate(
            model,
            val_loader,
            criterion,
            class_names
        )

        print(
            f"Epoch [{epoch + 1}/{EPOCHS}] "
            f"Train Loss: {total_loss / len(train_loader):.4f} "
            f"Train Acc: {train_accuracy:.4f} "
            f"Val Loss: {val_loss:.4f} "
            f"Val Acc: {val_accuracy:.4f}"
        )

        if val_accuracy > best_val_accuracy:

            best_val_accuracy = val_accuracy

            torch.save(
                model.state_dict(),
                MODEL_DIR / "suspicious_model.pth"
            )

    # ---------------- FINAL TEST ----------------

    print("\nLoading best model for final testing...")

    model.load_state_dict(
        torch.load(
            MODEL_DIR / "suspicious_model.pth",
            map_location=DEVICE
        )
    )

    test_loss, test_accuracy, actuals, predictions = evaluate(
        model,
        test_loader,
        criterion,
        class_names
    )

    print("\n========== FINAL TEST RESULTS ==========")

    print(f"Test Loss: {test_loss:.4f}")
    print(f"Test Accuracy: {test_accuracy:.4f}")

    print("\nClassification Report:")

    report = classification_report(
        actuals,
        predictions,
        labels=list(range(len(class_names))),
        target_names=class_names,
        zero_division=0
    )

    print(report)

    print("\nConfusion Matrix:")
    matrix = confusion_matrix(
        actuals,
        predictions,
        labels=list(range(len(class_names)))
    )
    print(matrix)

    # Save labels and evaluation results
    with open(MODEL_DIR / "labels.json", "w") as f:
        json.dump(class_names, f, indent=4)

    with open(MODEL_DIR / "evaluation.json", "w") as f:
        json.dump({
            "test_accuracy": test_accuracy,
            "test_loss": test_loss,
            "best_validation_accuracy": best_val_accuracy,
            "classification_report": classification_report(
                actuals,
                predictions,
                labels=list(range(len(class_names))),
                target_names=class_names,
                output_dict=True,
                zero_division=0
            ),
            "confusion_matrix": matrix.tolist()
        }, f, indent=4)

    print("\nModel saved successfully!")
    print("Location:", MODEL_DIR)


if __name__ == "__main__":
    main()
