"""
Tests for SpeechNLPEngine and analyze_interview_answer execution and schema.
"""

import json
import os
import sys
import unittest

NLP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if NLP_DIR not in sys.path:
    sys.path.insert(0, NLP_DIR)

from speech_nlp_engine import (
    SpeechNLPEngine,
    EngineConfig,
    analyze_interview_answer,
    AudioProcessingError,
    AudioNotFoundError,
)


class TestEngine(unittest.TestCase):
    def setUp(self):
        self.config = EngineConfig()
        self.engine = SpeechNLPEngine(self.config)

    def test_analyze_interview_answer_full_schema_and_weights(self):
        question = "What is the difference between a process and a thread?"
        reference = (
            "A process is an executing application instance with isolated memory space. "
            "A thread is a path of execution within a process that shares memory and resources."
        )
        keywords = ["process", "thread", "memory space", "concurrency"]
        simulated_transcript = (
            "Um, basically, a process is an executing instance of a program with dedicated memory space. "
            "A thread runs inside a process and shares memory to support concurrency."
        )

        result = analyze_interview_answer(
            audio_path="dummy_audio.wav",
            question=question,
            reference_answer=reference,
            expected_keywords=keywords,
            question_type="technical",
            simulated_transcript=simulated_transcript,
            config=self.config,
        )

        # 1. Verify Top-Level Schema Keys
        expected_top_keys = {
            "transcript",
            "cleaned_transcript",
            "language",
            "scores",
            "speech_metrics",
            "matched_keywords",
            "missing_keywords",
            "strengths",
            "improvements",
            "metadata",
        }
        self.assertEqual(set(result.keys()), expected_top_keys)

        # 2. Verify Scores Schema & Weighting (35/25/20/20 for technical)
        scores = result["scores"]
        expected_scores_keys = {
            "relevance",
            "keyword_coverage",
            "clarity",
            "speech_delivery",
            "overall",
        }
        self.assertEqual(set(scores.keys()), expected_scores_keys)

        expected_overall = round(
            (0.35 * scores["relevance"])
            + (0.25 * scores["keyword_coverage"])
            + (0.20 * scores["clarity"])
            + (0.20 * scores["speech_delivery"]),
            2,
        )
        self.assertEqual(scores["overall"], expected_overall)

        # 3. Verify Speech Metrics Schema
        metrics = result["speech_metrics"]
        expected_metrics_keys = {
            "duration_seconds",
            "words_per_minute",
            "pace_label",
            "filler_word_count",
            "filler_words_found",
            "total_pause_seconds",
            "long_pause_count",
        }
        self.assertEqual(set(metrics.keys()), expected_metrics_keys)
        self.assertIsInstance(metrics["filler_words_found"], list)
        self.assertIn("um", metrics["filler_words_found"])
        self.assertIn("basically", metrics["filler_words_found"])

        # 4. Verify Keywords
        self.assertIsInstance(result["matched_keywords"], list)
        self.assertIsInstance(result["missing_keywords"], list)
        self.assertIn("process", result["matched_keywords"])
        self.assertIn("thread", result["matched_keywords"])

        # 5. Verify Strengths and Improvements
        self.assertIsInstance(result["strengths"], list)
        self.assertIsInstance(result["improvements"], list)
        self.assertGreater(len(result["strengths"]) + len(result["improvements"]), 0)

        # 6. Verify Metadata Schema
        meta = result["metadata"]
        self.assertIn("whisper_model", meta)
        self.assertIn("processing_time_seconds", meta)

        # 7. Verify Result is 100% JSON-serializable
        serialized = json.dumps(result)
        self.assertIsInstance(serialized, str)

    def test_missing_audio_raises_error(self):
        with self.assertRaises((AudioProcessingError, AudioNotFoundError)):
            analyze_interview_answer(
                audio_path="non_existent_audio_path_12345.wav",
                question="What is a thread?",
                reference_answer="A thread is a path of execution.",
                expected_keywords=["thread"],
            )

    def test_backwards_compatible_analyze_report(self):
        report = self.engine.analyze(
            audio_path="dummy.wav",
            question="What is a process?",
            reference_answer="A process is an execution instance.",
            expected_keywords=["process"],
            simulated_transcript="A process is an execution instance.",
        )
        self.assertIsNotNone(report)
        self.assertGreater(report.overall_score, 0.0)
        self.assertIsInstance(report.to_dict(), dict)


if __name__ == "__main__":
    unittest.main()
