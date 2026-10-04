"""
Pydantic schemas for the AI Interviewer & GenAI module (Member 1).

These are the data contracts that Member 4 (Backend & ML Integration)
will use to store results in the database and feed the scoring engine.
Keep this file as the single source of truth for the shape of your data.
"""

from pydantic import BaseModel, Field
from typing import List, Literal, Optional


class ResumeAnalysis(BaseModel):
    """Structured output after analyzing a candidate's resume."""
    candidate_name: str = Field(default="Unknown", description="Extracted name if available")
    skills: List[str] = Field(default_factory=list, description="Technical and soft skills found in resume")
    years_of_experience: float = Field(default=0.0, description="Estimated total years of professional experience")
    key_projects: List[str] = Field(default_factory=list, description="Notable projects mentioned in resume")
    education: str = Field(default="", description="Highest / most relevant education detail")
    role_fit_summary: str = Field(default="", description="Short summary of how well resume fits the target job role")


class Question(BaseModel):
    """A single interview question generated for the candidate."""
    question_text: str
    category: Literal["HR", "Technical", "Behavioral"]
    difficulty: Literal["Easy", "Medium", "Hard"]


class QuestionSet(BaseModel):
    """Collection of generated interview questions."""
    job_role: str
    questions: List[Question]


class InterviewPrepResult(BaseModel):
    """Combined output returned by the /analyze-resume endpoint."""
    resume_analysis: ResumeAnalysis
    question_set: QuestionSet


# ---------------------------------------------------------------------------
# Review 2 additions: answer evaluation + adaptive follow-up questions
# ---------------------------------------------------------------------------

class AnswerEvaluation(BaseModel):
    """Structured evaluation of a single candidate answer to a question."""
    relevance_score: int = Field(..., ge=0, le=10, description="How relevant the answer is to the question (0-10)")
    technical_accuracy_score: int = Field(..., ge=0, le=10, description="Technical correctness (0-10). Use 0 for non-technical questions.")
    communication_score: int = Field(..., ge=0, le=10, description="Grammar, clarity, and structure of the answer (0-10)")
    overall_score: int = Field(..., ge=0, le=10, description="Overall quality of the answer (0-10)")
    strengths: List[str] = Field(default_factory=list, description="What the candidate did well in this answer")
    weaknesses: List[str] = Field(default_factory=list, description="What could be improved in this answer")
    feedback: str = Field(default="", description="1-2 sentence actionable feedback for the candidate")


class FollowUpQuestion(BaseModel):
    """An adaptive follow-up question generated from a candidate's answer."""
    question_text: str
    reason: str = Field(default="", description="Why this follow-up was asked, e.g. 'probes deeper into mentioned project'")


class AnswerEvaluationResult(BaseModel):
    """Combined output returned by the /evaluate-answer endpoint."""
    evaluation: AnswerEvaluation
    follow_up_question: Optional[FollowUpQuestion] = None
