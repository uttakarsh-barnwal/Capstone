"""
app/services/auth_service.py
─────────────────────────────
Authentication service — user registration and login logic.
Separated from the route handler so it's testable without HTTP overhead.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthenticationError, ConflictError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.schemas.user import UserRegisterRequest


class AuthService:

    async def register(
        self,
        db: AsyncSession,
        data: UserRegisterRequest,
    ) -> User:
        """
        Register a new user.

        Raises ConflictError if the email is already taken.
        """
        # Check for existing user
        result = await db.execute(select(User).where(User.email == data.email))
        existing = result.scalar_one_or_none()
        if existing is not None:
            raise ConflictError("An account with this email already exists.")

        user = User(
            name=data.name,
            email=data.email,
            password_hash=hash_password(data.password),
        )
        db.add(user)
        await db.flush()  # assigns UUID without committing yet
        await db.refresh(user)
        return user

    async def authenticate(
        self,
        db: AsyncSession,
        email: str,
        password: str,
    ) -> tuple[User, str]:
        """
        Verify credentials and return (user, access_token).

        Raises AuthenticationError on failure.
        """
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if user is None or not verify_password(password, user.password_hash):
            # Generic message to prevent user enumeration
            raise AuthenticationError("Invalid email or password.")

        if not user.is_active:
            raise AuthenticationError("This account has been deactivated.")

        token = create_access_token(subject=str(user.id))
        return user, token


auth_service = AuthService()
