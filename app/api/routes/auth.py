"""
app/api/routes/auth.py
──────────────────────
Authentication endpoints: register and login.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import get_db
from app.schemas.user import UserRegisterRequest, UserResponse
from app.services.auth_service import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=201,
    summary="Register a new user",
    description="Creates a new Nova AI account. Passwords are hashed with bcrypt.",
)
async def register(
    data: UserRegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    user = await auth_service.register(db, data)
    return user


@router.post(
    "/login",
    summary="Login and get JWT token",
    description=(
        "Accepts form data (OAuth2 compatible). "
        "Returns a Bearer JWT token valid for the configured expiry period."
    ),
)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    user, token = await auth_service.authenticate(
        db=db,
        email=form_data.username,  # OAuth2 form uses 'username' field
        password=form_data.password,
    )
    return {
        "access_token": token,
        "token_type": "bearer",
        "user_id": str(user.id),
        "name": user.name,
    }
