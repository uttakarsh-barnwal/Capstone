"""
app/ml/model.py
────────────────
ML model abstraction layer for the Smart Interview Platform.

Architecture:
    BaseMLModel (abstract)
        ├── TechnicalScoreModel      — technical score 0-100 based on answer relevance/accuracy
        └── CommunicationScoreModel  — communication score 0-100 based on grammar, pace, filler words

NOTE: These are BASELINE / PROTOTYPE heuristic models for Review 1.
They are designed to be replaced with LLM API calls or actual NLP/audio models.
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
    Baseline technical scoring model.
    Mock feature vector: [keyword_match_ratio, semantic_similarity, problem_solved_flag]
    """
    model_name = "technical_model"
    _WEIGHTS = np.array([0.4, 0.4, 0.2], dtype=np.float32)

    def predict(self, feature_vector: np.ndarray) -> PredictionResult:
        from app.ml.scoring import score_to_label_and_recommendation
        
        # Heuristic scoring
        weights = self._WEIGHTS[: len(feature_vector)]
        weights = weights / weights.sum() if weights.sum() > 0 else weights
        score = float(np.dot(feature_vector, weights) * 100)
        score = float(np.clip(score, 0.0, 100.0))

        label, recommendation = score_to_label_and_recommendation(score, "technical")
        return PredictionResult(score=round(score, 2), label=label, confidence=0.75, recommendation=recommendation)


# ─── Communication Score Model ────────────────────────────────────────────────

class CommunicationScoreModel(BaseMLModel):
    """
    Baseline communication scoring model.
    Mock feature vector: [grammar_score, pace_normalized, filler_word_penalty]
    """
    model_name = "communication_model"
    _WEIGHTS = np.array([0.5, 0.3, -0.2], dtype=np.float32)

    def predict(self, feature_vector: np.ndarray) -> PredictionResult:
        from app.ml.scoring import score_to_label_and_recommendation

        weights = self._WEIGHTS[: len(feature_vector)]
        raw = float(np.dot(feature_vector, weights)) + 0.2
        score = float(np.clip(raw * 100, 0.0, 100.0))

        label, recommendation = score_to_label_and_recommendation(score, "communication")
        return PredictionResult(score=round(score, 2), label=label, confidence=0.75, recommendation=recommendation)


# ─── Model Registry ───────────────────────────────────────────────────────────

_MODEL_REGISTRY: Dict[str, BaseMLModel] = {}

def get_model(prediction_type: str) -> BaseMLModel:
    if prediction_type not in _MODEL_REGISTRY:
        if prediction_type == "technical":
            model = TechnicalScoreModel()
        elif prediction_type == "communication":
            model = CommunicationScoreModel()
        else:
            raise ValueError(f"No model registered for prediction_type: '{prediction_type}'")
        _MODEL_REGISTRY[prediction_type] = model
    return _MODEL_REGISTRY[prediction_type]
