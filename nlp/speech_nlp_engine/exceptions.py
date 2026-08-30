"""
Custom exceptions for the speech_nlp_engine package.
"""


class SpeechNLPError(Exception):
    """Base exception for all speech_nlp_engine errors."""
    pass


class ConfigurationError(SpeechNLPError):
    """Raised when engine or model configuration parameters are invalid."""
    pass


class AudioProcessingError(SpeechNLPError):
    """Raised when audio loading, conversion, or validation fails."""
    pass


class AudioNotFoundError(AudioProcessingError):
    """Raised when the specified audio file cannot be found on disk."""
    pass


class UnsupportedAudioFormatError(AudioProcessingError):
    """Raised when the audio format is not in supported extensions (wav, mp3, webm, m4a)."""
    pass


class FFmpegConversionError(AudioProcessingError):
    """Raised when ffmpeg conversion is required but fails or ffmpeg is unavailable."""
    pass


class ModelLoadError(SpeechNLPError):
    """Raised when machine learning models (Whisper, SentenceTransformer) fail to load."""
    pass


class TranscriptionError(SpeechNLPError):
    """Raised when speech-to-text transcription fails."""
    pass


class EvaluationError(SpeechNLPError):
    """Raised when answer semantic analysis or metric computation fails."""
    pass
