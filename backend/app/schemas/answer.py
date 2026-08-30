from pydantic import BaseModel, ConfigDict
import uuid
from typing import Optional
from datetime import datetime

class AnswerBase(BaseModel):
    answer_text: str

class AnswerCreate(AnswerBase):
    pass

class AnswerResponse(AnswerBase):
    id: uuid.UUID
    question_id: uuid.UUID
    audio_storage_path: Optional[str]
    grammar_score: Optional[float]
    relevance_score: Optional[float]
    feedback: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
