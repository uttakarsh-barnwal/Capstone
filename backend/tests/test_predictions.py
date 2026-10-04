"""tests/test_predictions.py — Smart Interview Platform ML scoring and model tests."""
from __future__ import annotations

import numpy as np
import pytest

from app.ml.model import (
    TechnicalScoreModel,
    CommunicationScoreModel,
    PredictionResult,
    get_model,
)
from app.ml.scoring import score_to_label_and_recommendation
from app.services.ml_service import MLService


class TestMLScoring:

    def test_technical_model_scoring(self):
        model = TechnicalScoreModel()
        # High performance vector: [keyword_match, semantic_similarity, problem_solved]
        features = np.array([0.9, 0.9, 1.0], dtype=np.float32)
        result = model.predict(features)
        assert isinstance(result, PredictionResult)
        assert result.score >= 85.0
        assert result.label == "strong_technical"
        assert "Excellent" in result.recommendation

    def test_technical_model_low_score(self):
        model = TechnicalScoreModel()
        features = np.array([0.2, 0.3, 0.0], dtype=np.float32)
        result = model.predict(features)
        assert result.score < 60.0
        assert result.label == "weak_technical"

    def test_communication_model_scoring(self):
        model = CommunicationScoreModel()
        # Good grammar, good pace, low filler penalty
        features = np.array([0.9, 0.8, 0.1], dtype=np.float32)
        result = model.predict(features)
        assert isinstance(result, PredictionResult)
        assert 0.0 <= result.score <= 100.0
        assert result.label in {"strong_communication", "average_communication", "weak_communication"}

    def test_model_registry(self):
        tech_model = get_model("technical")
        assert isinstance(tech_model, TechnicalScoreModel)

        comm_model = get_model("communication")
        assert isinstance(comm_model, CommunicationScoreModel)

        with pytest.raises(ValueError):
            get_model("unknown_type")

    def test_multimodal_model_scoring(self):
        model = get_model("multimodal")
        features = np.array([0.9, 0.9, 0.5, 0.0], dtype=np.float32)
        result = model.predict(features)
        assert isinstance(result, PredictionResult)
        assert result.score >= 80.0
        assert result.label in {"high_engagement", "moderate_engagement"}

    def test_engagement_model_scoring(self):
        model = get_model("engagement")
        features = np.array([0.8, 0.7, 0.9, 0.6, 0.5], dtype=np.float32)
        result = model.predict(features)
        assert isinstance(result, PredictionResult)
        assert 0.0 <= result.score <= 100.0

    def test_productivity_and_difficulty_models(self):
        prod_model = get_model("productivity")
        result_prod = prod_model.predict(np.array([0.8, 0.9, 0.1, 0.7], dtype=np.float32))
        assert isinstance(result_prod, PredictionResult)

        diff_model = get_model("difficulty")
        result_diff = diff_model.predict(np.array([0.7, 0.5, 0.3, 0.8], dtype=np.float32))
        assert isinstance(result_diff, PredictionResult)

    def test_score_to_label_and_recommendation(self):
        label, rec = score_to_label_and_recommendation(90.0, "technical")
        assert label == "strong_technical"

        label, rec = score_to_label_and_recommendation(70.0, "communication")
        assert label == "average_communication"

        label, rec = score_to_label_and_recommendation(88.0, "multimodal")
        assert label == "high_engagement"

    def test_ml_service_end_to_end(self):
        service = MLService()
        result_tech = service.predict({
            "keyword_match_ratio": 0.90,
            "semantic_similarity": 0.90,
            "problem_solved_flag": 1.0,
            "domain_depth_score": 0.90,
        }, prediction_type="technical")
        assert isinstance(result_tech, PredictionResult)
        assert result_tech.score >= 85.0
        assert result_tech.label == "strong_technical"

        result_comm = service.predict({
            "grammar_score": 0.90,
            "pace_normalized": 0.80,
            "filler_word_penalty": 0.05,
            "clarity_score": 0.88,
        }, prediction_type="communication")
        assert isinstance(result_comm, PredictionResult)
        assert result_comm.score > 70.0

        result_multi = service.predict({
            "eye_contact_ratio": 92.0,
            "attentiveness_score": 90.0,
            "speaking_pace_wpm": 135.0,
            "filler_words_count": 1,
        }, prediction_type="multimodal")
        assert isinstance(result_multi, PredictionResult)
        assert result_multi.score > 70.0
