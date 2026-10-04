"""
Member 1 module: AI Interviewer & GenAI
Smart Interview Evaluation Platform

Run with:
    uvicorn main:app --reload

Then open http://127.0.0.1:8000/docs to demo via Swagger UI.
"""

from fastapi import FastAPI, UploadFile, File, Form, HTTPException

try:
    from resume_parser import extract_text_from_resume
    from llm_service import analyze_resume, generate_questions, evaluate_answer
    from schemas import InterviewPrepResult, AnswerEvaluationResult
except ImportError:
    from genai.resume_parser import extract_text_from_resume
    from genai.llm_service import analyze_resume, generate_questions, evaluate_answer
    from genai.schemas import InterviewPrepResult, AnswerEvaluationResult

app = FastAPI(
    title="Smart Interview Evaluation Platform - AI Interviewer Module",
    description="Member 1: LLM connection, question generation, resume analysis, answer evaluation",
    version="0.2.0",
)


@app.get("/")
def health_check():
    return {"status": "ok", "module": "AI Interviewer & GenAI"}


@app.post("/analyze-resume", response_model=InterviewPrepResult)
async def analyze_resume_endpoint(
    job_role: str = Form(..., description="Target job role, e.g. 'Backend Developer'"),
    resume_file: UploadFile = File(..., description="Candidate resume (PDF or DOCX)"),
    num_questions: int = Form(6, description="Number of interview questions to generate"),
):
    """
    Takes a job role + resume file, returns:
      1. Structured resume analysis (skills, experience, role fit)
      2. A tailored set of interview questions (HR + Technical + Behavioral)
    """
    file_bytes = await resume_file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        resume_text = extract_text_from_resume(file_bytes, resume_file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not resume_text:
        raise HTTPException(status_code=422, detail="Could not extract any text from the resume.")

    try:
        resume_analysis = analyze_resume(resume_text, job_role)
        question_set = generate_questions(job_role, resume_analysis, num_questions)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"LLM processing failed: {e}")

    return InterviewPrepResult(resume_analysis=resume_analysis, question_set=question_set)


@app.post("/evaluate-answer", response_model=AnswerEvaluationResult)
async def evaluate_answer_endpoint(
    question_text: str = Form(..., description="The interview question that was asked"),
    question_category: str = Form(..., description="HR, Technical, or Behavioral"),
    candidate_answer: str = Form(..., description="Transcribed text of the candidate's spoken answer"),
    job_role: str = Form(..., description="Target job role, for scoring context"),
    generate_follow_up: bool = Form(True, description="Whether to also generate an adaptive follow-up question"),
):
    """
    Evaluates a single candidate answer and optionally generates a
    follow-up question based on it.

    In the full pipeline, `candidate_answer` is the text produced by
    Member 2's Whisper speech-to-text step. This endpoint is already
    built to accept that text directly, so no changes are needed here
    once that integration is wired up — just pass the transcribed text
    in as `candidate_answer`.
    """
    if not candidate_answer.strip():
        raise HTTPException(status_code=400, detail="candidate_answer cannot be empty.")

    if question_category not in ("HR", "Technical", "Behavioral"):
        raise HTTPException(
            status_code=400,
            detail="question_category must be one of: HR, Technical, Behavioral",
        )

    try:
        result = evaluate_answer(
            question_text=question_text,
            question_category=question_category,
            candidate_answer=candidate_answer,
            job_role=job_role,
            generate_follow_up=generate_follow_up,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"LLM processing failed: {e}")

    return result
