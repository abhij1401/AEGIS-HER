
"""
AEGIS-HER: Shared trained model loader.

Loads the four existing CNN checkpoints.
No model training takes place here.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import torch
import torch.nn as nn


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_ROOT = PROJECT_ROOT / "models"


# ---------------------------------------------------------
# MODEL ARCHITECTURES
# These must match the architectures used during training.
# ---------------------------------------------------------

class VideoCNN(nn.Module):
    def __init__(self, num_classes):
        super().__init__()

        self.features = nn.Sequential(
            nn.Conv3d(3, 8, 3, padding=1),
            nn.BatchNorm3d(8),
            nn.ReLU(),
            nn.MaxPool3d((1, 2, 2)),

            nn.Conv3d(8, 16, 3, padding=1),
            nn.BatchNorm3d(16),
            nn.ReLU(),
            nn.MaxPool3d((2, 2, 2)),

            nn.Conv3d(16, 32, 3, padding=1),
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


# ---------------------------------------------------------
# MODEL BUNDLE
# ---------------------------------------------------------

@dataclass
class LoadedModel:
    name: str
    model: nn.Module
    labels: dict
    device: torch.device


# ---------------------------------------------------------
# MODEL LOADER
# ---------------------------------------------------------

class ModelLoader:

    def __init__(self, device=None):
        self.device = torch.device(
            device or ("cuda" if torch.cuda.is_available() else "cpu")
        )
        self.loaded_models = {}

    @staticmethod
    def read_labels(path):
        with open(path, "r", encoding="utf-8") as file:
            raw_labels = json.load(file)

        if isinstance(raw_labels, list):
            return {
                index: label
                for index, label in enumerate(raw_labels)
            }

        if isinstance(raw_labels, dict):
            return {
                int(index): label
                for label, index in raw_labels.items()
            }

        raise ValueError(f"Unsupported label format: {path}")

    def load_model(self, name, architecture):

        model_dir = MODEL_ROOT / name
        checkpoint_path = model_dir / f"{name}_model.pth"
        labels_path = model_dir / "labels.json"

        if not checkpoint_path.is_file():
            raise FileNotFoundError(checkpoint_path)

        if not labels_path.is_file():
            raise FileNotFoundError(labels_path)

        labels = self.read_labels(labels_path)

        model = architecture(
            num_classes=len(labels)
        ).to(self.device)

        state_dict = torch.load(
            checkpoint_path,
            map_location=self.device,
            weights_only=True
        )

        model.load_state_dict(state_dict, strict=True)
        model.eval()

        loaded = LoadedModel(
            name=name,
            model=model,
            labels=labels,
            device=self.device
        )

        self.loaded_models[name] = loaded

        print(
            f"[PASS] {name}: loaded "
            f"({len(labels)} classes) on {self.device}"
        )

        return loaded

    def load_all(self):

        architectures = {
            "video": VideoCNN,
            "audio": AudioCNN,
            "gesture": GestureCNN,
            "suspicious": SuspiciousCNN
        }

        for name, architecture in architectures.items():
            self.load_model(name, architecture)

        return self.loaded_models

    def get(self, name):

        if name not in self.loaded_models:
            raise KeyError(
                f"Model '{name}' is not loaded. Call load_all() first."
            )

        return self.loaded_models[name]


if __name__ == "__main__":

    print("=" * 55)
    print("AEGIS-HER | MODEL LOADER VALIDATION")
    print("=" * 55)

    loader = ModelLoader()
    models = loader.load_all()

    print("\nLoaded model summary:")

    for name, loaded in models.items():
        print(
            f"{name:12} | "
            f"{len(loaded.labels):2} classes | "
            f"{loaded.device}"
        )

    print("\nAll four model checkpoints loaded successfully.")
