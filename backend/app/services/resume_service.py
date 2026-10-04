"""
app/services/resume_service.py
──────────────────────────────
Resume upload and retrieval service.
Handles file validation, storage, and metadata persistence.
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
from app.models.resume import Resume

settings = get_settings()


class ResumeService:

    def _get_upload_dir(self, user_id: uuid.UUID) -> Path:
        """Return (and create) a user-specific upload directory."""
        upload_path = Path(settings.upload_dir) / str(user_id)
        upload_path.mkdir(parents=True, exist_ok=True)
        return upload_path

    def _validate_file(self, file: UploadFile) -> str:
        """Validate file type and return MIME type string."""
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
    ) -> Resume:
        """Validate, save, and record a resume upload."""
        mime_type = self._validate_file(file)
        upload_dir = self._get_upload_dir(user_id)

        safe_filename = Path(file.filename or "resume.pdf").name
        suffix = Path(safe_filename).suffix.lower()
        if suffix.lstrip(".") not in settings.allowed_extensions_set:
            raise FileUploadError(f"File type '{suffix}' is not allowed.")

        file_id = uuid.uuid4()
        storage_filename = f"{file_id}{suffix}"
        storage_path = upload_dir / storage_filename

        # Stream-read in chunks to prevent Out-Of-Memory (OOM) Denial of Service attacks
        chunk_size = 1024 * 1024  # 1MB chunks
        total_bytes = 0
        chunks = []
        while True:
            chunk = await file.read(chunk_size)
            if not chunk:
                break
            total_bytes += len(chunk)
            if total_bytes > settings.max_upload_size_bytes:
                raise FileUploadError(
                    f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB."
                )
            chunks.append(chunk)

        if total_bytes == 0:
            raise FileUploadError("Uploaded file is empty.")

        content = b"".join(chunks)
        storage_path.write_bytes(content)

        relative_path = str(Path(str(user_id)) / storage_filename)
        resume = Resume(
            id=file_id,
            user_id=user_id,
            original_filename=safe_filename,
            storage_path=relative_path,
            mime_type=mime_type,
            file_size_bytes=total_bytes,
        )
        db.add(resume)
        await db.flush()
        await db.refresh(resume)
        return resume


    async def get_by_id(
        self,
        db: AsyncSession,
        resume_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> Resume:
        result = await db.execute(
            select(Resume).where(Resume.id == resume_id)
        )
        resume = result.scalar_one_or_none()
        if resume is None:
            raise NotFoundError("Resume")
        if resume.user_id != user_id:
            raise AuthorizationError("You do not have access to this resume.")
        return resume

    async def list_for_user(
        self,
        db: AsyncSession,
        user_id: uuid.UUID,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Resume]:
        result = await db.execute(
            select(Resume)
            .where(Resume.user_id == user_id)
            .order_by(Resume.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

resume_service = ResumeService()
