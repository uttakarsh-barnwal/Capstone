"""
app/ml/preprocess.py
─────────────────────
Feature preprocessing pipeline for Nova AI's ML models.

Architecture:
    Raw feature dict from API
          ↓
    Validation (required fields check)
          ↓
    Feature extraction (derived features)
          ↓
    Normalization / clipping
          ↓
    Feature vector (numpy array)
          ↓
    ML Model

This module is intentionally decoupled from FastAPI —
it can be used standalone, in tests, or replaced entirely.
"""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Tuple

import numpy as np

logger = logging.getLogger(__name__)

# ─── Feature Definitions ──────────────────────────────────────────────────────
TECHNICAL_FEATURES: List[Tuple[str, float, float, float]] = [
    ("keyword_match_ratio", 0.5, 0.0, 1.0),
    ("semantic_similarity", 0.5, 0.0, 1.0),
    ("problem_solved_flag", 1.0, 0.0, 1.0),
    ("domain_depth_score", 0.5, 0.0, 1.0),
]

COMMUNICATION_FEATURES: List[Tuple[str, float, float, float]] = [
    ("grammar_score", 0.8, 0.0, 1.0),
    ("pace_normalized", 0.7, 0.0, 1.0),
    ("filler_word_penalty", 0.1, 0.0, 1.0),
    ("clarity_score", 0.8, 0.0, 1.0),
]

ENGAGEMENT_FEATURES: List[Tuple[str, float, float, float]] = [
    ("session_duration_minutes", 0.0, 0.0, 480.0),  # max 8 hours
    ("interactions_count", 0.0, 0.0, 500.0),
    ("tasks_completed", 0.0, 0.0, 100.0),
    ("questions_asked", 0.0, 0.0, 200.0),
    ("revision_events", 0.0, 0.0, 100.0),
]

PRODUCTIVITY_FEATURES: List[Tuple[str, float, float, float]] = [
    ("active_time_minutes", 0.0, 0.0, 480.0),
    ("tasks_completed", 0.0, 0.0, 100.0),
    ("interruption_count", 0.0, 0.0, 100.0),
    ("interaction_count", 0.0, 0.0, 500.0),
]

DIFFICULTY_FEATURES: List[Tuple[str, float, float, float]] = [
    ("avg_response_time_seconds", 0.0, 0.0, 300.0),
    ("incorrect_attempts", 0.0, 0.0, 50.0),
    ("hints_requested", 0.0, 0.0, 20.0),
    ("task_completion_rate", 1.0, 0.0, 1.0),
]

MULTIMODAL_FEATURES: List[Tuple[str, float, float, float]] = [
    ("eye_contact_ratio", 85.0, 0.0, 100.0),
    ("attentiveness_score", 88.0, 0.0, 100.0),
    ("speaking_pace_wpm", 130.0, 0.0, 250.0),
    ("filler_words_count", 0.0, 0.0, 50.0),
]

FEATURE_MAP: Dict[str, List[Tuple[str, float, float, float]]] = {
    "technical": TECHNICAL_FEATURES,
    "communication": COMMUNICATION_FEATURES,
    "engagement": ENGAGEMENT_FEATURES,
    "productivity": PRODUCTIVITY_FEATURES,
    "difficulty": DIFFICULTY_FEATURES,
    "multimodal": MULTIMODAL_FEATURES,
    "recommendation": ENGAGEMENT_FEATURES,  # reuse engagement features for baseline
}


# ─── Preprocessing Functions ──────────────────────────────────────────────────

def extract_features(
    raw_features: Dict[str, Any],
    prediction_type: str = "engagement",
) -> np.ndarray:
    """
    Extract, validate, normalize, and return a feature vector.

    Parameters
    ----------
    raw_features:
        The raw feature dictionary from the API request.
    prediction_type:
        Which feature set to use.

    Returns
    -------
    np.ndarray
        1-D float32 feature vector ready for model inference.

    Raises
    ------
    ValueError
        If ``prediction_type`` is not supported.
    """
    feature_defs = FEATURE_MAP.get(prediction_type)
    if feature_defs is None:
        raise ValueError(
            f"Unsupported prediction_type: '{prediction_type}'. "
            f"Valid types: {list(FEATURE_MAP.keys())}"
        )

    vector: List[float] = []
    for name, default, min_val, max_val in feature_defs:
        raw = raw_features.get(name, default)
        try:
            value = float(raw)
        except (TypeError, ValueError):
            logger.warning(
                "Feature '%s' has non-numeric value '%s', using default %s",
                name, raw, default,
            )
            value = default

        # Clip to valid range
        value = float(np.clip(value, min_val, max_val))

        # Normalize to [0, 1] within the valid range
        if max_val > min_val:
            value = (value - min_val) / (max_val - min_val)

        vector.append(value)

    return np.array(vector, dtype=np.float32)


def get_feature_names(prediction_type: str = "engagement") -> List[str]:
    """Return the ordered list of feature names for a given prediction type."""
    defs = FEATURE_MAP.get(prediction_type, [])
    return [name for name, *_ in defs]
