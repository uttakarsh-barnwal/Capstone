from pydantic import BaseModel, ConfigDict
import uuid
from typing import Optional
from datetime import datetime

class InterviewBase(BaseModel):
    resume_id: Optional[uuid.UUID] = None

class InterviewCreate(InterviewBase):
    pass

class InterviewResponse(InterviewBase):
    id: uuid.UUID
    user_id: uuid.UUID
    status: str
    overall_score: Optional[float]
    technical_score: Optional[float]
    communication_score: Optional[float]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
