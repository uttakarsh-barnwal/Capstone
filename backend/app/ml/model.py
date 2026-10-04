"""
app/ml/model.py
────────────────
ML model abstraction layer for the Smart Interview Platform.

Architecture:
    BaseMLModel (abstract)
        ├── TechnicalScoreModel      — technical score 0-100 based on answer relevance/accuracy/depth
        ├── CommunicationScoreModel  — communication score 0-100 based on grammar, pace, filler words
        ├── MultimodalScoreModel     — multimodal engagement score based on gaze and attention
        ├── EngagementScoreModel     — interaction & session duration engagement score
        ├── ProductivityScoreModel   — candidate task completion and active pacing
        └── DifficultyScoreModel     — prompt complexity scoring
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict
import numpy as np

logger = logging.getLogger(__name__)

# ─── Prediction Result ────────────────────────────────────────────────────────

@dataclass
class PredictionResult:
    """Structured output from any ML model."""
    score: float
    label: str
    confidence: float
    recommendation: str


# ─── Base Class ───────────────────────────────────────────────────────────────

class BaseMLModel(ABC):
    @property
    @abstractmethod
    def model_name(self) -> str: ...

    @abstractmethod
    def predict(self, feature_vector: np.ndarray) -> PredictionResult: ...


# ─── Technical Score Model ────────────────────────────────────────────────────

class TechnicalScoreModel(BaseMLModel):
    """
    Evaluates technical domain fluency.
    Feature vector: [keyword_match_ratio, semantic_similarity, problem_solved_flag, domain_depth_score]
    """
    model_name = "technical_model"
    _WEIGHTS = np.array([0.35, 0.35, 0.15, 0.15], dtype=np.float32)

    def predict(self, feature_vector: np.ndarray) -> PredictionResult:
        from app.ml.scoring import score_to_label_and_recommendation
        
        weights = self._WEIGHTS[: len(feature_vector)]
        weights = weights / weights.sum() if weights.sum() > 0 else weights
        score = float(np.dot(feature_vector, weights) * 100)
        score = float(np.clip(score, 0.0, 100.0))

        label, recommendation = score_to_label_and_recommendation(score, "technical")
        return PredictionResult(score=round(score, 2), label=label, confidence=0.88, recommendation=recommendation)


# ─── Communication Score Model ────────────────────────────────────────────────

class CommunicationScoreModel(BaseMLModel):
    """
    Evaluates articulation, grammar, filler word control, and pace.
    Feature vector: [grammar_score, pace_normalized, filler_word_penalty, clarity_score]
    """
    model_name = "communication_model"
    _WEIGHTS = np.array([0.35, 0.25, -0.15, 0.25], dtype=np.float32)

    def predict(self, feature_vector: np.ndarray) -> PredictionResult:
        from app.ml.scoring import score_to_label_and_recommendation

        weights = self._WEIGHTS[: len(feature_vector)]
        raw = float(np.dot(feature_vector, weights)) + 0.15
        score = float(np.clip(raw * 100, 0.0, 100.0))

        label, recommendation = score_to_label_and_recommendation(score, "communication")
        return PredictionResult(score=round(score, 2), label=label, confidence=0.85, recommendation=recommendation)


# ─── Multimodal Score Model ───────────────────────────────────────────────────

class MultimodalScoreModel(BaseMLModel):
    """
    Evaluates computer vision gaze centering and acoustic prosodics.
    Feature vector: [eye_contact_ratio, attentiveness_score, speaking_pace_wpm, filler_words_count]
    """
    model_name = "multimodal_model"
    _WEIGHTS = np.array([0.45, 0.40, 0.10, -0.05], dtype=np.float32)

    def predict(self, feature_vector: np.ndarray) -> PredictionResult:
        from app.ml.scoring import score_to_label_and_recommendation

        weights = self._WEIGHTS[: len(feature_vector)]
        raw = float(np.dot(feature_vector, weights))
        score = float(np.clip(raw * 100, 0.0, 100.0))

        label, recommendation = score_to_label_and_recommendation(score, "multimodal")
        return PredictionResult(score=round(score, 2), label=label, confidence=0.91, recommendation=recommendation)


# ─── Engagement Score Model ───────────────────────────────────────────────────

class EngagementScoreModel(BaseMLModel):
    """
    Evaluates overall candidate engagement and responsiveness across interview interactions.
    """
    model_name = "engagement_model"
    _WEIGHTS = np.array([0.25, 0.25, 0.20, 0.15, 0.15], dtype=np.float32)

    def predict(self, feature_vector: np.ndarray) -> PredictionResult:
        from app.ml.scoring import score_to_label_and_recommendation

        weights = self._WEIGHTS[: len(feature_vector)]
        weights = weights / weights.sum() if weights.sum() > 0 else weights
        score = float(np.clip(np.dot(feature_vector, weights) * 100, 0.0, 100.0))

        label, recommendation = score_to_label_and_recommendation(score, "engagement")
        return PredictionResult(score=round(score, 2), label=label, confidence=0.80, recommendation=recommendation)


# ─── Productivity Score Model ─────────────────────────────────────────────────

class ProductivityScoreModel(BaseMLModel):
    model_name = "productivity_model"
    _WEIGHTS = np.array([0.4, 0.3, -0.15, 0.15], dtype=np.float32)

    def predict(self, feature_vector: np.ndarray) -> PredictionResult:
        from app.ml.scoring import score_to_label_and_recommendation

        weights = self._WEIGHTS[: len(feature_vector)]
        score = float(np.clip(np.dot(feature_vector, weights) * 100, 0.0, 100.0))
        label, recommendation = score_to_label_and_recommendation(score, "productivity")
        return PredictionResult(score=round(score, 2), label=label, confidence=0.80, recommendation=recommendation)


# ─── Difficulty Score Model ───────────────────────────────────────────────────

class DifficultyScoreModel(BaseMLModel):
    model_name = "difficulty_model"
    _WEIGHTS = np.array([0.35, 0.30, 0.15, 0.20], dtype=np.float32)

    def predict(self, feature_vector: np.ndarray) -> PredictionResult:
        from app.ml.scoring import score_to_label_and_recommendation

        weights = self._WEIGHTS[: len(feature_vector)]
        score = float(np.clip(np.dot(feature_vector, weights) * 100, 0.0, 100.0))
        label, recommendation = score_to_label_and_recommendation(score, "difficulty")
        return PredictionResult(score=round(score, 2), label=label, confidence=0.82, recommendation=recommendation)


# ─── Model Registry ───────────────────────────────────────────────────────────

_MODEL_REGISTRY: Dict[str, BaseMLModel] = {}

def get_model(prediction_type: str) -> BaseMLModel:
    if prediction_type not in _MODEL_REGISTRY:
        if prediction_type == "technical":
            model = TechnicalScoreModel()
        elif prediction_type == "communication":
            model = CommunicationScoreModel()
        elif prediction_type in {"multimodal", "engagement", "recommendation"}:
            model = EngagementScoreModel() if prediction_type != "multimodal" else MultimodalScoreModel()
        elif prediction_type == "productivity":
            model = ProductivityScoreModel()
        elif prediction_type == "difficulty":
            model = DifficultyScoreModel()
        else:
            raise ValueError(f"No model registered for prediction_type: '{prediction_type}'")
        _MODEL_REGISTRY[prediction_type] = model
    return _MODEL_REGISTRY[prediction_type]
