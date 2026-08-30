"""
app/models/answer.py
────────────────────
Answer ORM model.
Represents the candidate's answer and evaluation scores.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.question import Question


class Answer(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Represents a candidate's answer and its AI evaluation."""

    __tablename__ = "answers"

    question_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True, # One answer per question
        index=True,
    )
    
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)
    audio_storage_path: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True) # Optional link to recorded audio
    
    # Granular scores for this specific answer
    grammar_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    relevance_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    feedback: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # ── Relationships ─────────────────────────────────────────────────────────
    question: Mapped["Question"] = relationship("Question", back_populates="answer")

    def __repr__(self) -> str:
        return f"<Answer id={self.id} for question_id={self.question_id}>"
