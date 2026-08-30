from pydantic import BaseModel, ConfigDict
import uuid
from typing import Optional
from datetime import datetime

class ResumeBase(BaseModel):
    original_filename: str

class ResumeCreate(ResumeBase):
    pass

class ResumeResponse(ResumeBase):
    id: uuid.UUID
    user_id: uuid.UUID
    storage_path: str
    mime_type: Optional[str]
    file_size_bytes: Optional[int]
    extracted_text: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
