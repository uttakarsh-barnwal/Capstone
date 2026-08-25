"""
app/models/document.py
──────────────────────
Document ORM model.
Stores file metadata only — the actual file bytes live on the filesystem.
"""
from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import BigInteger, ForeignKey, String, Text
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, GUID, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User


class Document(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Stores metadata about a document uploaded to Nova AI.

    The file itself is stored on the filesystem (or cloud storage).
    ``storage_path`` is the relative path under the uploads directory.

    Hook points for future RAG/text-extraction integration:
    - ``extracted_text``: populated by the document processing module
    - ``embedding_id``: populated by the vector store / RAG module
    """

    __tablename__ = "documents"

    user_id: Mapped[uuid.UUID] = mapped_column(
        GUID(),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    original_filename: Mapped[str] = mapped_column(String(500), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(1000), nullable=False, unique=True)
    mime_type: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    file_size_bytes: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    # Hook: filled by document processing module (OCR / PDF parser / etc.)
    extracted_text: Mapped[Optional[str]] = mapped_column(
        "extracted_text", Text, nullable=True
    )
    # Hook: embedding ID in vector store (Pinecone, Chroma, etc.)
    embedding_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    # Extra metadata (page count, language, etc.)
    metadata_: Mapped[Optional[dict]] = mapped_column(
        "metadata", JSON, nullable=True, default=None
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    user: Mapped["User"] = relationship("User", back_populates="documents")

    def __repr__(self) -> str:
        return f"<Document id={self.id} name={self.original_filename}>"
