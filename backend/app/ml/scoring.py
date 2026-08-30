"""
app/ml/scoring.py
──────────────────
Score-to-label and recommendation mapping logic for the Smart Interview Platform.
Keeps the "human-readable" output decisions separate from model inference.
"""
from __future__ import annotations

from typing import Optional

# ─── Interview Scoring ────────────────────────────────────────────────────────

TECHNICAL_THRESHOLDS = [
    (85.0, "strong_technical", "Excellent technical knowledge! Your answers were accurate and detailed."),
    (60.0, "average_technical", "Good fundamental knowledge, but some answers lacked depth. Consider reviewing advanced concepts."),
    (0.0,  "weak_technical", "Several inaccuracies detected. We recommend reviewing the core technologies for this role."),
]

COMMUNICATION_THRESHOLDS = [
    (85.0, "strong_communication", "Outstanding communication. You spoke clearly and concisely."),
    (60.0, "average_communication", "Good communication, but try to reduce filler words and structure your thoughts more clearly."),
    (0.0,  "weak_communication", "Communication was unclear at times. Practice structuring your answers using the STAR method."),
]

def score_to_label_and_recommendation(
    score: float,
    prediction_type: str = "technical",
) -> tuple[str, str]:
    """
    Convert a numeric score (0–100) to a human-readable label and recommendation.
    """
    thresholds = (
        TECHNICAL_THRESHOLDS
        if prediction_type == "technical"
        else COMMUNICATION_THRESHOLDS
    )

    for threshold, label, recommendation in thresholds:
        if score >= threshold:
            return label, recommendation

    return "unknown", "Unable to determine recommendation."
