"""
app/schemas/session.py
──────────────────────
Pydantic schemas for session-related API requests and responses.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


VALID_SESSION_TYPES = {"study", "revision", "quiz", "document_review", "general"}


# ─── Request Schemas ──────────────────────────────────────────────────────────

class SessionCreateRequest(BaseModel):
    session_type: str = Field(
        default="general",
        examples=["study"],
        description=f"One of: {', '.join(sorted(VALID_SESSION_TYPES))}",
    )
    started_at: Optional[datetime] = Field(
        default=None,
        description="ISO 8601 timestamp. Defaults to server time if omitted.",
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        examples=[{"subject": "Mathematics", "topic": "Calculus"}],
    )


class SessionUpdateRequest(BaseModel):
    ended_at: Optional[datetime] = None
    session_type: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


# ─── Response Schemas ─────────────────────────────────────────────────────────

class SessionResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    session_type: str
    started_at: datetime
    ended_at: Optional[datetime]
    metadata: Optional[Dict[str, Any]] = Field(None, alias="metadata_")
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}
