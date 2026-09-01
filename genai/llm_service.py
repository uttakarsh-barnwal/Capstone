"""
LLM service: wraps calls to the OpenAI API for two tasks:
  1. Structured resume analysis
  2. Interview question generation

Both functions ask the model to return JSON, which is then validated
against our Pydantic schemas (schemas.py). This guarantees the output
is always safe to hand off to Member 4's backend/DB layer.
"""

import json
import os
from openai import OpenAI
from dotenv import load_dotenv

from schemas import ResumeAnalysis, QuestionSet, Question

load_dotenv()

# Groq uses an OpenAI-compatible API, so we just point the client at
# Groq's base URL and use a Groq model name. Get a free key at
# https://console.groq.com/keys
client = OpenAI(
    api_key=os.getenv("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1",
)
MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def _call_llm_json(system_prompt: str, user_prompt: str) -> dict:
    """Call the LLM and force a JSON response. Raises on malformed output."""
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.4,
    )
    raw_text = response.choices[0].message.content
    return json.loads(raw_text)


def analyze_resume(resume_text: str, job_role: str) -> ResumeAnalysis:
    """
    Send resume text to the LLM and get back a structured ResumeAnalysis.
    """
    system_prompt = (
        "You are an expert technical recruiter. Extract structured information "
        "from the candidate's resume text. Respond ONLY with a JSON object matching "
        "this schema: {"
        '"candidate_name": string, '
        '"skills": [string], '
        '"years_of_experience": number, '
        '"key_projects": [string], '
        '"education": string, '
        '"role_fit_summary": string (2-3 sentences on fit for the target role)'
        "}"
    )
    user_prompt = (
        f"Target job role: {job_role}\n\n"
        f"Resume text:\n{resume_text[:6000]}"  # cap length to control token usage
    )

    data = _call_llm_json(system_prompt, user_prompt)
    return ResumeAnalysis(**data)


def generate_questions(job_role: str, resume_analysis: ResumeAnalysis, num_questions: int = 6) -> QuestionSet:
    """
    Generate a mix of HR and technical interview questions tailored to the
    job role and the candidate's resume analysis.
    """
    system_prompt = (
        "You are an experienced interview panelist. Generate a well-balanced set "
        "of interview questions. Respond ONLY with a JSON object matching this schema: "
        '{"questions": [{"question_text": string, "category": "HR"|"Technical"|"Behavioral", '
        '"difficulty": "Easy"|"Medium"|"Hard"}]}'
    )
    user_prompt = (
        f"Target job role: {job_role}\n"
        f"Candidate skills: {', '.join(resume_analysis.skills) or 'Not specified'}\n"
        f"Candidate experience: {resume_analysis.years_of_experience} years\n"
        f"Candidate projects: {', '.join(resume_analysis.key_projects) or 'Not specified'}\n\n"
        f"Generate exactly {num_questions} questions: a mix of HR, Technical, and Behavioral, "
        "with varying difficulty, tailored to this specific candidate and role."
    )

    data = _call_llm_json(system_prompt, user_prompt)
    questions = [Question(**q) for q in data.get("questions", [])]
    return QuestionSet(job_role=job_role, questions=questions)
