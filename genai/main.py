"""
Member 1 module: AI Interviewer & GenAI
Smart Interview Evaluation Platform - Review 1 deliverable

Run with:
    uvicorn main:app --reload

Then open http://127.0.0.1:8000/docs to demo via Swagger UI.
"""

from fastapi import FastAPI, UploadFile, File, Form, HTTPException

from resume_parser import extract_text_from_resume
from llm_service import analyze_resume, generate_questions
from schemas import InterviewPrepResult

app = FastAPI(
    title="Smart Interview Evaluation Platform - AI Interviewer Module",
    description="Member 1: LLM connection, question generation, resume analysis",
    version="0.1.0",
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
