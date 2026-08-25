"""
app/api/routes/sessions.py
────────────────────────────
Session management endpoints.
"""
from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.session import SessionCreateRequest, SessionResponse, SessionUpdateRequest
from app.services.session_service import session_service

router = APIRouter(prefix="/sessions", tags=["Sessions"])


@router.post(
    "",
    response_model=SessionResponse,
    status_code=201,
    summary="Start a new session",
)
async def create_session(
    data: SessionCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = await session_service.create(db, current_user.id, data)
    return session


@router.get(
    "",
    response_model=List[SessionResponse],
    summary="List user sessions",
    description="Returns the authenticated user's sessions, newest first.",
)
async def list_sessions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sessions = await session_service.list_for_user(db, current_user.id, limit, offset)
    return sessions


@router.get(
    "/{session_id}",
    response_model=SessionResponse,
    summary="Get a specific session",
)
async def get_session(
    session_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = await session_service.get_by_id(db, session_id, current_user.id)
    return session


@router.patch(
    "/{session_id}",
    response_model=SessionResponse,
    summary="Update a session (e.g. set end time)",
)
async def update_session(
    session_id: uuid.UUID,
    data: SessionUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = await session_service.update(db, session_id, current_user.id, data)
    return session
