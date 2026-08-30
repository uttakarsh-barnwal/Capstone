"""
app/api/routes/interviews.py
────────────────────────────
API routes for Interview sessions.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
import uuid

from app.schemas.interview import InterviewCreate, InterviewResponse
from app.schemas.question import QuestionResponse
from app.schemas.answer import AnswerCreate, AnswerResponse

router = APIRouter(prefix="/interviews", tags=["Interviews"])

@router.post("/", response_model=InterviewResponse, status_code=status.HTTP_201_CREATED)
async def create_interview(interview: InterviewCreate):
    """Start a new interview session."""
    # Placeholder implementation
    return {
        "id": uuid.uuid4(),
        "user_id": uuid.uuid4(), # Mocked
        "resume_id": interview.resume_id,
        "status": "in_progress",
        "overall_score": None,
        "technical_score": None,
        "communication_score": None,
        "created_at": "2026-08-30T00:00:00Z",
        "updated_at": "2026-08-30T00:00:00Z"
    }

@router.get("/{interview_id}/questions", response_model=List[QuestionResponse])
async def get_questions(interview_id: uuid.UUID):
    """Get the list of questions for an interview."""
    # Placeholder for AI generated questions
    return [
        {
            "id": uuid.uuid4(),
            "interview_id": interview_id,
            "question_text": "Can you explain your experience with FastAPI?",
            "question_type": "technical",
            "created_at": "2026-08-30T00:00:00Z",
            "updated_at": "2026-08-30T00:00:00Z"
        }
    ]

@router.post("/{interview_id}/questions/{question_id}/answers", response_model=AnswerResponse)
async def submit_answer(interview_id: uuid.UUID, question_id: uuid.UUID, answer: AnswerCreate):
    """Submit an answer to a specific question."""
    # Placeholder implementation
    return {
        "id": uuid.uuid4(),
        "question_id": question_id,
        "answer_text": answer.answer_text,
        "audio_storage_path": None,
        "grammar_score": 85.0,
        "relevance_score": 90.0,
        "feedback": "Good answer, but could be more detailed.",
        "created_at": "2026-08-30T00:00:00Z",
        "updated_at": "2026-08-30T00:00:00Z"
    }

@router.post("/{interview_id}/finish", response_model=InterviewResponse)
async def finish_interview(interview_id: uuid.UUID):
    """Mark the interview as completed."""
    # Placeholder implementation
    return {
        "id": interview_id,
        "user_id": uuid.uuid4(),
        "resume_id": None,
        "status": "completed",
        "overall_score": 87.5,
        "technical_score": 90.0,
        "communication_score": 85.0,
        "created_at": "2026-08-30T00:00:00Z",
        "updated_at": "2026-08-30T00:00:00Z"
    }
