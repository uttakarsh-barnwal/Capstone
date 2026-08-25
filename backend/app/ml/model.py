"""
app/ml/model.py
────────────────
ML model abstraction layer for Nova AI.

Architecture:
    BaseMLModel (abstract)
        ├── EngagementModel      — engagement score 0-100
        ├── ProductivityModel    — productivity score 0-100
        └── DifficultyModel      — difficulty classifier (easy/medium/hard)

All models expose the same .predict() interface so MLService
doesn't care which model is loaded.

NOTE: These are BASELINE / PROTOTYPE models.
They use heuristic weighted scoring as a starting point.
The architecture is designed for drop-in replacement with
scikit-learn Pipeline, PyTorch, or HuggingFace models.

Model persistence:
    - If a .pkl artifact exists, it is loaded.
    - Otherwise the baseline heuristic model is used directly.
    - Call model.save() to persist a trained model.
"""
from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

logger = logging.getLogger(__name__)

ARTIFACTS_DIR = Path(__file__).parent / "artifacts"
ARTIFACTS_DIR.mkdir(exist_ok=True)


# ─── Prediction Result ────────────────────────────────────────────────────────

@dataclass
class PredictionResult:
    """Structured output from any ML model."""
    score: Optional[float]       # 0–100 for regression; None for classifiers
    label: str                   # human-readable label
    confidence: float            # 0.0–1.0
    recommendation: str          # actionable text


# ─── Base Class ───────────────────────────────────────────────────────────────

class BaseMLModel(ABC):
    """
    Abstract base class for all Nova AI ML models.

    Subclasses must implement:
        - predict(feature_vector) → PredictionResult
        - model_name (property)

    Optional overrides:
        - load() — restore model state from artifact
        - save() — persist model state to artifact
    """

    @property
    @abstractmethod
    def model_name(self) -> str: ...

    @abstractmethod
    def predict(self, feature_vector: np.ndarray) -> PredictionResult: ...

    def load(self, path: Optional[Path] = None) -> None:
        """Load model artifact from disk. Override in subclasses."""
        pass

    def save(self, path: Optional[Path] = None) -> None:
        """Save model artifact to disk. Override in subclasses."""
        pass


# ─── Engagement Model ─────────────────────────────────────────────────────────

class EngagementModel(BaseMLModel):
    """
    Baseline engagement scoring model.

    Prototype: Weighted linear combination of normalized features.

    Feature order (matches preprocess.py ENGAGEMENT_FEATURES):
        [session_duration, interactions, tasks, questions, revisions]

    All features are already normalized to [0,1] by preprocess.py.
    Score is scaled to [0, 100].

    Replacement path:
        1. Train a scikit-learn model.
        2. Call model.save() to persist the .pkl.
        3. The load() method will pick it up on next startup.
    """

    model_name = "engagement_model"

    # Heuristic weights — sum to 1.0
    _WEIGHTS = np.array([0.30, 0.25, 0.20, 0.15, 0.10], dtype=np.float32)

    def __init__(self) -> None:
        self._sklearn_model: Any = None
        self._use_sklearn = False

    def load(self, path: Optional[Path] = None) -> None:
        artifact = path or (ARTIFACTS_DIR / f"{self.model_name}.pkl")
        if artifact.exists():
            try:
                import joblib
                self._sklearn_model = joblib.load(artifact)
                self._use_sklearn = True
                logger.info("Loaded sklearn engagement model from %s", artifact)
            except Exception as exc:
                logger.warning("Failed to load artifact %s: %s. Using baseline.", artifact, exc)
                self._use_sklearn = False
        else:
            logger.info(
                "No artifact found at %s. Using heuristic baseline model.", artifact
            )

    def save(self, path: Optional[Path] = None) -> None:
        if self._sklearn_model is not None:
            import joblib
            artifact = path or (ARTIFACTS_DIR / f"{self.model_name}.pkl")
            joblib.dump(self._sklearn_model, artifact)
            logger.info("Saved engagement model to %s", artifact)

    def predict(self, feature_vector: np.ndarray) -> PredictionResult:
        from app.ml.scoring import score_to_label_and_recommendation

        if self._use_sklearn and self._sklearn_model is not None:
            score = float(self._sklearn_model.predict(feature_vector.reshape(1, -1))[0])
            score = float(np.clip(score, 0.0, 100.0))
            confidence = 0.85  # sklearn model confidence placeholder
        else:
            # Heuristic baseline: weighted dot product, scaled to 100
            weights = self._WEIGHTS[: len(feature_vector)]
            weights = weights / weights.sum()
            score = float(np.dot(feature_vector, weights) * 100)
            score = float(np.clip(score, 0.0, 100.0))
            # Confidence is lower for the baseline heuristic
            confidence = 0.65

        label, recommendation = score_to_label_and_recommendation(score, "engagement")
        return PredictionResult(
            score=round(score, 2),
            label=label,
            confidence=round(confidence, 2),
            recommendation=recommendation,
        )


# ─── Productivity Model ───────────────────────────────────────────────────────

class ProductivityModel(BaseMLModel):
    """
    Baseline productivity scoring model.

    Feature order (matches preprocess.py PRODUCTIVITY_FEATURES):
        [active_time, tasks_completed, interruption_count, interaction_count]

    Interruptions are penalised (inverted weight).
    """

    model_name = "productivity_model"

    _WEIGHTS = np.array([0.35, 0.35, -0.20, 0.10], dtype=np.float32)

    def predict(self, feature_vector: np.ndarray) -> PredictionResult:
        from app.ml.scoring import score_to_label_and_recommendation

        weights = self._WEIGHTS[: len(feature_vector)]
        # Shift score up so negative interruption weight doesn't push below 0
        raw = float(np.dot(feature_vector, weights)) + 0.20
        score = float(np.clip(raw * 100, 0.0, 100.0))

        label, recommendation = score_to_label_and_recommendation(score, "productivity")
        return PredictionResult(
            score=round(score, 2),
            label=label,
            confidence=0.65,
            recommendation=recommendation,
        )


# ─── Difficulty Model ─────────────────────────────────────────────────────────

class DifficultyModel(BaseMLModel):
    """
    Baseline difficulty classifier.

    Output classes: easy (0) | medium (1) | hard (2)

    Feature order (matches preprocess.py DIFFICULTY_FEATURES):
        [avg_response_time, incorrect_attempts, hints_requested, task_completion_rate]
    """

    model_name = "difficulty_model"

    def predict(self, feature_vector: np.ndarray) -> PredictionResult:
        from app.ml.scoring import class_index_to_label

        # Heuristic: high response time + many incorrect + many hints → hard
        # Use a simple rule: sum of difficulty signals (first 3 features) minus
        # completion rate (4th feature, inverted)
        n = len(feature_vector)
        difficulty_signal = feature_vector[0] if n > 0 else 0.0
        if n > 1:
            difficulty_signal = (difficulty_signal + feature_vector[1]) / 2
        if n > 2:
            difficulty_signal = (difficulty_signal + feature_vector[2]) / 3
        if n > 3:
            difficulty_signal = difficulty_signal * (1.0 - feature_vector[3] * 0.3)

        difficulty_signal = float(np.clip(difficulty_signal, 0.0, 1.0))

        if difficulty_signal < 0.33:
            class_idx = 0
        elif difficulty_signal < 0.66:
            class_idx = 1
        else:
            class_idx = 2

        label, recommendation = class_index_to_label(class_idx)
        return PredictionResult(
            score=None,       # classifier returns no continuous score
            label=label,
            confidence=round(0.55 + difficulty_signal * 0.30, 2),
            recommendation=recommendation,
        )


# ─── Model Registry ───────────────────────────────────────────────────────────

_MODEL_REGISTRY: Dict[str, BaseMLModel] = {}


def get_model(prediction_type: str) -> BaseMLModel:
    """
    Return the loaded model for a given prediction type.

    Models are instantiated once and cached (singleton per type).
    """
    if prediction_type not in _MODEL_REGISTRY:
        if prediction_type in ("engagement", "recommendation"):
            model = EngagementModel()
        elif prediction_type == "productivity":
            model = ProductivityModel()
        elif prediction_type == "difficulty":
            model = DifficultyModel()
        else:
            raise ValueError(f"No model registered for prediction_type: '{prediction_type}'")

        model.load()
        _MODEL_REGISTRY[prediction_type] = model

    return _MODEL_REGISTRY[prediction_type]
