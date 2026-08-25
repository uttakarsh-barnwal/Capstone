"""
app/api/routes/predictions.py
───────────────────────────────
ML prediction endpoints.
Calls the ML service and persists results to PostgreSQL.
"""
from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database.dependencies import get_current_user, get_db
from app.models.prediction import Prediction
from app.models.user import User
from app.schemas.prediction import PredictionRequest, PredictionResponse
from app.services.ml_service import ml_service
from app.services.session_service import session_service

router = APIRouter(prefix="/predictions", tags=["Predictions"])
settings = get_settings()


@router.post(
    "",
    response_model=PredictionResponse,
    status_code=201,
    summary="Run ML prediction",
    description=(
        "Runs the Nova AI ML pipeline on the provided features. "
        "Results are persisted to the database and returned immediately. "
        "**Note:** These are baseline prototype models; outputs should be interpreted "
        "as indicative, not scientifically precise."
    ),
)
async def create_prediction(
    data: PredictionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Verify session ownership
    await session_service.get_by_id(db, data.session_id, current_user.id)

    # Run the ML pipeline
    result = ml_service.predict(
        features=data.features,
        prediction_type=data.prediction_type,
    )

    # Persist prediction to DB
    prediction = Prediction(
        session_id=data.session_id,
        user_id=current_user.id,
        prediction_type=data.prediction_type,
        score=result.score,
        label=result.label,
        confidence=result.confidence,
        recommendation=result.recommendation,
        features_used=data.features,
        model_version=settings.model_version,
    )
    db.add(prediction)
    await db.flush()
    await db.refresh(prediction)

    return PredictionResponse(
        prediction_id=prediction.id,
        session_id=prediction.session_id,
        prediction_type=prediction.prediction_type,
        score=prediction.score,
        label=prediction.label,
        confidence=prediction.confidence,
        recommendation=prediction.recommendation,
        model_version=prediction.model_version,
        created_at=prediction.created_at,
    )


@router.get(
    "",
    response_model=List[PredictionResponse],
    summary="List predictions",
    description="Returns predictions for the authenticated user, newest first.",
)
async def list_predictions(
    session_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        select(Prediction)
        .where(Prediction.user_id == current_user.id)
        .order_by(Prediction.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    if session_id is not None:
        query = query.where(Prediction.session_id == session_id)

    result = await db.execute(query)
    predictions = list(result.scalars().all())

    return [
        PredictionResponse(
            prediction_id=p.id,
            session_id=p.session_id,
            prediction_type=p.prediction_type,
            score=p.score,
            label=p.label,
            confidence=p.confidence,
            recommendation=p.recommendation,
            model_version=p.model_version,
            created_at=p.created_at,
        )
        for p in predictions
    ]
