
from pathlib import Path
import subprocess
import shutil
import hashlib
import json
import random

import cv2
import numpy as np
import pandas as pd
from tqdm import tqdm


# ==========================================================
# 1. CONFIGURATION
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = (
    PROJECT_ROOT
    / "datasets"
    / "main_dataset"
    / "raw"
    / "Dataset for Human Activity Recognition"
)

EXTRACTED_DIR = RAW_DIR / "extracted"

PROCESSED_DIR = (
    PROJECT_ROOT / "datasets" / "main_dataset" / "processed"
)

IMAGE_SIZE = 128

VIDEO_WIDTH = 128
VIDEO_HEIGHT = 128
VIDEO_FRAMES = 25

VALIDATION_RATIO = 0.15
RANDOM_SEED = 42

IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"
}

VIDEO_EXTENSIONS = {
    ".mp4", ".avi", ".mov", ".mkv", ".webm"
}

GENERIC_DIRS = {
    "images", "image", "videos", "video",
    "frames", "data", "dataset", "train",
    "test", "val", "validation"
}

random.seed(RANDOM_SEED)


# ==========================================================
# 2. EXTRACT RAR FILES
# ==========================================================

def find_extractor():

    for program in ["unrar", "7z", "7zz"]:
        executable = shutil.which(program)

        if executable:
            return program, executable

    raise RuntimeError(
        "RAR extraction tool missing.\n"
        "Install it using: sudo apt install unrar -y"
    )


def extract_archives():

    EXTRACTED_DIR.mkdir(parents=True, exist_ok=True)

    program, executable = find_extractor()

    for split in ["train", "test"]:

        archive = RAW_DIR / f"{split}.rar"
        destination = EXTRACTED_DIR / split

        if not archive.exists():
            raise FileNotFoundError(
                f"Archive not found: {archive}"
            )

        if destination.exists() and any(destination.iterdir()):
            print(f"[SKIP] {split} already extracted")
            continue

        destination.mkdir(parents=True, exist_ok=True)

        print(f"\nExtracting {archive.name}...")

        if program == "unrar":
            command = [
                executable, "x", "-o+",
                str(archive), str(destination) + "/"
            ]
        else:
            command = [
                executable, "x", "-y",
                f"-o{destination}", str(archive)
            ]

        subprocess.run(command, check=True)

        print(f"[DONE] {destination}")


# ==========================================================
# 3. DISCOVER DATASET FILES
# ==========================================================

def discover_files():

    records = []

    for split in ["train", "test"]:

        split_root = EXTRACTED_DIR / split

        if not split_root.exists():
            continue

        for file_path in split_root.rglob("*"):

            if not file_path.is_file():
                continue

            extension = file_path.suffix.lower()

            if extension not in (
                IMAGE_EXTENSIONS | VIDEO_EXTENSIONS
            ):
                continue

            relative_parts = file_path.relative_to(
                split_root
            ).parts

            # Find the first non-generic directory.
            label = next(
                (
                    part for part in relative_parts[:-1]
                    if part.lower() not in GENERIC_DIRS
                ),
                "unknown"
            )

            modality = (
                "image"
                if extension in IMAGE_EXTENSIONS
                else "video"
            )

            relative_path = str(
                file_path.relative_to(PROJECT_ROOT)
            )

            file_id = hashlib.sha256(
                relative_path.encode()
            ).hexdigest()[:20]

            records.append({
                "record_id": file_id,
                "source_path": file_path,
                "relative_path": relative_path,
                "original_split": split,
                "label": label,
                "modality": modality,
                "extension": extension
            })

    return records


# ==========================================================
# 4. CREATE TRAIN / VALIDATION / TEST SPLITS
# ==========================================================

def assign_splits(records):

    train_records = [
        r for r in records
        if r["original_split"] == "train"
    ]

    test_records = [
        r for r in records
        if r["original_split"] == "test"
    ]

    # Split training files by class and modality.
    groups = {}

    for record in train_records:

        key = (record["label"], record["modality"])

        groups.setdefault(key, []).append(record)

    for key, items in groups.items():

        random.shuffle(items)

        if len(items) >= 3:
            val_count = max(
                1, int(round(len(items) * VALIDATION_RATIO))
            )
        else:
            val_count = 0

        for index, record in enumerate(items):

            record["split"] = (
                "val" if index < val_count else "train"
            )

    for record in test_records:
        record["split"] = "test"

    return train_records + test_records


# ==========================================================
# 5. IMAGE PREPROCESSING
# ==========================================================

def preprocess_image(source, destination):

    image = cv2.imread(str(source))

    if image is None:
        return None

    image = cv2.cvtColor(
        image, cv2.COLOR_BGR2RGB
    )

    image = cv2.resize(
        image,
        (IMAGE_SIZE, IMAGE_SIZE),
        interpolation=cv2.INTER_AREA
    )

    image = image.astype(np.float32) / 255.0

    np.save(destination, image)

    return image.shape


# ==========================================================
# 6. VIDEO PREPROCESSING
# ==========================================================

def preprocess_video(source, destination):

    cap = cv2.VideoCapture(str(source))

    if not cap.isOpened():
        cap.release()
        return None

    total_frames = int(
        cap.get(cv2.CAP_PROP_FRAME_COUNT)
    )

    if total_frames <= 0:
        cap.release()
        return None

    indices = np.linspace(
        0,
        total_frames - 1,
        VIDEO_FRAMES
    ).astype(int)

    frames = []

    for frame_index in indices:

        cap.set(
            cv2.CAP_PROP_POS_FRAMES,
            int(frame_index)
        )

        success, frame = cap.read()

        if not success:
            cap.release()
            return None

        frame = cv2.cvtColor(
            frame, cv2.COLOR_BGR2RGB
        )

        frame = cv2.resize(
            frame,
            (VIDEO_WIDTH, VIDEO_HEIGHT),
            interpolation=cv2.INTER_AREA
        )

        frame = frame.astype(np.float32) / 255.0

        frames.append(frame)

    cap.release()

    sequence = np.stack(frames, axis=0)

    np.save(destination, sequence)

    return sequence.shape


# ==========================================================
# 7. PROCESS DATASET
# ==========================================================

def process_dataset(records):

    metadata = []

    failed = 0

    for record in tqdm(records, desc="Preprocessing"):

        split = record["split"]
        label = record["label"]
        modality = record["modality"]

        if modality == "image":

            output_dir = (
                PROCESSED_DIR
                / "images"
                / split
                / label
            )

        else:

            output_dir = (
                PROCESSED_DIR
                / "videos"
                / split
                / label
            )

        output_dir.mkdir(
            parents=True, exist_ok=True
        )

        output_path = (
            output_dir
            / f"{record['record_id']}.npy"
        )

        if modality == "image":
            shape = preprocess_image(
                record["source_path"], output_path
            )
        else:
            shape = preprocess_video(
                record["source_path"], output_path
            )

        if shape is None:
            failed += 1
            continue

        metadata.append({
            "record_id": record["record_id"],
            "modality": modality,
            "label": label,
            "split": split,
            "source_path": record["relative_path"],
            "processed_path": str(
                output_path.relative_to(PROJECT_ROOT)
            ),
            "shape": str(shape),
            "extension": record["extension"]
        })

    return pd.DataFrame(metadata), failed


# ==========================================================
# 8. SAVE METADATA AND REPORT
# ==========================================================

def save_results(metadata, failed, discovered_count):

    PROCESSED_DIR.mkdir(
        parents=True, exist_ok=True
    )

    metadata.to_csv(
        PROCESSED_DIR / "metadata.csv",
        index=False
    )

    for split in ["train", "val", "test"]:

        subset = metadata[
            metadata["split"] == split
        ]

        subset.to_csv(
            PROCESSED_DIR / f"{split}_metadata.csv",
            index=False
        )

    report = {
        "dataset": "Human Activity Recognition",
        "discovered_files": discovered_count,
        "successfully_processed": len(metadata),
        "failed_files": failed,
        "image_count": int(
            (metadata["modality"] == "image").sum()
        ) if not metadata.empty else 0,
        "video_count": int(
            (metadata["modality"] == "video").sum()
        ) if not metadata.empty else 0,
        "split_counts": (
            metadata["split"].value_counts().to_dict()
            if not metadata.empty else {}
        ),
        "activity_classes": (
            sorted(metadata["label"].unique().tolist())
            if not metadata.empty else []
        )
    }

    with open(
        PROCESSED_DIR / "processing_report.json",
        "w"
    ) as file:

        json.dump(report, file, indent=4)

    print("\n========== PROCESSING REPORT ==========")

    print(f"Discovered files: {discovered_count}")
    print(f"Processed files: {len(metadata)}")
    print(f"Failed files: {failed}")

    if not metadata.empty:

        print("\nModality counts:")
        print(metadata["modality"].value_counts())

        print("\nActivity labels:")
        print(metadata["label"].value_counts())

        print("\nSplit counts:")
        print(
            metadata.groupby(
                ["split", "label", "modality"]
            ).size()
        )

    print("\nSaved to:", PROCESSED_DIR)


# ==========================================================
# 9. MAIN
# ==========================================================

def main():

    print("\nAEGIS-HER MAIN DATASET PIPELINE")
    print("================================")

    # Step 1: Extract archives
    extract_archives()

    # Step 2: Discover image/video files
    records = discover_files()

    print(f"\nDiscovered supported files: {len(records)}")

    if not records:
        raise RuntimeError(
            "No supported image/video files found. "
            "Inspect the extracted dataset structure."
        )

    # Step 3: Assign train/val/test
    records = assign_splits(records)

    # Step 4: Preprocess files
    metadata, failed = process_dataset(records)

    # Step 5: Save metadata/report
    save_results(
        metadata,
        failed,
        len(records)
    )

    print("\nPipeline completed.")


if __name__ == "__main__":
    main()
