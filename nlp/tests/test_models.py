"""
Tests for speech_nlp_engine data models and serialization.
"""

import sys
import os
import unittest

NLP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if NLP_DIR not in sys.path:
    sys.path.insert(0, NLP_DIR)

from speech_nlp_engine.models import (
    WordTimestamp,
    TranscriptionSegment,
    TranscriptionResult,
    SpeechMetrics,
    SemanticEvaluation,
    FeedbackItem,
    AnalysisReport,
)


class TestModels(unittest.TestCase):
    def test_word_timestamp_serialization(self):
        wt = WordTimestamp(word="hello", start=0.5, end=0.9, confidence=0.98)
        d = wt.to_dict()
        self.assertEqual(d["word"], "hello")
        self.assertEqual(d["start"], 0.5)
        self.assertEqual(d["end"], 0.9)
        self.assertEqual(d["confidence"], 0.98)

    def test_transcription_result_serialization(self):
        tr = TranscriptionResult(
            transcript="test transcript",
            language="en",
            duration_seconds=10.5,
            segments=[
                TranscriptionSegment(
                    id=0,
                    start=0.0,
                    end=5.0,
                    text="test transcript",
                    words=[WordTimestamp(word="test", start=0.0, end=1.0)],
                )
            ],
            confidence=0.95,
        )
        d = tr.to_dict()
        self.assertEqual(d["transcript"], "test transcript")
        self.assertEqual(len(d["segments"]), 1)
        self.assertEqual(d["segments"][0]["words"][0]["word"], "test")

    def test_analysis_report_serialization(self):
        tr = TranscriptionResult(transcript="ok", duration_seconds=5.0)
        sm = SpeechMetrics(
            words_per_minute=130.0,
            total_words=10,
            duration_seconds=5.0,
            pause_count=1,
            total_pause_duration=1.2,
            filler_word_count=0,
            filler_words_breakdown={},
        )
        se = SemanticEvaluation(
            similarity_score=0.85,
            keyword_coverage_score=1.0,
            matched_keywords=["process"],
            missing_keywords=[],
            relevancy_score=0.9,
        )
        fb = [
            FeedbackItem(
                category="pacing",
                severity="positive",
                message="Good pace",
                suggestion="Keep going",
            )
        ]
        report = AnalysisReport(
            audio_path="test.wav",
            question="What is a process?",
            question_type="technical",
            transcription=tr,
            speech_metrics=sm,
            semantic_evaluation=se,
            feedback=fb,
            overall_score=88.5,
        )

        d = report.to_dict()
        self.assertIsInstance(d, dict)
        self.assertEqual(d["audio_path"], "test.wav")
        self.assertEqual(d["overall_score"], 88.5)
        self.assertEqual(d["speech_metrics"]["words_per_minute"], 130.0)
        self.assertEqual(len(d["feedback"]), 1)


if __name__ == "__main__":
    unittest.main()
