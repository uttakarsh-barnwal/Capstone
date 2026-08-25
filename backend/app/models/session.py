"""
app/models/session.py
─────────────────────
Session ORM model.
A session groups a set of interactions and predictions
that occurred during one user "sitting" with Nova AI.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.interaction import Interaction
    from app.models.prediction import Prediction
    from app.models.user import User

import enum


class SessionType(str, enum.Enum):
    STUDY = "study"
    REVISION = "revision"
    QUIZ = "quiz"
    DOCUMENT_REVIEW = "document_review"
    GENERAL = "general"


class Session(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Represents a single user session in Nova AI."""

    __tablename__ = "sessions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    ended_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    session_type: Mapped[str] = mapped_column(
        String(50), default=SessionType.GENERAL.value, nullable=False
    )
    # Free-form metadata for extensibility (e.g. topic, subject, tags)
    metadata_: Mapped[Optional[dict]] = mapped_column(
        "metadata", JSON, nullable=True, default=None
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    user: Mapped["User"] = relationship("User", back_populates="sessions")
    interactions: Mapped[List["Interaction"]] = relationship(
        "Interaction", back_populates="session", cascade="all, delete-orphan"
    )
    predictions: Mapped[List["Prediction"]] = relationship(
        "Prediction", back_populates="session", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Session id={self.id} user_id={self.user_id} type={self.session_type}>"
