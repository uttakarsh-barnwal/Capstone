"""
Main engine coordinator and public entry point for speech_nlp_engine.
"""

from typing import List, Dict, Any, Optional
from speech_nlp_engine.config import EngineConfig
from speech_nlp_engine.transcription import TranscriptionService, Transcriber
from speech_nlp_engine.text_processing import TextProcessingService
from speech_nlp_engine.speech_metrics import SpeechMetricsService, SpeechMetricsCalculator
from speech_nlp_engine.answer_evaluation import AnswerEvaluationService, AnswerEvaluator
from speech_nlp_engine.feedback import FeedbackGenerator
from speech_nlp_engine.models import (
    AnalysisReport,
    TranscriptionResult,
    SpeechMetrics,
    SemanticEvaluation,
    FeedbackItem,
)
from speech_nlp_engine.exceptions import SpeechNLPError


class SpeechNLPEngine:
    """
    Unified coordinator orchestrating:
    1. TranscriptionService (speech-to-text with faster-whisper)
    2. TextProcessingService (cleaning, word counting, filler/repetition tracking)
    3. SpeechMetricsService (WPM, pace label, pauses, delivery score)
    4. AnswerEvaluationService (relevance, keyword coverage, clarity)
    5. FeedbackGenerator (strengths and improvements synthesis)
    """

    def __init__(self, config: Optional[EngineConfig] = None):
        self.config = config or EngineConfig()
        self.config.validate()

        self.transcription_service = TranscriptionService(self.config)
        self.text_service = TextProcessingService()
        self.metrics_service = SpeechMetricsService(
            long_pause_threshold=self.config.pause_threshold_seconds
        )
        self.evaluation_service = AnswerEvaluationService(
            model_name=self.config.embedding_model_name,
            device=self.config.embedding_device,
        )
        self.feedback_generator = FeedbackGenerator(self.config)

        # Retain backward-compatible adapters
        self.transcriber = Transcriber(self.config)
        self.metrics_calculator = SpeechMetricsCalculator(self.config)
        self.evaluator = AnswerEvaluator(self.config)

    def calculate_overall_score(
        self,
        relevance_score: float,
        keyword_score: float,
        clarity_score: float,
        speech_delivery_score: float,
        question_type: str = "technical",
    ) -> float:
        """
        Calculate weighted overall interview answer score.
        For technical questions:
          - relevance: 35%
          - keyword coverage: 25%
          - clarity: 20%
          - speech delivery: 20%
        """
        q_type = question_type.lower()
        if q_type == "technical":
            weights = (0.35, 0.25, 0.20, 0.20)
        elif q_type in ("hr", "behavioral"):
            weights = (0.35, 0.15, 0.25, 0.25)
        else:  # project / general
            weights = (0.35, 0.20, 0.25, 0.20)

        overall = (
            (weights[0] * relevance_score)
            + (weights[1] * keyword_score)
            + (weights[2] * clarity_score)
            + (weights[3] * speech_delivery_score)
        )
        return round(max(0.0, min(100.0, overall)), 2)

    def analyze_pipeline(
        self,
        audio_path: str,
        question: str,
        reference_answer: str,
        expected_keywords: List[str],
        question_type: str = "technical",
        simulated_transcript: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Full multi-stage pipeline implementation.
        """
        # 1. Transcribe audio using TranscriptionService (or simulation fallback)
        if simulated_transcript is not None:
            transcription_data = {
                "transcript": simulated_transcript,
                "detected_language": self.config.whisper_language,
                "duration": 15.0,
                "processing_time": 0.05,
                "segments": [{"id": 0, "start": 0.0, "end": 15.0, "text": simulated_transcript}],
            }
        else:
            transcription_data = self.transcription_service.transcribe(audio_path)

        raw_transcript = transcription_data["transcript"]
        duration = float(transcription_data.get("duration", 0.0))
        segments = transcription_data.get("segments", [])
        language = transcription_data.get("detected_language", self.config.whisper_language)
        processing_time = float(transcription_data.get("processing_time", 0.0))

        # 2. Process transcript using TextProcessingService
        text_data = self.text_service.process_transcript(raw_transcript)
        cleaned_transcript = text_data["cleaned_transcript"]
        word_count = text_data["word_count"]
        filler_count = text_data["filler_word_count"]
        filler_words_found = list(text_data["filler_words_found"].keys())

        # 3. Calculate speaking delivery metrics using SpeechMetricsService
        delivery_data = self.metrics_service.compute_metrics(
            audio_duration=duration,
            word_count=word_count,
            segments=segments,
            filler_word_count=filler_count,
        )

        # 4. Evaluate relevance, keyword coverage, and clarity using AnswerEvaluationService
        eval_data = self.evaluation_service.evaluate_answer(
            question=question,
            candidate_answer=cleaned_transcript if cleaned_transcript else raw_transcript,
            reference_answer=reference_answer,
            expected_keywords=expected_keywords,
            question_type=question_type,
        )

        relevance_score = eval_data["relevance_score"]
        keyword_score = eval_data["keyword_score"]
        clarity_score = eval_data["clarity_score"]
        speech_delivery_score = delivery_data["speech_delivery_score"]

        # 5. Generate strengths and improvements using feedback generator
        strengths, improvements = self.feedback_generator.generate_strengths_and_improvements(
            relevance_score=relevance_score,
            keyword_score=keyword_score,
            clarity_score=clarity_score,
            speech_delivery_score=speech_delivery_score,
            wpm=delivery_data["words_per_minute"],
            pace_label=delivery_data["pace_label"],
            filler_count=filler_count,
            long_pause_count=delivery_data["long_pauses_count"],
            matched_keywords=eval_data["matched_keywords"],
            missing_keywords=eval_data["missing_keywords"],
            question_type=question_type,
        )

        # 6. Calculate overall score
        overall_score = self.calculate_overall_score(
            relevance_score=relevance_score,
            keyword_score=keyword_score,
            clarity_score=clarity_score,
            speech_delivery_score=speech_delivery_score,
            question_type=question_type,
        )

        # Return the exact JSON-serializable dictionary schema
        return {
            "transcript": raw_transcript,
            "cleaned_transcript": cleaned_transcript,
            "language": language,
            "scores": {
                "relevance": relevance_score,
                "keyword_coverage": keyword_score,
                "clarity": clarity_score,
                "speech_delivery": speech_delivery_score,
                "overall": overall_score,
            },
            "speech_metrics": {
                "duration_seconds": duration,
                "words_per_minute": delivery_data["words_per_minute"],
                "pace_label": delivery_data["pace_label"],
                "filler_word_count": filler_count,
                "filler_words_found": filler_words_found,
                "total_pause_seconds": delivery_data["total_pause_duration"],
                "long_pause_count": delivery_data["long_pauses_count"],
            },
            "matched_keywords": eval_data["matched_keywords"],
            "missing_keywords": eval_data["missing_keywords"],
            "strengths": strengths,
            "improvements": improvements,
            "metadata": {
                "whisper_model": self.config.whisper_model,
                "processing_time_seconds": processing_time,
            },
        }

    def analyze(
        self,
        audio_path: str,
        question: str,
        reference_answer: str,
        expected_keywords: List[str],
        question_type: str = "technical",
        simulated_transcript: Optional[str] = None,
    ) -> AnalysisReport:
        """
        Backwards-compatible dataclass return method.
        """
        result = self.analyze_pipeline(
            audio_path=audio_path,
            question=question,
            reference_answer=reference_answer,
            expected_keywords=expected_keywords,
            question_type=question_type,
            simulated_transcript=simulated_transcript,
        )

        tr = TranscriptionResult(
            transcript=result["transcript"],
            language=result["language"],
            duration_seconds=result["speech_metrics"]["duration_seconds"],
        )
        sm = SpeechMetrics(
            words_per_minute=result["speech_metrics"]["words_per_minute"],
            total_words=len(result["transcript"].split()),
            duration_seconds=result["speech_metrics"]["duration_seconds"],
            pause_count=result["speech_metrics"]["long_pause_count"],
            total_pause_duration=result["speech_metrics"]["total_pause_seconds"],
            filler_word_count=result["speech_metrics"]["filler_word_count"],
            filler_words_breakdown={f: 1 for f in result["speech_metrics"]["filler_words_found"]},
        )
        se = SemanticEvaluation(
            similarity_score=round(result["scores"]["relevance"] / 100.0, 3),
            keyword_coverage_score=round(result["scores"]["keyword_coverage"] / 100.0, 3),
            matched_keywords=result["matched_keywords"],
            missing_keywords=result["missing_keywords"],
            relevancy_score=round(result["scores"]["relevance"] / 100.0, 3),
        )
        fb = [
            FeedbackItem(category="strength", severity="positive", message=s, suggestion="Keep it up")
            for s in result["strengths"]
        ] + [
            FeedbackItem(category="improvement", severity="warning", message=imp, suggestion="Focus here")
            for imp in result["improvements"]
        ]

        return AnalysisReport(
            audio_path=audio_path,
            question=question,
            question_type=question_type,
            transcription=tr,
            speech_metrics=sm,
            semantic_evaluation=se,
            feedback=fb,
            overall_score=result["scores"]["overall"],
        )


def analyze_interview_answer(
    audio_path: str,
    question: str,
    reference_answer: str,
    expected_keywords: List[str],
    question_type: str = "technical",
    simulated_transcript: Optional[str] = None,
    config: Optional[EngineConfig] = None,
) -> Dict[str, Any]:
    """
    Public top-level function analyzing an interview audio recording:
    1. Transcribes audio using TranscriptionService.
    2. Processes transcript using TextProcessingService.
    3. Calculates speaking delivery metrics using SpeechMetricsService.
    4. Evaluates relevance, keyword coverage, and clarity using AnswerEvaluationService.
    5. Generates strengths and improvements using FeedbackGenerator.
    6. Calculates overall score with technical weights (35/25/20/20).

    Args:
        audio_path: Path to local audio file (.wav, .mp3, .webm, .m4a).
        question: Question asked.
        reference_answer: Benchmark canonical answer.
        expected_keywords: Expected domain keywords.
        question_type: 'technical' (default), 'hr', or 'project'.
        simulated_transcript: Optional transcript override for testing.
        config: Optional EngineConfig.

    Returns:
        dict: Complete JSON-serializable evaluation report with exact required schema.
    """
    engine = SpeechNLPEngine(config=config)
    return engine.analyze_pipeline(
        audio_path=audio_path,
        question=question,
        reference_answer=reference_answer,
        expected_keywords=expected_keywords,
        question_type=question_type,
        simulated_transcript=simulated_transcript,
    )
