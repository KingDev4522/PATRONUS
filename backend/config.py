from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    # Core API Keys
    GEMINI_API_KEY: str | None = None
    GEMINI_API_KEYS: str | None = None
    VIRUSTOTAL_API_KEY: Optional[str] = ""
    HUGGINGFACE_TOKEN: Optional[str] = ""

    # Feature Flags
    THEATRE_MODE: bool = True
    LOCAL_ONLY: bool = False
    PURGE_AFTER_ANALYSIS: bool = False
    SKIP_CACHE: bool = True  # Always reprocess in demo mode

    # Confidence Thresholds
    THRESHOLD_AUTHENTIC: float = 0.45
    THRESHOLD_SUSPICIOUS: float = 0.55
    # > 0.55 is Synthetic

    # Module 3 specific
    MIN_TEXT_WORDS: int = 20              # Below this, return "Insufficient Data"
    PERPLEXITY_LOW_THRESHOLD: float = 30  # Below this = very likely AI
    PERPLEXITY_HIGH_THRESHOLD: float = 80 # Above this = very likely human

    # Module 4 specific
    MIN_AUDIO_DURATION_MS: int = 1000       # Below this, return "Insufficient Data"
    AUDIO_WINDOW_MS: int = 250              # Non-overlapping sliding window size
    AUDIO_TOP_K_WINDOWS: int = 5            # Top-K anomalous windows for confidence
    AUDIO_ANOMALY_THRESHOLD: float = 0.60   # Per-window threshold to flag as anomalous

    # Module 1 specific
    VIDEO_EXTRACT_FPS: int = 2               # Frames per second to extract
    VIDEO_BATCH_SIZE: int = 16               # ConvNeXt batch size
    VIDEO_GRADCAM_TOP_N: int = 20            # Only compute Grad-CAM on top N frames
    VIDEO_FACE_MARGIN: float = 0.20          # 20% expansion around face bbox
    VIDEO_MAX_DURATION_S: int = 60           # Hard cap at 60 seconds
    VIDEO_FUSION_VISUAL: float = 0.45        # Fusion weight: visual
    VIDEO_FUSION_AUDIO: float = 0.25         # Fusion weight: audio
    VIDEO_FUSION_GEMINI: float = 0.30        # Fusion weight: gemini
    VIDEO_FUSION_VISUAL_NO_AUDIO: float = 0.55  # When audio unavailable
    VIDEO_FUSION_GEMINI_NO_AUDIO: float = 0.45
    VIDEO_GEMINI_TOP_FRAMES: int = 3         # Frames to send to Gemini

    # Module 5 specific
    DOC_MAX_PAGES: int = 20                  # Max pages to process
    DOC_DCT_PASTE_THRESHOLD: float = 0.55    # DCT score above this = digitally pasted
    DOC_FUSION_LOCAL: float = 0.50           # Track A weight
    DOC_FUSION_GEMINI: float = 0.50          # Track B weight
    DOC_MIN_ASSET_SIZE_PX: int = 50          # Skip tiny embedded images

    # Model configuration
    USE_FP16: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
