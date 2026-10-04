"""
app/api/routes/evaluation.py
────────────────────────────
Strengthened API routes for interview evaluations and comprehensive analytics.
"""
from __future__ import annotations

import logging
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, status

from app.services.interview_service import interview_session_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])


@router.get("/{interview_id}", status_code=status.HTTP_200_OK)
async def get_evaluation(interview_id: str) -> Dict[str, Any]:
    """
    Get full evaluation report for an interview session,
    including detailed technical, communication, behavioral, and computer-vision multimodal metrics.
    """
    try:
        report = interview_session_manager.get_evaluation(interview_id)
        return report
    except Exception as exc:
        logger.error("Failed to generate evaluation report: %s", exc)
        raise HTTPException(status_code=500, detail=f"Evaluation retrieval failed: {exc}")
