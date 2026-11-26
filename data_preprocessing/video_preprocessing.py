
import cv2
import json
import hashlib
import random
import numpy as np
import pandas as pd

from pathlib import Path
from tqdm import tqdm
from sklearn.model_selection import train_test_split

# ============================================================
# AEGIS-HER - RLVS VIDEO PREPROCESSING
# Dataset: Real Life Violence Situations
# Classes: Violence / NonViolence
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# RAW_DIR = PROJECT_ROOT / "datasets" / "video" / "raw" / "RLVS"
RAW_DIR = (
    PROJECT_ROOT
    / "datasets"
    / "video"
    / "raw"
    / "archive"
    / "Real Life Violence Dataset"
)
OUTPUT_DIR = PROJECT_ROOT / "datasets" / "video" / "processed"

SEQUENCE_DIR = OUTPUT_DIR / "sequences"

IMAGE_SIZE = 128
FRAMES_PER_VIDEO = 25
RANDOM_STATE = 42

SUPPORTED_EXTENSIONS = {
    ".mp4", ".avi", ".mov", ".mkv", ".mpeg", ".mpg"
}

# Recognized RLVS class names
CLASS_NAMES = {
    "violence": "Violence",
    "nonviolence": "NonViolence",
    "non-violence": "NonViolence",
    "non_violence": "NonViolence"
}


def setup_directories():
    """Create output directories."""

    SEQUENCE_DIR.mkdir(parents=True, exist_ok=True)

    for split in ["train", "val", "test"]:
        (SEQUENCE_DIR / split).mkdir(
            parents=True, exist_ok=True
        )


def identify_label(video_path):
    """Identify class from parent folder names."""

    for parent in video_path.parents:
        folder_name = parent.name.lower().replace(" ", "")

        if folder_name in CLASS_NAMES:
            return CLASS_NAMES[folder_name]

        folder_name = parent.name.lower()

        if folder_name in CLASS_NAMES:
            return CLASS_NAMES[folder_name]

    return None


def discover_videos():
    """Recursively find supported video files."""

    if not RAW_DIR.exists():
        raise FileNotFoundError(
            f"RLVS dataset folder not found: {RAW_DIR}"
        )

    videos = []

    for path in RAW_DIR.rglob("*"):
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
            label = identify_label(path)

            if label is not None:
                videos.append({
                    "path": path,
                    "label": label
                })

    return videos


def extract_frames(video_path):
    """Extract evenly spaced RGB frames from a video."""

    cap = cv2.VideoCapture(str(video_path))

    if not cap.isOpened():
        cap.release()
        return None

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    if total_frames <= 0:
        cap.release()
        return None

    frame_indices = np.linspace(
        0,
        total_frames - 1,
        FRAMES_PER_VIDEO,
        dtype=int
    )

    frames = []

    for frame_index in frame_indices:

        cap.set(cv2.CAP_PROP_POS_FRAMES, int(frame_index))

        success, frame = cap.read()

        if not success or frame is None:
            cap.release()
            return None

        # BGR to RGB
        frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        # Resize
        frame = cv2.resize(
            frame,
            (IMAGE_SIZE, IMAGE_SIZE),
            interpolation=cv2.INTER_AREA
        )

        # Normalize to 0-1
        frame = frame.astype(np.float32) / 255.0

        frames.append(frame)

    cap.release()

    if len(frames) != FRAMES_PER_VIDEO:
        return None

    return np.stack(frames)


def create_splits(videos):
    """
    Split videos into train, validation and test.
    Split is performed at video level, not frame level.
    """

    labels = [item["label"] for item in videos]

    train_val, test = train_test_split(
        videos,
        test_size=0.15,
        random_state=RANDOM_STATE,
        stratify=labels
    )

    train_labels = [item["label"] for item in train_val]

    train, val = train_test_split(
        train_val,
        test_size=0.1765,
        random_state=RANDOM_STATE,
        stratify=train_labels
    )

    return {
        "train": train,
        "val": val,
        "test": test
    }


def make_file_id(video_path):
    """Create a stable ID from the relative video path."""

    relative_path = str(video_path.relative_to(RAW_DIR))

    return hashlib.sha256(
        relative_path.encode("utf-8")
    ).hexdigest()[:16]


def process_dataset():

    setup_directories()

    videos = discover_videos()

    if not videos:
        raise RuntimeError(
            "No RLVS videos found with recognized "
            "Violence / NonViolence parent folders. "
            "Check your extracted folder structure."
        )

    print(f"\nFound {len(videos)} videos.")

    # Show class distribution
    class_counts = pd.Series(
        [item["label"] for item in videos]
    ).value_counts()

    print("\nClass distribution:")
    print(class_counts)

    if len(class_counts) != 2 or class_counts.min() < 2:
        raise RuntimeError(
            "Both classes must contain at least two videos "
            "for stratified splitting."
        )

    splits = create_splits(videos)

    all_records = []
    failed_videos = []

    for split_name, split_videos in splits.items():

        print(
            f"\nProcessing {split_name}: "
            f"{len(split_videos)} videos"
        )

        for item in tqdm(split_videos):

            video_path = item["path"]
            label = item["label"]

            try:
                sequence = extract_frames(video_path)

                if sequence is None:
                    failed_videos.append({
                        "path": str(video_path),
                        "reason": "Could not extract all frames"
                    })
                    continue

                file_id = make_file_id(video_path)

                output_folder = SEQUENCE_DIR / split_name / label
                output_folder.mkdir(
                    parents=True,
                    exist_ok=True
                )

                output_path = output_folder / f"{file_id}.npy"

                np.save(output_path, sequence)

                all_records.append({
                    "file_id": file_id,
                    "source_video": str(
                        video_path.relative_to(RAW_DIR)
                    ),
                    "label": label,
                    "class_id": 1 if label == "Violence" else 0,
                    "split": split_name,
                    "sequence_path": str(
                        output_path.relative_to(PROJECT_ROOT)
                    ),
                    "frames": FRAMES_PER_VIDEO,
                    "height": IMAGE_SIZE,
                    "width": IMAGE_SIZE,
                    "channels": 3,
                    "dtype": "float32",
                    "normalized": True
                })

            except Exception as error:
                failed_videos.append({
                    "path": str(video_path),
                    "reason": str(error)
                })

    # Save metadata
    metadata = pd.DataFrame(all_records)

    metadata.to_csv(
        OUTPUT_DIR / "metadata.csv",
        index=False
    )

    for split_name in ["train", "val", "test"]:

        split_metadata = metadata[
            metadata["split"] == split_name
        ]

        split_metadata.to_csv(
            OUTPUT_DIR / f"{split_name}_metadata.csv",
            index=False
        )

    # Processing report
    report = {
        "dataset": "Real Life Violence Situations (RLVS)",
        "source": "Kaggle",
        "classes": ["NonViolence", "Violence"],
        "total_discovered": len(videos),
        "total_processed": len(all_records),
        "total_failed": len(failed_videos),
        "frames_per_video": FRAMES_PER_VIDEO,
        "image_size": [IMAGE_SIZE, IMAGE_SIZE],
        "color_format": "RGB",
        "normalization": "0-1",
        "data_type": "float32",
        "split_counts": {
            name: len(items)
            for name, items in splits.items()
        },
        "processed_class_counts": (
            metadata["label"].value_counts().to_dict()
            if not metadata.empty else {}
        ),
        "failed_videos": failed_videos
    }

    with open(
        OUTPUT_DIR / "processing_report.json",
        "w"
    ) as file:
        json.dump(report, file, indent=4)

    print("\n===================================")
    print("VIDEO PREPROCESSING COMPLETED")
    print("===================================")
    print(f"Discovered videos : {len(videos)}")
    print(f"Processed videos  : {len(all_records)}")
    print(f"Failed videos     : {len(failed_videos)}")
    print(f"Output directory  : {OUTPUT_DIR}")

    print("\nSplit distribution:")
    print(metadata["split"].value_counts())

    print("\nClass distribution:")
    print(metadata["label"].value_counts())

    print("\nSaved:")
    print("- metadata.csv")
    print("- train_metadata.csv")
    print("- val_metadata.csv")
    print("- test_metadata.csv")
    print("- processing_report.json")


if __name__ == "__main__":
    random.seed(RANDOM_STATE)
    np.random.seed(RANDOM_STATE)

    process_dataset()
