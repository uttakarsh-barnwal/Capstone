"""
app/schemas/interaction.py
──────────────────────────
Pydantic schemas for the interaction API.
Supports all planned input modalities — only input_type and session_id
are required. All other fields are optional for flexibility.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, Field

InputTypeLiteral = Literal["text", "voice", "document", "image", "screen", "webcam"]


# ─── Request Schemas ──────────────────────────────────────────────────────────

class InteractionCreateRequest(BaseModel):
    session_id: uuid.UUID = Field(..., description="The session this interaction belongs to.")
    input_type: InputTypeLiteral = Field(
        default="text",
        description="Modality of the user input.",
    )
    input_text: Optional[str] = Field(
        default=None,
        max_length=50_000,
        description="Text content of the input (or transcription for voice).",
    )
    source: Optional[str] = Field(
        default=None,
        max_length=100,
        examples=["frontend", "voice_module", "document_module"],
        description="Which client module submitted this interaction.",
    )
    response: Optional[str] = Field(
        default=None,
        max_length=100_000,
        description="Nova AI's response (can be set by the AI/LLM team module).",
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Modality-specific metadata (confidence, file refs, etc.).",
    )


# ─── Response Schemas ─────────────────────────────────────────────────────────

class InteractionResponse(BaseModel):
    id: uuid.UUID
    session_id: uuid.UUID
    user_id: uuid.UUID
    input_type: str
    input_text: Optional[str]
    source: Optional[str]
    response: Optional[str]
    metadata: Optional[Dict[str, Any]] = Field(None, alias="metadata_")
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}
