"""
Configuration settings for speech_nlp_engine.
"""

import os
from dataclasses import dataclass, field
from typing import List, Dict
from speech_nlp_engine.exceptions import ConfigurationError


DEFAULT_FILLER_WORDS = [
    "um", "uh", "er", "ah", "like", "you know", "i mean", "actually",
    "basically", "sort of", "kind of", "so", "right"
]


@dataclass
class EngineConfig:
    """Configuration options for the Speech NLP Engine."""

    # Speech to Text (Whisper / faster-whisper)
    whisper_model: str = field(
        default_factory=lambda: os.getenv("WHISPER_MODEL", os.getenv("WHISPER_MODEL_SIZE", "base"))
    )
    whisper_model_size: str = field(
        default_factory=lambda: os.getenv("WHISPER_MODEL", os.getenv("WHISPER_MODEL_SIZE", "base"))
    )
    whisper_device: str = field(
        default_factory=lambda: os.getenv("WHISPER_DEVICE", "cpu")
    )
    whisper_compute_type: str = field(
        default_factory=lambda: os.getenv("WHISPER_COMPUTE_TYPE", "int8" if os.getenv("WHISPER_DEVICE", "cpu").lower() == "cpu" else "float16")
    )
    whisper_language: str = field(
        default_factory=lambda: os.getenv("WHISPER_LANGUAGE", "en")
    )

    # Sentence Transformers / Embeddings
    embedding_model_name: str = field(
        default_factory=lambda: os.getenv(
            "EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"
        )
    )
    embedding_device: str = field(
        default_factory=lambda: os.getenv("EMBEDDING_DEVICE", "cpu")
    )

    # Pacing Thresholds (Words Per Minute)
    min_wpm: float = field(
        default_factory=lambda: float(os.getenv("MIN_WPM", "110.0"))
    )
    max_wpm: float = field(
        default_factory=lambda: float(os.getenv("MAX_WPM", "170.0"))
    )
    optimal_wpm: float = field(
        default_factory=lambda: float(os.getenv("OPTIMAL_WPM", "140.0"))
    )

    # Pauses & Disfluencies
    pause_threshold_seconds: float = field(
        default_factory=lambda: float(os.getenv("PAUSE_THRESHOLD_SECONDS", "1.2"))
    )
    filler_words: List[str] = field(
        default_factory=lambda: list(DEFAULT_FILLER_WORDS)
    )

    # Evaluation Weights (must sum to 1.0)
    semantic_weight: float = field(
        default_factory=lambda: float(os.getenv("SEMANTIC_WEIGHT", "0.45"))
    )
    keyword_weight: float = field(
        default_factory=lambda: float(os.getenv("KEYWORD_WEIGHT", "0.35"))
    )
    delivery_weight: float = field(
        default_factory=lambda: float(os.getenv("DELIVERY_WEIGHT", "0.20"))
    )

    def validate(self) -> None:
        """Validate configuration settings and throw ConfigurationError on invalid parameters."""
        if self.min_wpm <= 0 or self.max_wpm <= 0 or self.optimal_wpm <= 0:
            raise ConfigurationError("WPM values must be strictly positive.")
        if self.min_wpm >= self.max_wpm:
            raise ConfigurationError(
                f"min_wpm ({self.min_wpm}) must be less than max_wpm ({self.max_wpm})."
            )
        if not (self.min_wpm <= self.optimal_wpm <= self.max_wpm):
            raise ConfigurationError(
                f"optimal_wpm ({self.optimal_wpm}) must be between min_wpm and max_wpm."
            )
        total_weight = round(self.semantic_weight + self.keyword_weight + self.delivery_weight, 4)
        if total_weight != 1.0:
            raise ConfigurationError(
                f"Weights (semantic, keyword, delivery) must sum to 1.0, got {total_weight}"
            )
