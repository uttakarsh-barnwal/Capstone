"""
app/api/routes/users.py
────────────────────────
User management endpoints.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.database.dependencies import get_current_user
from app.models.user import User
from app.schemas.user import UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current user profile",
    description="Returns the authenticated user's profile.",
)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user
