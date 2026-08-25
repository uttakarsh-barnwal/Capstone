"""
app/schemas/prediction.py
──────────────────────────
Pydantic schemas for the ML prediction API.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, Field

PredictionTypeLiteral = Literal["engagement", "productivity", "difficulty", "recommendation"]


# ─── Request Schemas ──────────────────────────────────────────────────────────

class PredictionRequest(BaseModel):
    session_id: uuid.UUID = Field(
        ..., description="Session to generate a prediction for."
    )
    prediction_type: PredictionTypeLiteral = Field(
        default="engagement",
        description="Which ML model to invoke.",
    )
    features: Dict[str, Any] = Field(
        ...,
        examples=[
            {
                "session_duration_minutes": 45,
                "interactions_count": 12,
                "tasks_completed": 4,
                "questions_asked": 7,
                "revision_events": 2,
            }
        ],
        description="Raw feature dictionary — preprocessing happens server-side.",
    )


# ─── Response Schemas ─────────────────────────────────────────────────────────

class PredictionResponse(BaseModel):
    prediction_id: uuid.UUID
    session_id: uuid.UUID
    prediction_type: str
    score: Optional[float] = Field(None, ge=0.0, le=100.0)
    label: Optional[str] = None
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    recommendation: Optional[str] = None
    model_version: str
    created_at: datetime

    model_config = {"from_attributes": True}
