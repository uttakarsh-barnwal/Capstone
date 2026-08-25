"""
app/models/interaction.py
──────────────────────────
Interaction ORM model.
Represents every meaningful user ↔ Nova AI exchange.
Supports multiple input modalities — not all fields are required.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.session import Session
    from app.models.user import User


class InputType(str):
    """Allowed modality types for an interaction."""
    TEXT = "text"
    VOICE = "voice"
    DOCUMENT = "document"
    IMAGE = "image"
    SCREEN = "screen"
    WEBCAM = "webcam"

    ALL = {"text", "voice", "document", "image", "screen", "webcam"}


class Interaction(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Represents a single user interaction with Nova AI.

    An interaction can come from any supported modality.
    The ``response`` field stores Nova AI's reply.
    ``metadata_`` is a flexible JSON column for modality-specific data
    (e.g., transcription confidence for voice, bounding boxes for image, etc.)
    """

    __tablename__ = "interactions"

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
    input_type: Mapped[str] = mapped_column(
        String(50), nullable=False, default="text"
    )
    # The actual text content of the user's input (may be transcribed from audio)
    input_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Which module submitted this interaction (frontend, voice_module, doc_module, etc.)
    source: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    # Nova AI's generated response
    response: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Modality-specific metadata (confidence scores, file refs, etc.)
    metadata_: Mapped[Optional[dict]] = mapped_column(
        "metadata", JSON, nullable=True, default=None
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    session: Mapped["Session"] = relationship("Session", back_populates="interactions")
    user: Mapped["User"] = relationship("User", back_populates="interactions")

    def __repr__(self) -> str:
        return (
            f"<Interaction id={self.id} type={self.input_type} "
            f"session={self.session_id}>"
        )
