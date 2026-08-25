"""
app/services/document_service.py
──────────────────────────────────
Document upload and retrieval service.
Handles file validation, storage, and metadata persistence.

Extension points for the AI/LLM team:
    - After upload, call document_service.trigger_extraction(document_id)
    - That hook invokes text extraction → embedding → RAG pipeline
"""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import AuthorizationError, FileUploadError, NotFoundError
from app.models.document import Document

settings = get_settings()


class DocumentService:

    def _get_upload_dir(self, user_id: uuid.UUID) -> Path:
        """Return (and create) a user-specific upload directory."""
        upload_path = Path(settings.upload_dir) / str(user_id)
        upload_path.mkdir(parents=True, exist_ok=True)
        return upload_path

    def _validate_file(self, file: UploadFile) -> str:
        """
        Validate file type and return MIME type string.

        Raises FileUploadError on invalid files.
        """
        if file.filename is None:
            raise FileUploadError("No filename provided.")

        suffix = Path(file.filename).suffix.lstrip(".").lower()
        if suffix not in settings.allowed_extensions_set:
            raise FileUploadError(
                f"File type '.{suffix}' is not allowed. "
                f"Supported types: {', '.join(sorted(settings.allowed_extensions_set))}"
            )

        return file.content_type or f"application/{suffix}"

    async def upload(
        self,
        db: AsyncSession,
        file: UploadFile,
        user_id: uuid.UUID,
        metadata: Optional[dict] = None,
    ) -> Document:
        """
        Validate, save, and record a document upload.

        Returns the Document ORM object with generated ID.
        """
        mime_type = self._validate_file(file)
        upload_dir = self._get_upload_dir(user_id)

        # Generate a unique filename to avoid collisions
        file_id = uuid.uuid4()
        suffix = Path(file.filename).suffix
        storage_filename = f"{file_id}{suffix}"
        storage_path = upload_dir / storage_filename

        # Read and check size
        content = await file.read()
        if len(content) > settings.max_upload_size_bytes:
            raise FileUploadError(
                f"File exceeds maximum size of {settings.max_upload_size_mb} MB."
            )
        if len(content) == 0:
            raise FileUploadError("Uploaded file is empty.")

        # Write to disk
        storage_path.write_bytes(content)

        # Persist metadata
        relative_path = str(Path(str(user_id)) / storage_filename)
        document = Document(
            id=file_id,
            user_id=user_id,
            original_filename=file.filename,
            storage_path=relative_path,
            mime_type=mime_type,
            file_size_bytes=len(content),
            metadata_=metadata,
        )
        db.add(document)
        await db.flush()
        await db.refresh(document)
        return document

    async def get_by_id(
        self,
        db: AsyncSession,
        document_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> Document:
        result = await db.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalar_one_or_none()
        if document is None:
            raise NotFoundError("Document")
        if document.user_id != user_id:
            raise AuthorizationError("You do not have access to this document.")
        return document

    async def list_for_user(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Document]:
        result = await db.execute(
            select(Document)
            .where(Document.user_id == user_id)
            .order_by(Document.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    # ── Extension Hook for AI/LLM Team ───────────────────────────────────────

    async def set_extracted_text(
        self,
        db: AsyncSession,
        document_id: uuid.UUID,
        text: str,
    ) -> None:
        """
        Called by the document processing module to store extracted text.
        This is the hook that connects to the RAG pipeline.
        """
        result = await db.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalar_one_or_none()
        if document:
            document.extracted_text = text
            await db.flush()

    async def set_embedding_id(
        self,
        db: AsyncSession,
        document_id: uuid.UUID,
        embedding_id: str,
    ) -> None:
        """
        Called by the vector store / RAG module to record the embedding reference.
        """
        result = await db.execute(
            select(Document).where(Document.id == document_id)
        )
        document = result.scalar_one_or_none()
        if document:
            document.embedding_id = embedding_id
            await db.flush()


document_service = DocumentService()
