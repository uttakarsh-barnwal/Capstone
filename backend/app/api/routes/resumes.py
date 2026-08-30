"""
app/api/routes/resumes.py
─────────────────────────
Resume upload and retrieval endpoints.
"""
from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.resume import ResumeResponse
from app.services.resume_service import resume_service
from pydantic import BaseModel

router = APIRouter(prefix="/resumes", tags=["Resumes"])

class ResumeUploadResponse(BaseModel):
    resume_id: uuid.UUID
    original_filename: str

@router.post(
    "/upload",
    response_model=ResumeUploadResponse,
    status_code=201,
    summary="Upload a resume",
)
async def upload_resume(
    file: UploadFile = File(..., description="The resume file to upload."),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume = await resume_service.upload(db, file, current_user.id)
    return ResumeUploadResponse(
        resume_id=resume.id,
        original_filename=resume.original_filename,
    )


@router.get(
    "",
    response_model=List[ResumeResponse],
    summary="List uploaded resumes",
)
async def list_resumes(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await resume_service.list_for_user(db, current_user.id, limit, offset)


@router.get(
    "/{resume_id}",
    response_model=ResumeResponse,
    summary="Get a specific resume",
)
async def get_resume(
    resume_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await resume_service.get_by_id(db, resume_id, current_user.id)
