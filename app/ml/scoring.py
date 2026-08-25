"""
app/ml/scoring.py
──────────────────
Score-to-label and recommendation mapping logic.
Keeps the "human-readable" output decisions separate from model inference.

To change thresholds or recommendations, edit only this file —
model.py and the API remain untouched.
"""
from __future__ import annotations

from typing import Optional

# ─── Engagement Scoring ───────────────────────────────────────────────────────

ENGAGEMENT_THRESHOLDS = [
    (80.0, "high_engagement",   "Excellent engagement! Keep up the current study pattern."),
    (50.0, "medium_engagement", "Good progress. Consider increasing interaction frequency."),
    (0.0,  "low_engagement",    "Low engagement detected. Try breaking your session into shorter, focused intervals."),
]

PRODUCTIVITY_THRESHOLDS = [
    (80.0, "high_productivity",    "Outstanding productivity. You are making great progress!"),
    (50.0, "medium_productivity",  "Moderate productivity. Reduce interruptions to improve focus."),
    (0.0,  "low_productivity",     "Low productivity detected. Consider using the Pomodoro technique."),
]

DIFFICULTY_LABELS = {
    0: ("easy",   "The material appears straightforward. Consider increasing difficulty."),
    1: ("medium", "The material is at an appropriate difficulty level. Keep going!"),
    2: ("hard",   "You are finding this material challenging. Consider reviewing prerequisites."),
}


def score_to_label_and_recommendation(
    score: float,
    prediction_type: str = "engagement",
) -> tuple[str, str]:
    """
    Convert a numeric score (0–100) to a human-readable label and recommendation.

    Parameters
    ----------
    score:
        The numeric prediction score.
    prediction_type:
        Determines which threshold table to use.

    Returns
    -------
    (label, recommendation)
    """
    thresholds = (
        ENGAGEMENT_THRESHOLDS
        if prediction_type in ("engagement", "recommendation")
        else PRODUCTIVITY_THRESHOLDS
    )

    for threshold, label, recommendation in thresholds:
        if score >= threshold:
            return label, recommendation

    # Fallback (should not be reached with thresholds starting at 0)
    return "unknown", "Unable to determine recommendation."


def class_index_to_label(
    class_index: int,
    prediction_type: str = "difficulty",
) -> tuple[str, str]:
    """
    Convert a classifier output index to a label and recommendation.

    Returns
    -------
    (label, recommendation)
    """
    label_info = DIFFICULTY_LABELS.get(class_index, ("unknown", "No recommendation available."))
    return label_info
