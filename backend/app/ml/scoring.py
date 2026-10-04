"""
app/ml/scoring.py
──────────────────
Score-to-label and recommendation mapping logic for the Smart Interview Platform.
Keeps the "human-readable" output decisions separate from model inference.
"""
from __future__ import annotations

from typing import Optional

# ─── Interview Scoring Thresholds ─────────────────────────────────────────────

TECHNICAL_THRESHOLDS = [
    (85.0, "strong_technical", "Excellent technical knowledge! Your answers were accurate, structured, and detailed."),
    (60.0, "average_technical", "Good fundamental knowledge, but some answers lacked architectural depth. Consider reviewing advanced edge cases."),
    (0.0,  "weak_technical", "Several inaccuracies detected. We recommend reviewing the core technologies and failure modes for this role."),
]

COMMUNICATION_THRESHOLDS = [
    (85.0, "strong_communication", "Outstanding communication. You spoke clearly, concisely, and with steady cadence."),
    (60.0, "average_communication", "Good communication, but try to reduce filler words and structure your thoughts more directly."),
    (0.0,  "weak_communication", "Communication was unclear or hesitating at times. Practice structuring your answers using the STAR method."),
]

ENGAGEMENT_THRESHOLDS = [
    (85.0, "high_engagement", "High sustained gaze contact and active conversational pacing throughout the evaluation."),
    (60.0, "moderate_engagement", "Acceptable focus with occasional gaze wandering or cadence fluctuations."),
    (0.0,  "low_engagement", "Frequent gaze deviations and prolonged pauses detected. Maintain direct eye contact with the camera."),
]

DIFFICULTY_THRESHOLDS = [
    (75.0, "advanced_difficulty", "Prompt probed complex system boundaries, partition handling, and tail-latency trade-offs."),
    (50.0, "intermediate_difficulty", "Standard production scenarios testing core framework mechanics and concurrency controls."),
    (0.0,  "foundational_difficulty", "Foundational question evaluating fundamental domain concepts and definitions."),
]


def score_to_label_and_recommendation(
    score: float,
    prediction_type: str = "technical",
) -> tuple[str, str]:
    """
    Convert a numeric score (0–100) to a human-readable label and recommendation.
    """
    if prediction_type == "technical":
        thresholds = TECHNICAL_THRESHOLDS
    elif prediction_type == "communication":
        thresholds = COMMUNICATION_THRESHOLDS
    elif prediction_type in {"engagement", "multimodal", "recommendation"}:
        thresholds = ENGAGEMENT_THRESHOLDS
    elif prediction_type in {"difficulty", "productivity"}:
        thresholds = DIFFICULTY_THRESHOLDS
    else:
        thresholds = TECHNICAL_THRESHOLDS

    for threshold, label, recommendation in thresholds:
        if score >= threshold:
            return label, recommendation

    return "unknown", "Unable to determine recommendation."
