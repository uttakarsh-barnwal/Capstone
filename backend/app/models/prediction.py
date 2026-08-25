"""
app/models/prediction.py
────────────────────────
Prediction ORM model.
Stores every ML prediction result with the input features used,
so predictions are auditable and reproducible.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.session import Session
    from app.models.user import User


class Prediction(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Stores the result of an ML prediction.

    ``features_used`` persists the exact input features so the
    prediction is reproducible and auditable.
    ``model_version`` enables tracking which model version produced
    this prediction — important for comparing improvements over time.
    """

    __tablename__ = "predictions"

    session_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    prediction_type: Mapped[str] = mapped_column(
        String(100), nullable=False, default="engagement"
    )
    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    label: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    recommendation: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    # The raw feature dict used as model input — enables reproducibility
    features_used: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    model_version: Mapped[str] = mapped_column(String(50), default="1.0.0", nullable=False)

    # ── Relationships ─────────────────────────────────────────────────────────
    session: Mapped["Session"] = relationship("Session", back_populates="predictions")
    user: Mapped["User"] = relationship("User", back_populates="predictions")

    def __repr__(self) -> str:
        return (
            f"<Prediction id={self.id} type={self.prediction_type} "
            f"score={self.score} label={self.label}>"
        )
