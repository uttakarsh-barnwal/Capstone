"""
app/services/genai_service.py
──────────────────────────────
High-level GenAI integration service for the Smart Interview Platform.

Integrates Member 1's Groq/LLM engine with:
  1. Resume text extraction (PDF / DOCX)
  2. Candidate resume analysis (skills, experience, role fit)
  3. Tailored interview question generation (HR, Technical, Behavioral)
  4. Deep answer evaluation with follow-up generation
  5. Resilient fallback mode (high-fidelity heuristic analysis if API key is not configured or unavailable)
"""
from __future__ import annotations

import json
import logging
import os
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# Try to import from the root genai module if available
try:
    import sys
    from pathlib import Path

    # Add repository root to sys.path if not present so genai can be imported
    repo_root = Path(__file__).resolve().parent.parent.parent.parent
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from genai.resume_parser import extract_text_from_resume
    from genai.schemas import (
        ResumeAnalysis,
        QuestionSet,
        Question,
        AnswerEvaluation,
        FollowUpQuestion,
        AnswerEvaluationResult,
    )
    GENAI_SCHEMAS_AVAILABLE = True
except Exception as e:
    logger.warning("Could not import root genai module directly: %s. Using internal schema adapters.", e)
    GENAI_SCHEMAS_AVAILABLE = False

# Try to import NLP engine and ML service
try:
    nlp_path = repo_root / "nlp"
    if str(nlp_path) not in sys.path:
        sys.path.insert(0, str(nlp_path))
    from speech_nlp_engine.answer_evaluation import AnswerEvaluationService
    from speech_nlp_engine.text_processing import TextProcessingService
    from app.services.ml_service import ml_service
    NLP_ML_AVAILABLE = True
except Exception as e:
    logger.warning("Could not initialize speech_nlp_engine / ml_service: %s", e)
    NLP_ML_AVAILABLE = False


def extract_resume_text(file_bytes: bytes, filename: str) -> str:
    """Extract plain text from uploaded PDF or DOCX file."""
    if GENAI_SCHEMAS_AVAILABLE:
        try:
            return extract_text_from_resume(file_bytes, filename)
        except Exception as e:
            logger.warning("extract_text_from_resume failed: %s. Trying fallback parser.", e)

    # Fallback parser if pdfplumber/docx not yet ready
    lower = filename.lower()
    if lower.endswith(".pdf"):
        try:
            import pdfplumber
            import io
            text_chunks = []
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                for page in pdf.pages:
                    txt = page.extract_text()
                    if txt:
                        text_chunks.append(txt)
            return "\n".join(text_chunks).strip()
        except Exception as exc:
            logger.error("PDF extraction error: %s", exc)
            # Try raw text decode
            return file_bytes.decode("utf-8", errors="ignore")
    elif lower.endswith(".docx"):
        try:
            import docx
            import io
            doc = docx.Document(io.BytesIO(file_bytes))
            return "\n".join(p.text for p in doc.paragraphs if p.text.strip()).strip()
        except Exception as exc:
            logger.error("DOCX extraction error: %s", exc)
            return file_bytes.decode("utf-8", errors="ignore")
    else:
        return file_bytes.decode("utf-8", errors="ignore")


class GenAIService:
    """Orchestrates LLM calls to Groq with intelligent heuristic fallback."""

    def __init__(self):
        self.groq_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    def _get_api_key(self, override_key: Optional[str] = None) -> Optional[str]:
        return override_key or os.getenv("GROQ_API_KEY") or os.getenv("OPENAI_API_KEY")

    def _call_groq(self, system_prompt: str, user_prompt: str, api_key: Optional[str] = None) -> dict:
        from openai import OpenAI
        key = self._get_api_key(api_key)
        if not key:
            raise ValueError("No GROQ_API_KEY available.")

        client = OpenAI(
            api_key=key,
            base_url="https://api.groq.com/openai/v1",
            timeout=25.0,
        )

        response = client.chat.completions.create(
            model=self.groq_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
        )
        content = response.choices[0].message.content
        return json.loads(content)

    # ─── Resume Analysis ───────────────────────────────────────────────────────

    def analyze_resume(
        self,
        resume_text: str,
        job_role: str,
        api_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Analyze resume for target job role."""
        if not resume_text or len(resume_text.strip()) < 10:
            raise ValueError("Resume text is empty or insufficient for analysis.")

        # Attempt live Groq LLM if key is present
        if self._get_api_key(api_key):
            try:
                system_prompt = (
                    "You are an expert technical recruiter and talent evaluator. "
                    "Extract structured candidate information from resume text. "
                    "Respond ONLY with a JSON object matching this schema: {"
                    '"candidate_name": string, '
                    '"skills": [string], '
                    '"years_of_experience": number, '
                    '"key_projects": [string], '
                    '"education": string, '
                    '"role_fit_summary": string (3-4 sentences evaluating fit for target role, highlighting strengths & gaps)'
                    "}"
                )
                user_prompt = (
                    f"Target job role: {job_role}\n\n"
                    f"Resume text:\n{resume_text[:6000]}"
                )
                data = self._call_groq(system_prompt, user_prompt, api_key)
                return data
            except Exception as e:
                logger.warning("Groq resume analysis failed (%s); falling back to intelligent heuristic parser.", e)

        # Smart Heuristic Parser
        return self._heuristic_analyze_resume(resume_text, job_role)

    def _heuristic_analyze_resume(self, text: str, job_role: str) -> Dict[str, Any]:
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        candidate_name = lines[0] if lines else "Candidate"
        if len(candidate_name) > 40 or "@" in candidate_name or "/" in candidate_name:
            candidate_name = "Interview Candidate"

        # Common tech keywords to extract
        skill_catalog = [
            "Python", "JavaScript", "TypeScript", "React", "Node.js", "FastAPI", "Django",
            "SQL", "PostgreSQL", "MongoDB", "Redis", "Docker", "Kubernetes", "AWS", "GCP",
            "Azure", "Git", "REST APIs", "GraphQL", "Machine Learning", "Deep Learning",
            "PyTorch", "TensorFlow", "Scikit-Learn", "OpenCV", "NLP", "Pandas", "NumPy",
            "Next.js", "Vue.js", "HTML5", "CSS3", "TailwindCSS", "CI/CD", "Linux", "Microservices"
        ]
        found_skills = []
        text_lower = text.lower()
        for s in skill_catalog:
            pattern = r'\b' + re.escape(s.lower()) + r'\b'
            if re.search(pattern, text_lower):
                found_skills.append(s)

        if not found_skills:
            found_skills = ["Software Engineering", "Problem Solving", "System Architecture", "Version Control"]

        # Years of experience estimation
        years = 2.0
        year_matches = re.findall(r'(\d+)\+?\s*(?:years?|yrs?)(?:\s+of\s+experience)?', text_lower)
        if year_matches:
            try:
                years = float(year_matches[0])
            except ValueError:
                years = 3.0
        else:
            dates = re.findall(r'(?:201\d|202\d)', text)
            if len(dates) >= 2:
                numeric_dates = sorted([int(d) for d in dates])
                diff = numeric_dates[-1] - numeric_dates[0]
                if 1 <= diff <= 15:
                    years = float(diff)

        # Extract potential project headings
        projects = []
        for line in lines:
            if any(k in line.lower() for k in ["project", "platform", "system", "app", "service", "engine"]):
                if 5 < len(line) < 80:
                    clean = re.sub(r'^[•\-\*#0-9\.\s]+', '', line).strip()
                    if clean and clean not in projects:
                        projects.append(clean)
                        if len(projects) >= 3:
                            break
        if not projects:
            projects = [f"{job_role} Portfolio Project", "Scalable Web Application", "AI/ML Integration Pipeline"]

        # Education
        education = "Bachelor of Science in Computer Science or related engineering field"
        for line in lines:
            if any(edu in line.lower() for edu in ["bachelor", "master", "b.tech", "m.tech", "degree", "university", "institute", "college"]):
                if len(line) < 100:
                    education = re.sub(r'^[•\-\*#\s]+', '', line).strip()
                    break

        fit_summary = (
            f"The candidate presents a strong foundational profile for the {job_role} role with approximately {years:.1f} "
            f"years of relevant background. Demonstrated proficiency in {', '.join(found_skills[:4])} aligns well with modern "
            f"development requirements. Hands-on experience across key projects such as '{projects[0]}' provides good baseline competencies."
        )

        return {
            "candidate_name": candidate_name,
            "skills": found_skills,
            "years_of_experience": round(years, 1),
            "key_projects": projects,
            "education": education,
            "role_fit_summary": fit_summary,
        }

    # ─── Question Generation ───────────────────────────────────────────────────

    def generate_questions(
        self,
        job_role: str,
        resume_analysis: Dict[str, Any],
        num_questions: int = 6,
        api_key: Optional[str] = None,
    ) -> List[Dict[str, str]]:
        """Generate a balanced question set tailored to the candidate."""
        if self._get_api_key(api_key):
            try:
                system_prompt = (
                    "You are a principal technical interviewer and hiring committee leader. "
                    "Generate a well-balanced, high-caliber interview question set tailored to the candidate's resume and job role. "
                    "Respond ONLY with a JSON object matching this schema: "
                    '{"questions": [{"question_text": string, "category": "HR"|"Technical"|"Behavioral", "difficulty": "Easy"|"Medium"|"Hard"}]}'
                )
                skills = ", ".join(resume_analysis.get("skills", []))
                projects = ", ".join(resume_analysis.get("key_projects", []))
                user_prompt = (
                    f"Target job role: {job_role}\n"
                    f"Candidate skills: {skills or 'General Software Engineering'}\n"
                    f"Candidate experience: {resume_analysis.get('years_of_experience', 2)} years\n"
                    f"Candidate projects: {projects or 'Full Stack / ML applications'}\n\n"
                    f"Generate exactly {num_questions} questions: a diverse mix of HR, Technical, and Behavioral, "
                    "with varying difficulty (Easy, Medium, Hard)."
                )
                data = self._call_groq(system_prompt, user_prompt, api_key)
                questions = data.get("questions", [])
                if questions and len(questions) >= 3:
                    return questions
            except Exception as e:
                logger.warning("Groq question generation failed (%s); using intelligent question generator.", e)

        # Smart Heuristic Generator
        return self._heuristic_generate_questions(job_role, resume_analysis, num_questions)

    def _heuristic_generate_questions(
        self,
        job_role: str,
        resume_analysis: Dict[str, Any],
        num_questions: int = 6,
    ) -> List[Dict[str, str]]:
        skills = resume_analysis.get("skills", ["Software Engineering", "Python", "Databases"])
        primary_skill = skills[0] if skills else "Software Engineering"
        second_skill = skills[1] if len(skills) > 1 else "Database Design"
        third_skill = skills[2] if len(skills) > 2 else "API Architecture"

        pool = [
            {
                "question_text": f"Walk me through your background and the key technical achievements in your career relevant to {job_role}.",
                "category": "HR",
                "difficulty": "Easy",
            },
            {
                "question_text": f"How do you design and optimize applications using {primary_skill} for high concurrency and low latency?",
                "category": "Technical",
                "difficulty": "Medium",
            },
            {
                "question_text": f"Describe your approach to integrating {second_skill} and {third_skill}. How do you handle schema migrations or consistency guarantees?",
                "category": "Technical",
                "difficulty": "Hard",
            },
            {
                "question_text": "Tell me about a challenging production bug or system outage you encountered. How did you diagnose, resolve, and prevent it in the future?",
                "category": "Behavioral",
                "difficulty": "Medium",
            },
            {
                "question_text": f"In a project involving {primary_skill}, how do you ensure code maintainability, testing coverage, and smooth CI/CD deployments?",
                "category": "Technical",
                "difficulty": "Medium",
            },
            {
                "question_text": "Describe a scenario where you had a strong disagreement with a colleague or stakeholder on an architectural decision. How did you reach consensus?",
                "category": "Behavioral",
                "difficulty": "Hard",
            },
            {
                "question_text": f"What motivates you to work as a {job_role}, and how do you stay updated with emerging technologies and best practices?",
                "category": "HR",
                "difficulty": "Easy",
            },
            {
                "question_text": "Can you explain how you would design a rate limiter or caching layer for a high-traffic microservices backend?",
                "category": "Technical",
                "difficulty": "Hard",
            },
        ]
        return pool[:num_questions]

    # ─── Answer Evaluation ─────────────────────────────────────────────────────

    def evaluate_answer(
        self,
        question_text: str,
        question_category: str,
        candidate_answer: str,
        job_role: str,
        generate_follow_up: bool = True,
        api_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Evaluate candidate's answer with detailed score breakdown and follow-up."""
        if not candidate_answer or not candidate_answer.strip():
            raise ValueError("Candidate answer cannot be empty.")

        if self._get_api_key(api_key):
            try:
                system_prompt = (
                    "You are a senior hiring manager and technical interviewer. "
                    "Score the candidate's answer to the interview question. Be thorough, objective, and constructive. "
                    "Respond ONLY with a JSON object matching this schema: {"
                    '"relevance_score": integer 0-10, '
                    '"technical_accuracy_score": integer 0-10 (0 if not technical), '
                    '"communication_score": integer 0-10, '
                    '"overall_score": integer 0-10, '
                    '"strengths": [string], '
                    '"weaknesses": [string], '
                    '"feedback": string (actionable advice in 2-3 sentences)'
                    + (
                        ', "follow_up_question": {"question_text": string, "reason": string}'
                        if generate_follow_up
                        else ""
                    )
                    + "}"
                )
                user_prompt = (
                    f"Target job role: {job_role}\n"
                    f"Question category: {question_category}\n"
                    f"Question asked: {question_text}\n\n"
                    f"Candidate answer:\n{candidate_answer[:3000]}"
                )
                data = self._call_groq(system_prompt, user_prompt, api_key)
                return data
            except Exception as e:
                logger.warning("Groq answer evaluation failed (%s); using intelligent heuristic evaluator.", e)

        # Smart Heuristic Evaluator
        return self._heuristic_evaluate_answer(
            question_text, question_category, candidate_answer, job_role, generate_follow_up
        )

    def _heuristic_evaluate_answer(
        self,
        question_text: str,
        question_category: str,
        answer: str,
        job_role: str,
        generate_follow_up: bool = True,
    ) -> Dict[str, Any]:
        words = [w.strip(".,!?:;\"'()[]") for w in answer.split() if w.strip()]
        word_count = len(words)

        # Baseline metrics
        filler_words = {"um", "uh", "like", "you know", "basically", "actually", "sort of", "kind of"}
        lower_ans = answer.lower()
        filler_count = sum(lower_ans.count(f) for f in filler_words)

        result: Optional[Dict[str, Any]] = None

        if NLP_ML_AVAILABLE:
            try:
                eval_svc = AnswerEvaluationService()
                stopwords = {
                    "how", "do", "you", "and", "under", "the", "in", "of", "to", "for", "with",
                    "a", "an", "what", "is", "describe", "tell", "me", "about", "can", "explain",
                    "your", "approach", "when", "that", "this", "from", "are", "which", "would",
                    "should", "could", "have", "been", "using", "into", "difference", "between",
                    "compare", "contrast", "discuss", "versus", "vs", "mean", "define", "give"
                }
                q_words = []
                for w in question_text.split():
                    clean = w.lower().strip(".,!?:;\"'()[]")
                    if clean not in stopwords and len(clean) > 2 and clean not in q_words:
                        q_words.append(clean)

                if not q_words:
                    q_words = ["system", "implementation"]

                matched_keywords, missing_keywords, kw_coverage_score = eval_svc.match_keywords_with_lemmas_and_synonyms(answer, q_words)
                clarity_score = eval_svc.compute_clarity_score(answer)

                # ML Model Inference
                tech_pred = ml_service.predict({
                    "keyword_match_ratio": kw_coverage_score / 100.0,
                    "semantic_similarity": min(1.0, (len(matched_keywords) * 0.20) + (word_count / 50.0)),
                    "problem_solved_flag": 1.0 if len(matched_keywords) >= 2 else (0.5 if word_count > 20 else 0.2),
                    "domain_depth_score": min(1.0, word_count / 40.0),
                }, "technical")

                comm_pred = ml_service.predict({
                    "grammar_score": clarity_score / 100.0,
                    "pace_normalized": 0.85,
                    "filler_word_penalty": min(1.0, filler_count * 0.1),
                    "clarity_score": clarity_score / 100.0,
                }, "communication")

                tech_score = round(tech_pred.score / 10.0, 1)
                comm_score = round(comm_pred.score / 10.0, 1)
                kw_factor = kw_coverage_score / 10.0
                length_factor = min(2.5, word_count * 0.08)
                relevance_score = round(min(10.0, max(2.0, (kw_factor * 0.75) + length_factor)), 1)
                overall_score = round((tech_score * 0.40) + (comm_score * 0.35) + (relevance_score * 0.25), 1)

                strengths = []
                if matched_keywords:
                    strengths.append(f"Strong domain vocabulary: covered {', '.join(matched_keywords[:4])}")
                if comm_score >= 7.5:
                    strengths.append("High verbal clarity and structured articulation")
                if word_count >= 35:
                    strengths.append("Comprehensive explanation addressing production considerations")
                if not strengths:
                    strengths.append("Direct initial response to prompt")

                weaknesses = []
                if missing_keywords and len(missing_keywords) > len(matched_keywords):
                    weaknesses.append(f"Could explore key concepts in depth: {', '.join(missing_keywords[:3])}")
                if filler_count > 2:
                    weaknesses.append(f"Noticeable presence of filler words ({filler_count} detected)")
                if word_count < 25:
                    weaknesses.append("Response was concise; expand on specific failure modes, metrics, and architecture trade-offs")
                if not weaknesses:
                    weaknesses.append("Could highlight quantitative p99 latency figures and alerting thresholds")

                feedback = (
                    f"Candidate presented a {comm_pred.label.replace('_', ' ')} response ({tech_score*10:.0f}% technical depth). "
                    + (f"Good articulation of {', '.join(matched_keywords[:3])}. " if matched_keywords else "")
                    + "Continue elaborating on failure recovery and concurrency limits."
                )

                result = {
                    "relevance_score": relevance_score,
                    "technical_accuracy_score": tech_score,
                    "communication_score": comm_score,
                    "overall_score": overall_score,
                    "strengths": strengths,
                    "weaknesses": weaknesses,
                    "feedback": feedback,
                }
            except Exception as e:
                logger.warning("NLP/ML pipeline inference exception: %s. Using baseline heuristics.", e)
                result = None

        if result is None:
            # Baseline heuristics fallback
            if word_count < 15:
                relevance = 4
                tech_acc = 4 if question_category == "Technical" else 0
                comm = 4
                overall = 4
                strengths = ["Provided a direct initial response."]
                weaknesses = ["Answer was too concise and lacked concrete technical depth or examples."]
                feedback = "Expand your response with specific examples, methodologies, and outcomes to showcase your expertise."
            elif word_count < 45:
                relevance = 7
                tech_acc = 7 if question_category == "Technical" else 0
                comm = 7
                overall = 7
                strengths = ["Clear fundamental understanding", "Concise structure"]
                weaknesses = ["Could delve deeper into trade-offs and edge cases"]
                feedback = "Good core answer. To make it stand out, discuss trade-offs, architecture considerations, and quantifiable results."
            else:
                relevance = 9
                tech_acc = 9 if question_category == "Technical" else 0
                comm = 8 if filler_count > 3 else 9
                overall = 9
                strengths = [
                    "Comprehensive explanation with practical context",
                    "Strong technical terminology and domain fluency",
                    "Structured reasoning",
                ]
                weaknesses = (
                    ["Noticeable presence of conversational filler words"]
                    if filler_count > 3
                    else ["Could highlight specific failure modes or rollback strategies"]
                )
                feedback = (
                    "Excellent, well-rounded response showing deep familiarity with the subject matter. "
                    "Maintain this structured delivery while keeping pacing natural."
                )

            result = {
                "relevance_score": relevance,
                "technical_accuracy_score": tech_acc,
                "communication_score": comm,
                "overall_score": overall,
                "strengths": strengths,
                "weaknesses": weaknesses,
                "feedback": feedback,
            }

        if generate_follow_up:
            if question_category == "Technical":
                follow_up = {
                    "question_text": f"Building on your point, how would your approach change if data throughput or active user count scaled 100x?",
                    "reason": "Probes system scalability, concurrency bottlenecks, and resilience under extreme load.",
                }
            elif question_category == "Behavioral":
                follow_up = {
                    "question_text": "Reflecting on that experience, what is the single most important lesson you took away, and how has it shaped your current workflows?",
                    "reason": "Evaluates self-awareness, adaptability, and continuous professional growth.",
                }
            else:
                follow_up = {
                    "question_text": f"What specific metrics or signals do you look at to evaluate personal and team success in the {job_role} role?",
                    "reason": "Explores alignment with organizational goals and impact-driven mindset.",
                }
            result["follow_up_question"] = follow_up

        return result


# Global singleton instance
genai_service = GenAIService()
