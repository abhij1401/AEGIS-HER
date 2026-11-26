
from pathlib import Path
import hashlib
import logging

import cv2
import numpy as np
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

RAW_DIR = PROJECT_ROOT / "datasets" / "gesture" / "raw"
OUTPUT_DIR = PROJECT_ROOT / "datasets" / "gesture" / "processed"

IMAGE_SIZE = 128

SUPPORTED_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"
}

# Split by participant, not by individual image.
# Every participant has all 10 gesture classes.
TRAIN_PARTICIPANTS = {"00", "01", "02", "03", "04", "05"}
VAL_PARTICIPANTS = {"06", "07"}
TEST_PARTICIPANTS = {"08", "09"}


# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s"
)

logger = logging.getLogger(__name__)


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def calculate_file_hash(file_path):
    """Return SHA-256 hash to identify duplicate image files."""

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def get_gesture_information(image_path):
    """
    Expected structure:
        participant_folder/
            gesture_folder/
                image.jpg

    Example:
        00/01_palm/frame_001.jpg

    Returns:
        participant_id, gesture_label
    """

    gesture_folder = image_path.parent
    participant_folder = gesture_folder.parent

    gesture_folder_name = gesture_folder.name

    if "_" not in gesture_folder_name:
        return None, None

    gesture_label = gesture_folder_name.split("_", 1)[1].strip().lower()
    participant_id = participant_folder.name

    if not participant_id.isdigit():
        return None, None

    if not gesture_label:
        return None, None

    return participant_id, gesture_label


def assign_split(participant_id):
    """Assign a complete participant to one dataset split."""

    if participant_id in TRAIN_PARTICIPANTS:
        return "train"

    if participant_id in VAL_PARTICIPANTS:
        return "val"

    if participant_id in TEST_PARTICIPANTS:
        return "test"

    return None


def preprocess_image(image_path):
    """
    Load a LeapGestRecog infrared image,
    resize it to 128x128 and normalize pixels to [0, 1].

    Returns grayscale image with shape (128, 128, 1).
    """

    image = cv2.imread(str(image_path), cv2.IMREAD_GRAYSCALE)

    if image is None:
        raise ValueError("Unable to read image")

    image = cv2.resize(
        image,
        (IMAGE_SIZE, IMAGE_SIZE),
        interpolation=cv2.INTER_AREA
    )

    image = image.astype(np.float32) / 255.0

    # Add channel dimension.
    image = np.expand_dims(image, axis=-1)

    return image


# ============================================================
# MAIN PREPROCESSING FUNCTION
# ============================================================

def preprocess_gesture_dataset():

    logger.info("Starting gesture dataset preprocessing...")

    if not RAW_DIR.exists():
        raise FileNotFoundError(
            f"Raw dataset folder not found: {RAW_DIR}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Output folders.
    for split in ("train", "val", "test"):
        (OUTPUT_DIR / "images" / split).mkdir(
            parents=True,
            exist_ok=True
        )

    # Find images recursively from BOTH dataset copies.
    image_files = sorted(
        path
        for path in RAW_DIR.rglob("*")
        if path.is_file()
        and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    logger.info("Image files discovered: %d", len(image_files))

    if not image_files:
        raise RuntimeError(
            "No images found. Check datasets/gesture/raw."
        )

    records = []
    seen_hashes = set()

    successful = 0
    skipped = 0
    failed = 0

    for index, image_path in enumerate(image_files, start=1):

        try:
            participant_id, gesture_label = get_gesture_information(
                image_path
            )

            if participant_id is None:
                skipped += 1
                continue

            split = assign_split(participant_id)

            if split is None:
                logger.warning(
                    "Unknown participant folder: %s",
                    participant_id
                )
                skipped += 1
                continue

            # Detect duplicate files across the two dataset copies.
            file_hash = calculate_file_hash(image_path)

            if file_hash in seen_hashes:
                skipped += 1
                continue

            seen_hashes.add(file_hash)

            # Preprocess image.
            processed_image = preprocess_image(image_path)

            # Save each image using its hash as a unique filename.
            output_folder = (
                OUTPUT_DIR
                / "images"
                / split
                / gesture_label
            )

            output_folder.mkdir(
                parents=True,
                exist_ok=True
            )

            output_path = output_folder / f"{file_hash}.npy"

            np.save(output_path, processed_image)

            records.append({
                "image_id": file_hash,
                "participant_id": participant_id,
                "gesture_label": gesture_label,
                "split": split,
                "source_path": str(image_path.relative_to(PROJECT_ROOT)),
                "processed_path": str(output_path.relative_to(PROJECT_ROOT)),
                "image_height": IMAGE_SIZE,
                "image_width": IMAGE_SIZE,
                "channels": 1,
                "file_hash": file_hash
            })

            successful += 1

        except Exception as error:
            failed += 1

            logger.warning(
                "Failed to process %s: %s",
                image_path,
                error
            )

        if index % 500 == 0:
            logger.info(
                "Progress: %d/%d | Successful: %d | Skipped: %d | Failed: %d",
                index,
                len(image_files),
                successful,
                skipped,
                failed
            )

    # ========================================================
    # SAVE METADATA
    # ========================================================

    if not records:
        raise RuntimeError(
            "No images were processed successfully. "
            "Check the dataset structure and image files."
        )

    metadata = pd.DataFrame(records)

    metadata_path = OUTPUT_DIR / "metadata.csv"
    metadata.to_csv(metadata_path, index=False)

    # Save separate metadata files for each split.
    for split in ("train", "val", "test"):

        split_metadata = metadata[
            metadata["split"] == split
        ]

        split_metadata.to_csv(
            OUTPUT_DIR / f"{split}_metadata.csv",
            index=False
        )

    # ========================================================
    # DATASET SUMMARY
    # ========================================================

    print("\n" + "=" * 55)
    print("GESTURE PREPROCESSING COMPLETED")
    print("=" * 55)

    print(f"Discovered images : {len(image_files)}")
    print(f"Processed images  : {successful}")
    print(f"Skipped images    : {skipped}")
    print(f"Failed images     : {failed}")

    print("\nImages per split:")
    print(metadata["split"].value_counts().to_string())

    print("\nGesture class distribution:")
    print(
        metadata.groupby(["split", "gesture_label"])
        .size()
        .unstack(fill_value=0)
        .to_string()
    )

    print("\nOutput directory:")
    print(OUTPUT_DIR)

    print("\nMetadata saved:")
    print(metadata_path)

    print("=" * 55)


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    preprocess_gesture_dataset()
