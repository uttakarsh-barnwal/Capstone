"""
app/services/session_service.py
─────────────────────────────────
Session CRUD service.
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, NotFoundError
from app.models.session import Session
from app.schemas.session import SessionCreateRequest, SessionUpdateRequest


class SessionService:

    async def create(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        data: SessionCreateRequest,
    ) -> Session:
        started_at = data.started_at or datetime.now(tz=timezone.utc)
        session = Session(
            user_id=user_id,
            session_type=data.session_type,
            started_at=started_at,
            metadata_=data.metadata,
        )
        db.add(session)
        await db.flush()
        await db.refresh(session)
        return session

    async def get_by_id(
        self,
        db: AsyncSession,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> Session:
        result = await db.execute(
            select(Session).where(Session.id == session_id)
        )
        session = result.scalar_one_or_none()
        if session is None:
            raise NotFoundError("Session")
        if session.user_id != user_id:
            raise AuthorizationError("You do not have access to this session.")
        return session

    async def list_for_user(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Session]:
        result = await db.execute(
            select(Session)
            .where(Session.user_id == user_id)
            .order_by(Session.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    async def update(
        self,
        db: AsyncSession,
        session_id: uuid.UUID,
        user_id: uuid.UUID,
        data: SessionUpdateRequest,
    ) -> Session:
        session = await self.get_by_id(db, session_id, user_id)
        if data.ended_at is not None:
            session.ended_at = data.ended_at
        if data.session_type is not None:
            session.session_type = data.session_type
        if data.metadata is not None:
            session.metadata_ = data.metadata
        await db.flush()
        await db.refresh(session)
        return session


session_service = SessionService()
