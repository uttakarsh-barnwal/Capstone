"""
app/schemas/document.py
────────────────────────
Pydantic schemas for document upload and listing.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


# ─── Response Schemas ─────────────────────────────────────────────────────────

class DocumentResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    original_filename: str
    mime_type: Optional[str]
    file_size_bytes: Optional[int]
    # Hook: text extracted by document processing module
    extracted_text: Optional[str] = Field(
        None, description="Populated by the document processing pipeline."
    )
    # Hook: embedding ID for RAG
    embedding_id: Optional[str] = Field(
        None, description="Populated by the RAG / vector store module."
    )
    metadata: Optional[Dict[str, Any]] = Field(None, alias="metadata_")
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class DocumentUploadResponse(BaseModel):
    document_id: uuid.UUID
    original_filename: str
    message: str = "Document uploaded successfully"

    model_config = {"from_attributes": True}
