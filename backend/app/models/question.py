"""
app/models/question.py
──────────────────────
Question ORM model.
Represents an AI-generated interview question.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.interview import Interview
    from app.models.answer import Answer


class Question(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Represents a question asked by the AI Interviewer."""

    __tablename__ = "questions"

    interview_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("interviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[str] = mapped_column(String(100), default="technical", nullable=False) # e.g. behavioral, technical, resume_based

    # ── Relationships ─────────────────────────────────────────────────────────
    interview: Mapped["Interview"] = relationship("Interview", back_populates="questions")
    answer: Mapped[Optional["Answer"]] = relationship(
        "Answer", back_populates="question", cascade="all, delete-orphan", uselist=False
    )

    def __repr__(self) -> str:
        return f"<Question id={self.id} type={self.question_type}>"
