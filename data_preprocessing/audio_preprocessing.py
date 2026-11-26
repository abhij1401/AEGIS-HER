
"""
AEGIS-HER - Audio Dataset Preprocessing
=======================================

Dataset: ESC-50
Raw directory:
    datasets/audio/raw/
        audio/
            *.wav
        meta/
            esc50.csv

Processing:
    1. Recursive audio discovery
    2. ESC-50 metadata and label extraction
    3. Mono conversion
    4. Resampling to 16 kHz
    5. Silence trimming
    6. Fixed-duration audio generation
    7. Log-Mel spectrogram extraction
    8. Metadata generation

Output:
    datasets/audio/processed/
        audio/
        features/
        metadata.csv
"""

import argparse
import logging
from pathlib import Path

import librosa
import numpy as np
import pandas as pd
import soundfile as sf


# ==========================================================
# CONFIGURATION
# ==========================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_INPUT = PROJECT_ROOT / "datasets" / "audio" / "raw"
DEFAULT_OUTPUT = PROJECT_ROOT / "datasets" / "audio" / "processed"

SAMPLE_RATE = 16000
DURATION = 5.0
SAMPLES_PER_AUDIO = int(SAMPLE_RATE * DURATION)

N_MELS = 64
N_FFT = 1024
HOP_LENGTH = 256

SILENCE_TOP_DB = 30

SUPPORTED_FORMATS = {
    ".wav",
    ".mp3",
    ".flac",
    ".ogg",
    ".m4a"
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S"
)

logger = logging.getLogger("AEGIS-HER-AUDIO")


# ==========================================================
# DIRECTORY SETUP
# ==========================================================

def create_output_directories(output_dir):

    audio_dir = output_dir / "audio"
    feature_dir = output_dir / "features"

    audio_dir.mkdir(parents=True, exist_ok=True)
    feature_dir.mkdir(parents=True, exist_ok=True)

    return audio_dir, feature_dir


# ==========================================================
# LOAD ESC-50 METADATA
# ==========================================================

def load_esc50_metadata(input_dir):

    metadata_path = input_dir / "meta" / "esc50.csv"

    if not metadata_path.exists():

        logger.warning(
            "ESC-50 metadata not found: %s",
            metadata_path
        )

        return {}

    try:

        metadata = pd.read_csv(metadata_path)

        required_columns = {
            "filename",
            "category"
        }

        if not required_columns.issubset(metadata.columns):

            raise ValueError(
                "ESC-50 CSV must contain filename and category columns."
            )

        label_map = {}

        for _, row in metadata.iterrows():

            label_map[row["filename"]] = {
                "label": str(row["category"]).strip(),
                "target": row.get("target", -1),
                "fold": row.get("fold", -1),
                "esc10": row.get("esc10", False),
                "src_file": row.get("src_file", ""),
                "take": row.get("take", "")
            }

        logger.info(
            "Loaded %d records from ESC-50 metadata.",
            len(label_map)
        )

        return label_map

    except Exception as exc:

        logger.error(
            "Could not load ESC-50 metadata: %s",
            exc
        )

        return {}


# ==========================================================
# DISCOVER AUDIO FILES
# ==========================================================

def discover_audio_files(input_dir):

    if not input_dir.exists():

        raise FileNotFoundError(
            f"Audio input directory does not exist: {input_dir}"
        )

    audio_files = [

        file_path

        for file_path in input_dir.rglob("*")

        if file_path.is_file()
        and file_path.suffix.lower() in SUPPORTED_FORMATS

    ]

    audio_files.sort()

    logger.info(
        "Found %d supported audio files.",
        len(audio_files)
    )

    return audio_files


# ==========================================================
# AUDIO LOADING
# ==========================================================

def load_audio(audio_path):

    audio, sample_rate = librosa.load(
        str(audio_path),
        sr=SAMPLE_RATE,
        mono=True
    )

    if audio.size == 0:

        raise ValueError("Audio file is empty.")

    if not np.all(np.isfinite(audio)):

        raise ValueError("Audio contains invalid numerical values.")

    return audio.astype(np.float32)


# ==========================================================
# SILENCE REMOVAL
# ==========================================================

def remove_silence(audio):

    if audio.size == 0:
        return audio

    trimmed_audio, _ = librosa.effects.trim(
        audio,
        top_db=SILENCE_TOP_DB
    )

    # Keep the original audio if trimming removes everything.
    if trimmed_audio.size == 0:
        return audio

    return trimmed_audio.astype(np.float32)


# ==========================================================
# FIXED AUDIO DURATION
# ==========================================================

def standardize_duration(audio):

    if len(audio) > SAMPLES_PER_AUDIO:

        audio = audio[:SAMPLES_PER_AUDIO]

    elif len(audio) < SAMPLES_PER_AUDIO:

        padding = SAMPLES_PER_AUDIO - len(audio)

        audio = np.pad(
            audio,
            (0, padding),
            mode="constant"
        )

    return audio.astype(np.float32)


# ==========================================================
# LOG-MEL SPECTROGRAM EXTRACTION
# ==========================================================

def extract_log_mel(audio):

    mel_spectrogram = librosa.feature.melspectrogram(
        y=audio,
        sr=SAMPLE_RATE,
        n_fft=N_FFT,
        hop_length=HOP_LENGTH,
        n_mels=N_MELS,
        power=2.0
    )

    log_mel = librosa.power_to_db(
        mel_spectrogram,
        ref=np.max
    )

    return log_mel.astype(np.float32)


# ==========================================================
# PROCESS ONE AUDIO FILE
# ==========================================================

def process_audio_file(
    audio_file,
    label_map,
    audio_output_dir,
    feature_output_dir,
    index
):

    audio = load_audio(audio_file)

    audio = remove_silence(audio)

    audio = standardize_duration(audio)

    log_mel = extract_log_mel(audio)

    # ESC-50 uses the original filename for label lookup.
    esc_metadata = label_map.get(audio_file.name, {})

    label = esc_metadata.get("label", "unknown")

    if label == "unknown":

        logger.warning(
            "No ESC-50 label found for %s",
            audio_file.name
        )

    # Keep the original file stem for traceability.
    output_name = audio_file.stem

    processed_audio_path = (
        audio_output_dir / f"{output_name}.wav"
    )

    feature_path = (
        feature_output_dir / f"{output_name}.npy"
    )

    # Save processed waveform.
    sf.write(
        str(processed_audio_path),
        audio,
        SAMPLE_RATE,
        subtype="PCM_16"
    )

    # Save Log-Mel feature matrix.
    np.save(
        str(feature_path),
        log_mel
    )

    metadata_record = {

        "record_id": f"audio_{index:05d}",

        "source_filename": audio_file.name,

        "label": label,

        "target": esc_metadata.get("target", -1),

        "fold": esc_metadata.get("fold", -1),

        "esc10": esc_metadata.get("esc10", False),

        "src_file": esc_metadata.get("src_file", ""),

        "take": esc_metadata.get("take", ""),

        "audio_path": str(processed_audio_path),

        "feature_path": str(feature_path),

        "sample_rate": SAMPLE_RATE,

        "duration": DURATION,

        "audio_samples": len(audio),

        "feature_shape": str(log_mel.shape)

    }

    return metadata_record


# ==========================================================
# MAIN PREPROCESSING PIPELINE
# ==========================================================

def preprocess_dataset(input_dir, output_dir):

    logger.info("=" * 55)
    logger.info("AEGIS-HER AUDIO PREPROCESSING STARTED")
    logger.info("=" * 55)

    input_dir = input_dir.resolve()
    output_dir = output_dir.resolve()

    audio_output_dir, feature_output_dir = (
        create_output_directories(output_dir)
    )

    label_map = load_esc50_metadata(input_dir)

    audio_files = discover_audio_files(input_dir)

    if not audio_files:

        raise RuntimeError(
            f"No supported audio files found inside {input_dir}"
        )

    metadata_records = []

    successful = 0
    failed = 0

    for index, audio_file in enumerate(audio_files, start=1):

        try:

            record = process_audio_file(
                audio_file=audio_file,
                label_map=label_map,
                audio_output_dir=audio_output_dir,
                feature_output_dir=feature_output_dir,
                index=index
            )

            metadata_records.append(record)

            successful += 1

            if successful % 100 == 0:

                logger.info(
                    "Processed %d / %d audio files.",
                    successful + failed,
                    len(audio_files)
                )

        except Exception as exc:

            failed += 1

            logger.error(
                "Failed: %s | %s",
                audio_file.name,
                exc
            )

    # Save metadata.
    if metadata_records:

        metadata_df = pd.DataFrame(metadata_records)

        metadata_path = output_dir / "metadata.csv"

        metadata_df.to_csv(
            metadata_path,
            index=False
        )

    # Final report.
    logger.info("=" * 55)
    logger.info("AUDIO PREPROCESSING COMPLETED")
    logger.info("Total files: %d", len(audio_files))
    logger.info("Successful: %d", successful)
    logger.info("Failed: %d", failed)
    logger.info("Output directory: %s", output_dir)
    logger.info("=" * 55)

    if metadata_records:

        logger.info("\nLabel distribution:")

        print(
            metadata_df["label"]
            .value_counts()
            .to_string()
        )

    return successful, failed


# ==========================================================
# COMMAND LINE INTERFACE
# ==========================================================

def main():

    parser = argparse.ArgumentParser(
        description="AEGIS-HER Audio Preprocessing Pipeline"
    )

    parser.add_argument(
        "--input",
        type=Path,
        default=DEFAULT_INPUT,
        help="Raw audio dataset directory"
    )

    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Processed audio output directory"
    )

    args = parser.parse_args()

    preprocess_dataset(
        input_dir=args.input,
        output_dir=args.output
    )


if __name__ == "__main__":

    main()
