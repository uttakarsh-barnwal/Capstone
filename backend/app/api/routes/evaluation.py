"""
app/api/routes/evaluation.py
────────────────────────────
API routes for fetching interview evaluations and analytics.
"""
from fastapi import APIRouter, Depends, HTTPException, status
import uuid

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])

@router.get("/{interview_id}")
async def get_evaluation(interview_id: uuid.UUID):
    """Get the full evaluation report for a completed interview."""
    # Placeholder implementation
    return {
        "interview_id": interview_id,
        "overall_score": 87.5,
        "feedback": "Strong technical skills, good communication. Maintain better eye contact.",
        "detailed_scores": {
            "technical": 90.0,
            "communication": 85.0,
            "behavioral": 80.0
        }
    }
