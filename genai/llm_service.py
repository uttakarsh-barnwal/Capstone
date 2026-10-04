"""
LLM service: wraps calls to the Groq API (OpenAI-compatible) for:
  1. Structured resume analysis
  2. Interview question generation
  3. Answer evaluation + adaptive follow-up question generation (Review 2)

All functions ask the model to return JSON, which is then validated
against our Pydantic schemas (schemas.py). This guarantees the output
is always safe to hand off to Member 4's backend/DB layer.
"""

import json
import os
from openai import OpenAI
from dotenv import load_dotenv

try:
    from schemas import (
        ResumeAnalysis,
        QuestionSet,
        Question,
        AnswerEvaluation,
        FollowUpQuestion,
        AnswerEvaluationResult,
    )
except ImportError:
    from genai.schemas import (
        ResumeAnalysis,
        QuestionSet,
        Question,
        AnswerEvaluation,
        FollowUpQuestion,
        AnswerEvaluationResult,
    )

load_dotenv()

MODEL_NAME = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")


def get_client() -> OpenAI:
    """Return an OpenAI client configured for Groq. Uses dummy key if not set so import never crashes."""
    api_key = os.getenv("GROQ_API_KEY") or os.getenv("OPENAI_API_KEY") or "gsk_placeholder_not_set"
    return OpenAI(
        api_key=api_key,
        base_url="https://api.groq.com/openai/v1",
    )


def _call_llm_json(system_prompt: str, user_prompt: str) -> dict:
    """Call the LLM and force a JSON response. Raises on malformed output."""
    api_key = os.getenv("GROQ_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY environment variable is not set. Please set it in your .env file.")

    client = get_client()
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


def evaluate_answer(
    question_text: str,
    question_category: str,
    candidate_answer: str,
    job_role: str,
    generate_follow_up: bool = True,
) -> AnswerEvaluationResult:
    """
    Evaluate a candidate's answer to a single interview question, and
    optionally generate an adaptive follow-up question based on what
    they said.

    Args:
        question_text: the original question asked
        question_category: "HR" | "Technical" | "Behavioral"
        candidate_answer: transcribed text of the candidate's answer
                          (this is where Member 2's Whisper output plugs in)
        job_role: target job role, for context
        generate_follow_up: whether to also generate a follow-up question
    """
    system_prompt = (
        "You are an expert interview evaluator. Score the candidate's answer "
        "to the given interview question. Be fair but rigorous. Respond ONLY "
        "with a JSON object matching this schema: {"
        '"relevance_score": integer 0-10, '
        '"technical_accuracy_score": integer 0-10 (use 0 if the question is not technical), '
        '"communication_score": integer 0-10, '
        '"overall_score": integer 0-10, '
        '"strengths": [string], '
        '"weaknesses": [string], '
        '"feedback": string (1-2 sentences, actionable and specific)'
        + (
            ', "follow_up_question": {"question_text": string, "reason": string} '
            "(a natural follow-up that probes deeper into something specific the "
            "candidate said; omit this key entirely if the answer was too short "
            "or off-topic to build a follow-up from)"
            if generate_follow_up
            else ""
        )
        + "}"
    )
    user_prompt = (
        f"Target job role: {job_role}\n"
        f"Question category: {question_category}\n"
        f"Question asked: {question_text}\n\n"
        f"Candidate's answer (transcribed from speech, may contain minor "
        f"transcription errors \u2014 evaluate the content, not the transcription):\n"
        f"{candidate_answer[:3000]}"
    )

    data = _call_llm_json(system_prompt, user_prompt)

    follow_up_data = data.pop("follow_up_question", None)
    evaluation = AnswerEvaluation(**data)
    follow_up = FollowUpQuestion(**follow_up_data) if follow_up_data else None

    return AnswerEvaluationResult(evaluation=evaluation, follow_up_question=follow_up)
