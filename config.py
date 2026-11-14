"""
AEGIS TACTICAL DEFENSE MATRIX
Autonomous Multimodal Threat Interception & Cryptographic Evidence Vault
Tactical Edge Configuration
"""

from dataclasses import dataclass
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
VAULT_DIR = DATA_DIR / "vault_storage"
RECORDINGS_DIR = DATA_DIR / "recordings"
DB_PATH = DATA_DIR / "aegis_records.db"

# Ensure directories exist
VAULT_DIR.mkdir(parents=True, exist_ok=True)
RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)


@dataclass(frozen=True)
class SensorConfig:
    VIDEO_FPS: int = 30
    AUDIO_SAMPLE_RATE: int = 16000  # 16 kHz
    WINDOW_SECONDS: float = 1.5     # 1.5s sliding window
    WINDOW_FRAMES: int = int(VIDEO_FPS * WINDOW_SECONDS)

    # Thresholds
    VIDEO_VIOLENCE_THRESHOLD: float = 0.65
    AUDIO_DISTRESS_THRESHOLD: float = 0.60
    GESTURE_MIN_DURATION: float = 0.8  # Seconds
    GESTURE_MAX_DURATION: float = 2.5  # Seconds

    # Fusion
    ALPHA_BASE_VIDEO_WEIGHT: float = 0.50  # w_vid = alpha + (1 - alpha) * noise


@dataclass(frozen=True)
class StalkerConfig:
    SIMILARITY_THRESHOLD: float = 0.78
    SALT_ROTATION_SECONDS: int = 600   # 10 minutes TTL
    MIN_CONSECUTIVE_SIGHTINGS: int = 3  # Flag after 3 temporal sightings
    EMBEDDING_DIM: int = 512           # OSNet embedding dimension


@dataclass(frozen=True)
class VaultConfig:
    AES_KEY_SIZE: int = 32      # 256-bit AES
    GCM_IV_SIZE: int = 12       # 96-bit IV
    GCM_TAG_SIZE: int = 16      # 128-bit authentication tag
    SHAMIR_K_THRESHOLD: int = 2 # 2-of-3 quorum required to decrypt
    SHAMIR_N_SHARES: int = 3    # Police, Community Responder, Guardian
    ROLES: tuple = ("Tactical Enforcement", "Field Rapid Response", "Secure Kin Dispatch")


@dataclass(frozen=True)
class AlertConfig:
    NTFY_TOPIC: str = "aegis-tactical-alerts"
    NTFY_SERVER: str = "https://ntfy.sh"
    TELEGRAM_BOT_TOKEN: str = "SIMULATED_BOT_TOKEN"
    TELEGRAM_CHAT_ID: str = "SIMULATED_CHAT_ID"
    DASHBOARD_HOST: str = "0.0.0.0"
    DASHBOARD_PORT: int = 8080


@dataclass(frozen=True)
class EdgeNodeConfig:
    NODE_ID: str = "AEGIS-TACTICAL-CORE-01"
    CAMERA_ID: str = "OPTIC-ARRAY-04"
    LATITUDE: float = 18.5204
    LONGITUDE: float = 73.8567
    LOCATION_NAME: str = "Metropolitan Sector 04 // Perimeter North"
