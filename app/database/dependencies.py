"""
app/database/dependencies.py
─────────────────────────────
FastAPI dependencies for database access and authentication.
Inject these via Depends() in route functions.
"""
from __future__ import annotations

from typing import AsyncGenerator
import uuid

from fastapi import Depends, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError
from app.core.security import decode_access_token
from app.database.connection import AsyncSessionLocal

# ─── OAuth2 scheme ────────────────────────────────────────────────────────────

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")


# ─── Database session ─────────────────────────────────────────────────────────

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Yield an async database session per request.
    Automatically commits on success, rolls back on error.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# ─── Current user ─────────────────────────────────────────────────────────────

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
):
    """
    Decode JWT and return the authenticated User ORM object.
    Raises AuthenticationError if the token is invalid or the user doesn't exist.
    """
    # Import here to avoid circular imports
    from app.models.user import User

    user_id = decode_access_token(token)
    if user_id is None:
        raise AuthenticationError("Invalid or expired token")

    try:
        uid = uuid.UUID(user_id)
    except ValueError:
        raise AuthenticationError("Invalid token subject")

    result = await db.execute(select(User).where(User.id == uid))
    user = result.scalar_one_or_none()

    if user is None:
        raise AuthenticationError("User not found")

    return user
