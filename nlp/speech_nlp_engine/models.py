"""
Data models and type definitions for speech_nlp_engine.
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional


@dataclass
class WordTimestamp:
    """Represents a single transcribed word with time boundaries."""
    word: str
    start: float
    end: float
    confidence: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TranscriptionSegment:
    """A segment of transcribed speech containing one or more words."""
    id: int
    start: float
    end: float
    text: str
    words: List[WordTimestamp] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class TranscriptionResult:
    """Output from the speech-to-text transcriber."""
    transcript: str
    language: str = "en"
    duration_seconds: float = 0.0
    segments: List[TranscriptionSegment] = field(default_factory=list)
    confidence: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SpeechMetrics:
    """Quantitative speech delivery metrics computed from transcription and timing."""
    words_per_minute: float
    total_words: int
    duration_seconds: float
    pause_count: int
    total_pause_duration: float
    filler_word_count: int
    filler_words_breakdown: Dict[str, int] = field(default_factory=dict)
    articulation_rate: float = 0.0  # words per minute excluding pauses

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SemanticEvaluation:
    """Semantic alignment and keyword coverage scores."""
    similarity_score: float  # 0.0 to 1.0 (cosine similarity against reference answer)
    keyword_coverage_score: float  # 0.0 to 1.0
    matched_keywords: List[str] = field(default_factory=list)
    missing_keywords: List[str] = field(default_factory=list)
    relevancy_score: float = 0.0  # 0.0 to 1.0 (similarity against question)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class FeedbackItem:
    """A single feedback tip or critique."""
    category: str  # e.g., 'pacing', 'fillers', 'content', 'keywords'
    severity: str  # 'info', 'warning', 'positive'
    message: str
    suggestion: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AnalysisReport:
    """Comprehensive analysis report aggregating speech and NLP evaluation."""
    audio_path: str
    question: str
    question_type: str
    transcription: TranscriptionResult
    speech_metrics: SpeechMetrics
    semantic_evaluation: SemanticEvaluation
    feedback: List[FeedbackItem] = field(default_factory=list)
    overall_score: float = 0.0  # 0 to 100

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
