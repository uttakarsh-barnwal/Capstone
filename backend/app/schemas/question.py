from pydantic import BaseModel, ConfigDict
import uuid
from datetime import datetime

class QuestionBase(BaseModel):
    question_text: str
    question_type: str

class QuestionCreate(QuestionBase):
    interview_id: uuid.UUID

class QuestionResponse(QuestionBase):
    id: uuid.UUID
    interview_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
