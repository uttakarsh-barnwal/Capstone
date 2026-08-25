"""
app/api/routes/documents.py
─────────────────────────────
Document upload and retrieval endpoints.
"""
from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import get_current_user, get_db
from app.models.user import User
from app.schemas.document import DocumentResponse, DocumentUploadResponse
from app.services.document_service import document_service

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=201,
    summary="Upload a document",
    description=(
        "Upload a file (PDF, DOCX, TXT, image, audio). "
        "File metadata is stored in the database. "
        "The AI/LLM team can connect text extraction and RAG pipelines "
        "via the document_service.set_extracted_text() and set_embedding_id() hooks."
    ),
)
async def upload_document(
    file: UploadFile = File(..., description="The file to upload."),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = await document_service.upload(db, file, current_user.id)
    return DocumentUploadResponse(
        document_id=document.id,
        original_filename=document.original_filename,
    )


@router.get(
    "",
    response_model=List[DocumentResponse],
    summary="List uploaded documents",
    description="Returns all documents uploaded by the authenticated user.",
)
async def list_documents(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    documents = await document_service.list_for_user(db, current_user.id, limit, offset)
    return documents


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Get a specific document",
)
async def get_document(
    document_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = await document_service.get_by_id(db, document_id, current_user.id)
    return document
