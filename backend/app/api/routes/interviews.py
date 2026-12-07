"""
app/api/routes/interviews.py
────────────────────────────
Strengthened API routes for the Smart Interview Platform.

Features:
  - Resume-to-interview preparation pipeline (PDF/DOCX parsing + GenAI role analysis + question generation)
  - Interview session lifecycle (start, questions, dynamic answers)
  - Deep answer evaluation with Groq/LLM and heuristic fallbacks
  - Adaptive follow-up question generation
  - Multimodal telemetry ingestion (eye contact, head pose, attentiveness)
  - Overall score calculation and hiring decision generation
"""
from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, File, Form, Header, HTTPException, Query, UploadFile, status
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.services import cv_service, speech_service
from app.services.genai_service import extract_resume_text, genai_service
from app.services.interview_service import interview_session_manager
from app.services.speech_service import SpeechServiceError, content_type_to_suffix

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/interviews", tags=["Interviews"])


# ─── Pydantic Request / Response Schemas ───────────────────────────────────────

class StartInterviewRequest(BaseModel):
    job_role: str = Field(default="Backend Developer", max_length=200)
    candidate_name: str = Field(default="Candidate", max_length=200)
    resume_id: Optional[uuid.UUID] = None
    resume_analysis: Optional[Dict[str, Any]] = None
    questions: Optional[List[Dict[str, Any]]] = None


class SubmitAnswerRequest(BaseModel):
    answer_text: str = Field(..., min_length=1, max_length=15000, description="Candidate response text")
    audio_storage_path: Optional[str] = Field(None, max_length=512)
    multimodal_snapshot: Optional[Dict[str, Any]] = None


class MultimodalTelemetryRequest(BaseModel):
    eye_contact_ratio: Optional[float] = Field(default=85.0, ge=0.0, le=100.0)
    attentiveness_score: Optional[float] = Field(default=88.0, ge=0.0, le=100.0)
    head_pose_stability: Optional[float] = Field(default=90.0, ge=0.0, le=100.0)
    speaking_pace_wpm: Optional[float] = Field(default=135.0, ge=0.0, le=500.0)
    filler_words_count: Optional[int] = Field(default=2, ge=0, le=1000)
    tab_switches_count: Optional[int] = Field(default=0, ge=0, le=1000)
    gaze_anomalies_count: Optional[int] = Field(default=0, ge=0, le=1000)
    multiple_faces_detected: Optional[int] = Field(default=0, ge=0, le=1000)


class LiveEvaluateRequest(BaseModel):
    question_text: str = Field(..., min_length=1, max_length=2000)
    question_category: str = Field(default="Technical", max_length=50)
    candidate_answer: str = Field(..., min_length=1, max_length=15000)
    job_role: str = Field(default="Software Engineer", max_length=200)
    generate_follow_up: bool = True


# ─── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/prepare-from-resume", status_code=status.HTTP_200_OK)
async def prepare_from_resume(
    job_role: str = Form("Full Stack Developer", max_length=200, description="Target job role"),
    resume_file: UploadFile = File(..., description="PDF or DOCX resume"),
    num_questions: int = Form(5, ge=2, le=12, description="Number of questions to generate"),
    x_groq_api_key: Optional[str] = Header(None, alias="X-Groq-Api-Key"),
):
    """
    Extracts text from uploaded resume, performs structured AI role-fit analysis,
    and generates tailored interview questions across HR, Technical, and Behavioral tracks.
    """
    MAX_RESUME_BYTES = 10 * 1024 * 1024  # 10MB limit
    chunk_size = 1024 * 1024
    total_bytes = 0
    chunks = []
    while True:
        chunk = await resume_file.read(chunk_size)
        if not chunk:
            break
        total_bytes += len(chunk)
        if total_bytes > MAX_RESUME_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Resume file exceeds maximum allowed size of 10MB."
            )
        chunks.append(chunk)

    if total_bytes == 0:
        raise HTTPException(status_code=400, detail="Uploaded resume file is empty.")

    file_bytes = b"".join(chunks)


    try:
        resume_text = extract_resume_text(file_bytes, resume_file.filename or "resume.pdf")
    except Exception as exc:
        logger.error("Resume extraction failed: %s", exc)
        raise HTTPException(status_code=400, detail=f"Failed to extract resume text: {exc}")

    if not resume_text or len(resume_text.strip()) < 10:
        raise HTTPException(status_code=422, detail="Could not extract readable text from the resume.")

    try:
        analysis = genai_service.analyze_resume(resume_text, job_role, api_key=x_groq_api_key)
        questions = genai_service.generate_questions(job_role, analysis, num_questions, api_key=x_groq_api_key)
    except Exception as exc:
        logger.error("GenAI interview preparation failed: %s", exc)
        raise HTTPException(status_code=502, detail=f"AI generation failed: {exc}")

    return {
        "job_role": job_role,
        "resume_analysis": analysis,
        "questions": questions,
        "extracted_text_preview": resume_text[:300] + "...",
    }


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_interview(request: StartInterviewRequest):
    """Start an interview session initialized with role and questions."""
    session = interview_session_manager.create_session(
        job_role=request.job_role,
        candidate_name=request.candidate_name,
        resume_id=request.resume_id,
        resume_analysis=request.resume_analysis,
        questions=request.questions,
    )
    return session


@router.get("/", status_code=status.HTTP_200_OK)
async def list_interviews():
    """List all interview sessions."""
    return interview_session_manager.list_sessions()


@router.get("/capabilities", status_code=status.HTTP_200_OK)
async def get_capabilities():
    """Report optional server-side AI/ML capabilities available on this backend."""
    speech_available = speech_service.is_available()
    if speech_available and not speech_service.is_model_ready():
        speech_service.ensure_warmup_started()
    return {
        "cv_frame_analysis": cv_service.is_available(),
        "speech_transcription": speech_available,
        "speech_model_ready": speech_service.is_model_ready(),
    }


@router.get("/{interview_id}", status_code=status.HTTP_200_OK)
async def get_interview(interview_id: str):
    """Get status and details of an interview session."""
    session = interview_session_manager.get_session(interview_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    return session


@router.get("/{interview_id}/questions", status_code=status.HTTP_200_OK)
async def get_interview_questions(interview_id: str):
    """Retrieve questions assigned to this interview session."""
    session = interview_session_manager.get_session(interview_id)
    if not session:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    return session.get("questions", [])


@router.post("/{interview_id}/questions/{question_id}/answers", status_code=status.HTTP_200_OK)
async def submit_answer(
    interview_id: str,
    question_id: str,
    payload: SubmitAnswerRequest,
    x_groq_api_key: Optional[str] = Header(None, alias="X-Groq-Api-Key"),
):
    """
    Submit a candidate's answer for evaluation.
    Evaluates relevance, technical accuracy, communication clarity, and returns an adaptive follow-up.
    """
    if not payload.answer_text.strip():
        raise HTTPException(status_code=400, detail="Answer text cannot be empty.")

    try:
        result = interview_session_manager.submit_answer(
            session_id=interview_id,
            question_id=question_id,
            candidate_answer=payload.answer_text,
            api_key=x_groq_api_key,
            audio_path=payload.audio_storage_path,
            multimodal_data=payload.multimodal_snapshot,
        )
        return result
    except Exception as exc:
        logger.error("Answer submission failed: %s", exc)
        raise HTTPException(status_code=500, detail=f"Answer processing failed: {exc}")


@router.post("/{interview_id}/questions/{question_id}/answers/audio", status_code=status.HTTP_200_OK)
async def submit_answer_audio(
    interview_id: str,
    question_id: str,
    audio: UploadFile = File(..., description="Recorded candidate audio (webm, wav, mp3, m4a)"),
    x_groq_api_key: Optional[str] = Header(None, alias="X-Groq-Api-Key"),
):
    """
    Transcribe recorded candidate audio with Whisper, compute speech delivery metrics,
    and score the resulting transcript via the existing answer evaluation pipeline.
    """
    session = interview_session_manager.get_session(interview_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    if not speech_service.is_available():
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "detail": "Server-side speech transcription is unavailable.",
                "speech_available": False,
            },
        )

    suffix = content_type_to_suffix(audio.content_type)
    if suffix is None:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported audio content type: {audio.content_type}.",
        )

    MAX_AUDIO_BYTES = 15 * 1024 * 1024  # 15 MB
    chunk_size = 256 * 1024
    total_bytes = 0
    chunks = []
    while True:
        chunk = await audio.read(chunk_size)
        if not chunk:
            break
        total_bytes += len(chunk)
        if total_bytes > MAX_AUDIO_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Audio payload exceeds maximum allowed size of 15 MB.",
            )
        chunks.append(chunk)

    audio_bytes = b"".join(chunks)
    if not audio_bytes:
        raise HTTPException(status_code=422, detail="Empty audio payload.")

    try:
        speech_result = await run_in_threadpool(speech_service.process_audio, audio_bytes, suffix)
    except SpeechServiceError as exc:
        if exc.code in {"unavailable", "model_load_error"}:
            return JSONResponse(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                content={"detail": exc.message, "speech_available": False},
            )
        raise HTTPException(status_code=422, detail=exc.message)

    transcript = str(speech_result.get("transcript", "")).strip()
    if len(transcript.split()) < 2:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={"detail": "No speech detected", "code": "no_speech"},
        )

    try:
        answer_record = interview_session_manager.submit_answer(
            session_id=interview_id,
            question_id=question_id,
            candidate_answer=transcript,
            api_key=x_groq_api_key,
            speech_metrics=speech_result["speech_metrics"],
        )
        return {
            **answer_record,
            "transcript": transcript,
            "speech_metrics": speech_result["speech_metrics"],
        }
    except Exception as exc:
        logger.error("Audio answer evaluation failed: %s", exc)
        raise HTTPException(status_code=500, detail=f"Answer processing failed: {exc}")


@router.post("/{interview_id}/multimodal", status_code=status.HTTP_200_OK)
async def update_multimodal_telemetry(interview_id: str, telemetry: MultimodalTelemetryRequest):
    """
    Ingest visual attention (OpenCV/MediaPipe face mesh) and speech metrics.
    """
    updated = interview_session_manager.update_multimodal(
        interview_id,
        telemetry.model_dump(exclude_unset=True),
    )
    return {"status": "ok", "multimodal_telemetry": updated}


@router.post("/{interview_id}/multimodal/frame", status_code=status.HTTP_200_OK)
async def analyze_multimodal_frame(
    interview_id: str,
    frame: UploadFile = File(..., description="JPEG or PNG webcam frame"),
):
    """
    Analyze a single webcam frame server-side with MediaPipe Face Mesh
    and update session-level CV telemetry.
    """
    session = interview_session_manager.get_session(interview_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Interview session not found.")

    if not cv_service.is_available():
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "detail": "Server-side computer vision analysis is unavailable.",
                "cv_available": False,
            },
        )

    if frame.content_type not in {"image/jpeg", "image/png"}:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Unsupported frame content type. Expected image/jpeg or image/png.",
        )

    MAX_FRAME_BYTES = 300 * 1024  # 300 KB
    chunk_size = 64 * 1024
    total_bytes = 0
    chunks = []
    while True:
        chunk = await frame.read(chunk_size)
        if not chunk:
            break
        total_bytes += len(chunk)
        if total_bytes > MAX_FRAME_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Frame payload exceeds maximum allowed size of 300 KB.",
            )
        chunks.append(chunk)

    image_bytes = b"".join(chunks)
    if not image_bytes:
        raise HTTPException(status_code=422, detail="Empty frame payload.")

    try:
        result = await run_in_threadpool(cv_service.analyze_and_aggregate, interview_id, image_bytes)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError as exc:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": str(exc), "cv_available": False},
        )


@router.post("/{interview_id}/finish", status_code=status.HTTP_200_OK)
async def finish_interview(interview_id: str):
    """
    Mark interview completed, aggregate answer scores, and generate hiring recommendation.
    """
    try:
        session = interview_session_manager.finish_session(interview_id)
        cv_service.reset(interview_id)
        return session
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception as exc:
        logger.error("Failed to finish interview: %s", exc)
        raise HTTPException(status_code=500, detail=f"Interview finalization failed: {exc}")


@router.post("/evaluate-live", status_code=status.HTTP_200_OK)
async def evaluate_live_answer(
    payload: LiveEvaluateRequest,
    x_groq_api_key: Optional[str] = Header(None, alias="X-Groq-Api-Key"),
):
    """
    Instant standalone answer evaluation for practice sessions.
    """
    try:
        evaluation = genai_service.evaluate_answer(
            question_text=payload.question_text,
            question_category=payload.question_category,
            candidate_answer=payload.candidate_answer,
            job_role=payload.job_role,
            generate_follow_up=payload.generate_follow_up,
            api_key=x_groq_api_key,
        )
        return evaluation
    except Exception as exc:
        logger.error("Live evaluation error: %s", exc)
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {exc}")
