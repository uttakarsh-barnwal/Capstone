"""
app/models/interview.py
───────────────────────
Interview ORM model.
Represents an interview session for a candidate.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.resume import Resume
    from app.models.question import Question


class Interview(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Represents an active or completed interview session."""

    __tablename__ = "interviews"

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    resume_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID(),
        ForeignKey("resumes.id", ondelete="SET NULL"),
        nullable=True,
    )
    
    status: Mapped[str] = mapped_column(String(50), default="in_progress", nullable=False)
    
    # Overall scores populated at the end of the interview
    overall_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    technical_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    communication_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # ── Relationships ─────────────────────────────────────────────────────────
    user: Mapped["User"] = relationship("User", back_populates="interviews")
    resume: Mapped[Optional["Resume"]] = relationship("Resume", back_populates="interviews")
    questions: Mapped[list["Question"]] = relationship(
        "Question", back_populates="interview", cascade="all, delete-orphan", order_by="Question.created_at"
    )

    def __repr__(self) -> str:
        return f"<Interview id={self.id} status={self.status}>"
