"""
Unit tests for AnswerEvaluationService with mocked sentence-transformers models.
"""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch

NLP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if NLP_DIR not in sys.path:
    sys.path.insert(0, NLP_DIR)

# Mock sentence_transformers and sklearn if not pre-installed in Python environment
if "sentence_transformers" not in sys.modules:
    mock_st = MagicMock()
    sys.modules["sentence_transformers"] = mock_st

if "sklearn" not in sys.modules:
    mock_sklearn = MagicMock()
    sys.modules["sklearn"] = mock_sklearn
    sys.modules["sklearn.metrics"] = MagicMock()
    sys.modules["sklearn.metrics.pairwise"] = MagicMock()

from speech_nlp_engine.answer_evaluation import AnswerEvaluationService


class TestAnswerEvaluationService(unittest.TestCase):
    def setUp(self):
        AnswerEvaluationService.clear_model_cache()
        self.service = AnswerEvaluationService(model_name="all-MiniLM-L6-v2")

    def tearDown(self):
        AnswerEvaluationService.clear_model_cache()

    # --------------------------------------------------------------------------
    # 1. MODEL REUSE TEST (SINGLE LOAD)
    # --------------------------------------------------------------------------
    def test_model_loaded_once_and_reused(self):
        mock_model_instance = MagicMock()
        mock_constructor = MagicMock(return_value=mock_model_instance)

        with patch.object(sys.modules["sentence_transformers"], "SentenceTransformer", mock_constructor):
            service1 = AnswerEvaluationService(model_name="all-MiniLM-L6-v2")
            m1 = service1.get_model()

            service2 = AnswerEvaluationService(model_name="all-MiniLM-L6-v2")
            m2 = service2.get_model()

            self.assertIs(m1, m2)
            self.assertEqual(mock_constructor.call_count, 1)

    # --------------------------------------------------------------------------
    # 2. RELEVANCE SCORE & COSINE SIMILARITY TEST
    # --------------------------------------------------------------------------
    def test_relevance_score_with_mocked_embeddings(self):
        mock_model = MagicMock()
        # Return dummy 384-dimensional unit vectors
        mock_model.encode.return_value = [
            [0.5, 0.5, 0.5, 0.5],
            [0.5, 0.5, 0.5, 0.5],
        ]

        def mock_cosine(a, b):
            return [[0.85]]

        with patch.object(self.service, "get_model", return_value=mock_model):
            with patch("sklearn.metrics.pairwise.cosine_similarity", side_effect=mock_cosine):
                score = self.service.compute_relevance_score(
                    candidate_answer="A process is an executing program with isolated memory.",
                    reference_answer="A process is an execution instance with private memory space.",
                )
                self.assertEqual(score, 85.0)

    def test_empty_candidate_answer_returns_zero(self):
        score = self.service.compute_relevance_score("", "Reference answer here.")
        self.assertEqual(score, 0.0)

        ws_score = self.service.compute_relevance_score("   ", "Reference answer here.")
        self.assertEqual(ws_score, 0.0)

    # --------------------------------------------------------------------------
    # 3. LEMMATIZED KEYWORD MATCHING
    # --------------------------------------------------------------------------
    def test_lemmatized_keyword_matching(self):
        # "processes" should match keyword "process"
        # "threads" should match keyword "thread"
        # "optimizes" should match keyword "optimize"
        candidate = "The application processes requests and manages threads while it optimizes disk I/O."
        expected = ["process", "thread", "optimize", "unrelated_concept"]

        matched, missing, coverage = self.service.match_keywords_with_lemmas_and_synonyms(
            candidate, expected
        )

        self.assertIn("process", matched)
        self.assertIn("thread", matched)
        self.assertIn("optimize", matched)
        self.assertIn("unrelated_concept", missing)
        self.assertEqual(coverage, 75.0)

    # --------------------------------------------------------------------------
    # 4. SYNONYM KEYWORD MATCHING
    # --------------------------------------------------------------------------
    def test_synonym_keyword_matching(self):
        # Candidate says "db" and "resolve"
        # Keywords expected: "database" and "solve"
        candidate = "We migrated our db to improve query latency and resolve memory leaks."
        expected = ["database", "solve", "kubernetes"]

        matched, missing, coverage = self.service.match_keywords_with_lemmas_and_synonyms(
            candidate, expected
        )

        self.assertIn("database", matched)  # Matched via synonym "db"
        self.assertIn("solve", matched)     # Matched via synonym "resolve"
        self.assertIn("kubernetes", missing)
        self.assertEqual(round(coverage, 2), 66.67)

    # --------------------------------------------------------------------------
    # 5. CLARITY SCORE CALCULATION
    # --------------------------------------------------------------------------
    def test_clarity_score_deductions(self):
        # High clarity: articulate, clean, good length (50 words), zero fillers, zero repetitions
        clean_text = (
            "A process is an executing program that encapsulates isolated memory space and dedicated system resources. "
            "In contrast, threads are concurrent execution paths within the same process sharing virtual memory. "
            "This shared memory model significantly reduces context switching overhead and enables responsive multiprocessing architectures."
        )
        high_clarity = self.service.compute_clarity_score(clean_text)
        self.assertGreaterEqual(high_clarity, 90.0)

        # Low clarity: too brief (< 20 words) with fillers and repetitions
        disfluent_text = "Um, basically, we we did did like like that."
        low_clarity = self.service.compute_clarity_score(disfluent_text)
        # Should have substantial deductions (too brief -25, fillers -6, repetitions -15)
        self.assertLess(low_clarity, 65.0)

    # --------------------------------------------------------------------------
    # 6. FULL EVALUATION SCHEMA RETURN
    # --------------------------------------------------------------------------
    def test_evaluate_answer_schema(self):
        mock_model = MagicMock()
        mock_model.encode.return_value = [[0.1] * 4, [0.1] * 4]

        def mock_cosine(a, b):
            return [[0.78]]

        with patch.object(self.service, "get_model", return_value=mock_model):
            with patch("sklearn.metrics.pairwise.cosine_similarity", side_effect=mock_cosine):
                result = self.service.evaluate_answer(
                    question="What is a process?",
                    candidate_answer="A process is an executing instance of a program with its own memory space.",
                    reference_answer="A process is an executing instance with dedicated memory.",
                    expected_keywords=["process", "memory space", "thread"],
                    question_type="technical",
                )

                # Verify exact required keys
                expected_keys = {
                    "relevance_score",
                    "keyword_score",
                    "clarity_score",
                    "matched_keywords",
                    "missing_keywords",
                    "evaluation_feedback",
                }
                self.assertEqual(set(result.keys()), expected_keys)

                # Verify types and value ranges
                self.assertIsInstance(result["relevance_score"], float)
                self.assertIsInstance(result["keyword_score"], float)
                self.assertIsInstance(result["clarity_score"], float)
                self.assertIsInstance(result["matched_keywords"], list)
                self.assertIsInstance(result["missing_keywords"], list)
                self.assertIsInstance(result["evaluation_feedback"], list)

                self.assertEqual(result["relevance_score"], 78.0)
                self.assertIn("process", result["matched_keywords"])
                self.assertIn("memory space", result["matched_keywords"])
                self.assertIn("thread", result["missing_keywords"])
                self.assertGreater(len(result["evaluation_feedback"]), 0)


if __name__ == "__main__":
    unittest.main()
