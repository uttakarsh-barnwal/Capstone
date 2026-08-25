"""
app/api/routes/interactions.py
────────────────────────────────
Interaction endpoints.
Each call represents one user ↔ Nova exchange.
"""
from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, NotFoundError
from app.database.dependencies import get_current_user, get_db
from app.models.interaction import Interaction
from app.models.user import User
from app.schemas.interaction import InteractionCreateRequest, InteractionResponse
from app.services.session_service import session_service

router = APIRouter(prefix="/interactions", tags=["Interactions"])


@router.post(
    "",
    response_model=InteractionResponse,
    status_code=201,
    summary="Log an interaction",
    description=(
        "Record a user ↔ Nova AI interaction. "
        "Supports text, voice, document, image, screen, and webcam modalities. "
        "The 'response' field can be set by the AI/LLM module after inference."
    ),
)
async def create_interaction(
    data: InteractionCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Verify the session exists and belongs to this user
    await session_service.get_by_id(db, data.session_id, current_user.id)

    interaction = Interaction(
        session_id=data.session_id,
        user_id=current_user.id,
        input_type=data.input_type,
        input_text=data.input_text,
        source=data.source,
        response=data.response,
        metadata_=data.metadata,
    )
    db.add(interaction)
    await db.flush()
    await db.refresh(interaction)
    return interaction


@router.get(
    "",
    response_model=List[InteractionResponse],
    summary="List interactions",
    description="Returns interactions for the authenticated user, optionally filtered by session.",
)
async def list_interactions(
    session_id: Optional[uuid.UUID] = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        select(Interaction)
        .where(Interaction.user_id == current_user.id)
        .order_by(Interaction.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    if session_id is not None:
        query = query.where(Interaction.session_id == session_id)

    result = await db.execute(query)
    return list(result.scalars().all())
