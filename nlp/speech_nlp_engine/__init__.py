"""
speech_nlp_engine: Standalone Speech-to-Text and NLP interview evaluation engine.
"""

from speech_nlp_engine.config import EngineConfig
from speech_nlp_engine.engine import SpeechNLPEngine, analyze_interview_answer
from speech_nlp_engine.transcription import (
    TranscriptionService,
    Transcriber,
)
from speech_nlp_engine.text_processing import TextProcessingService
from speech_nlp_engine.speech_metrics import (
    SpeechMetricsService,
    SpeechMetricsCalculator,
)
from speech_nlp_engine.answer_evaluation import (
    AnswerEvaluationService,
    AnswerEvaluator,
)
from speech_nlp_engine.models import (
    WordTimestamp,
    TranscriptionSegment,
    TranscriptionResult,
    SpeechMetrics,
    SemanticEvaluation,
    FeedbackItem,
    AnalysisReport,
)
from speech_nlp_engine.exceptions import (
    SpeechNLPError,
    ConfigurationError,
    AudioProcessingError,
    AudioNotFoundError,
    UnsupportedAudioFormatError,
    FFmpegConversionError,
    ModelLoadError,
    TranscriptionError,
    EvaluationError,
)

__version__ = "0.1.0"

__all__ = [
    "analyze_interview_answer",
    "SpeechNLPEngine",
    "EngineConfig",
    "TranscriptionService",
    "Transcriber",
    "TextProcessingService",
    "SpeechMetricsService",
    "SpeechMetricsCalculator",
    "AnswerEvaluationService",
    "AnswerEvaluator",
    "WordTimestamp",
    "TranscriptionSegment",
    "TranscriptionResult",
    "SpeechMetrics",
    "SemanticEvaluation",
    "FeedbackItem",
    "AnalysisReport",
    "SpeechNLPError",
    "ConfigurationError",
    "AudioProcessingError",
    "AudioNotFoundError",
    "UnsupportedAudioFormatError",
    "FFmpegConversionError",
    "ModelLoadError",
    "TranscriptionError",
    "EvaluationError",
]
