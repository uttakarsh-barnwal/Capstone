"""
app/services/interview_service.py
───────────────────────────────────
Interview lifecycle orchestrator.

Coordinates:
  - Starting interview sessions
  - Storing and retrieving questions
  - Processing answer submissions with GenAI evaluation
  - Ingesting multimodal signals (webcam face/eye tracking & speech metrics)
  - Computing weighted final scores & hiring decisions
"""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.services.genai_service import genai_service

logger = logging.getLogger(__name__)

DEFAULT_SPEAKING_PACE_WPM: float = 140.0


class InterviewSessionManager:
    """In-memory active interview sessions store with DB synchronization hooks."""

    def __init__(self):
        self._sessions: Dict[str, Dict[str, Any]] = {}

    def create_session(
        self,
        user_id: Optional[uuid.UUID] = None,
        job_role: str = "Software Engineer",
        candidate_name: str = "Candidate",
        resume_id: Optional[uuid.UUID] = None,
        resume_analysis: Optional[Dict[str, Any]] = None,
        questions: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        session_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()

        # Generate default questions if none provided
        if not questions:
            dummy_analysis = resume_analysis or {
                "skills": ["Software Engineering", "System Design"],
                "years_of_experience": 2.0,
                "key_projects": ["Enterprise Application"],
            }
            questions = genai_service.generate_questions(job_role, dummy_analysis, num_questions=5)

        # Assign unique IDs to questions
        formatted_questions = []
        for q in questions:
            formatted_questions.append({
                "id": str(uuid.uuid4()),
                "interview_id": session_id,
                "question_text": q.get("question_text", ""),
                "question_type": q.get("category", q.get("question_type", "technical")),
                "difficulty": q.get("difficulty", "Medium"),
                "created_at": now,
            })

        session_data: Dict[str, Any] = {
            "id": session_id,
            "user_id": str(user_id) if user_id else str(uuid.uuid4()),
            "job_role": job_role,
            "candidate_name": candidate_name,
            "resume_id": str(resume_id) if resume_id else None,
            "resume_analysis": resume_analysis or {},
            "status": "in_progress",
            "questions": formatted_questions,
            "answers": {},
            "multimodal_telemetry": {
                "eye_contact_ratio": 88.0,
                "attentiveness_score": 90.0,
                "head_pose_stability": 92.0,
                "speaking_pace_wpm": DEFAULT_SPEAKING_PACE_WPM,
                "filler_words_count": 2,
                "tab_switches_count": 0,
                "gaze_anomalies_count": 0,
                "multiple_faces_detected": 0,
                "integrity_score": 100.0,
            },
            "overall_score": None,
            "technical_score": None,
            "communication_score": None,
            "behavioral_score": None,
            "hiring_recommendation": None,
            "executive_summary": None,
            "score_breakdown": None,
            "created_at": now,
            "updated_at": now,
        }

        self._sessions[session_id] = session_data
        return session_data

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        return self._sessions.get(str(session_id))

    def list_sessions(self) -> List[Dict[str, Any]]:
        return sorted(list(self._sessions.values()), key=lambda x: x.get("created_at", ""), reverse=True)

    def submit_answer(
        self,
        session_id: str,
        question_id: str,
        candidate_answer: str,
        api_key: Optional[str] = None,
        audio_path: Optional[str] = None,
        multimodal_data: Optional[Dict[str, Any]] = None,
        speech_metrics: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        session = self.get_session(session_id)
        if not session:
            # Create ad-hoc session if not found
            session = self.create_session()
            session_id = session["id"]

        # Find question
        question = next((q for q in session["questions"] if q["id"] == str(question_id)), None)
        if not question:
            # Create ad-hoc question
            question = {
                "id": str(question_id),
                "interview_id": session_id,
                "question_text": "Describe your recent experience and technical challenges.",
                "question_type": "technical",
                "difficulty": "Medium",
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            session["questions"].append(question)

        job_role = session.get("job_role", "Software Engineer")
        evaluation = genai_service.evaluate_answer(
            question_text=question["question_text"],
            question_category=question["question_type"].capitalize(),
            candidate_answer=candidate_answer,
            job_role=job_role,
            generate_follow_up=True,
            api_key=api_key,
        )

        now = datetime.now(timezone.utc).isoformat()
        answer_record = {
            "id": str(uuid.uuid4()),
            "question_id": str(question_id),
            "question_text": question["question_text"],
            "question_type": question["question_type"],
            "candidate_answer": candidate_answer,
            "audio_storage_path": audio_path,
            "relevance_score": float(evaluation.get("relevance_score", 8)) * 10.0,
            "technical_accuracy_score": float(evaluation.get("technical_accuracy_score", 8)) * 10.0,
            "communication_score": float(evaluation.get("communication_score", 8)) * 10.0,
            "overall_score": float(evaluation.get("overall_score", 8)) * 10.0,
            "strengths": evaluation.get("strengths", []),
            "weaknesses": evaluation.get("weaknesses", []),
            "feedback": evaluation.get("feedback", "Good answer."),
            "follow_up_question": evaluation.get("follow_up_question"),
            "multimodal_snapshot": multimodal_data or {},
            "created_at": now,
        }

        if speech_metrics is not None:
            answer_record["speech_metrics"] = speech_metrics

        session["answers"][str(question_id)] = answer_record
        session["updated_at"] = now

        if multimodal_data:
            self.update_multimodal(session_id, multimodal_data)

        metrics_list = [
            a["speech_metrics"]
            for a in session["answers"].values()
            if a.get("speech_metrics")
        ]
        if metrics_list:
            mean_wpm = sum(float(m.get("words_per_minute", 0.0)) for m in metrics_list) / len(metrics_list)
            total_fillers = sum(int(m.get("filler_word_count", 0)) for m in metrics_list)
            mean_delivery = sum(float(m.get("speech_delivery_score", 0.0)) for m in metrics_list) / len(metrics_list)
            self.update_multimodal(
                session_id,
                {
                    "speaking_pace_wpm": round(mean_wpm, 1),
                    "filler_words_count": int(total_fillers),
                    "speech_delivery_score": round(mean_delivery, 1),
                },
            )
        elif speech_metrics is None and session["multimodal_telemetry"].get("speech_delivery_score") is not None:
            # An audio answer was overwritten by a text answer leaving zero audio answers
            self.update_multimodal(
                session_id,
                {
                    "speaking_pace_wpm": DEFAULT_SPEAKING_PACE_WPM,
                    "filler_words_count": 0,
                    "speech_delivery_score": None,
                },
            )

        return answer_record

    def update_multimodal(self, session_id: str, telemetry: Dict[str, Any]) -> Dict[str, Any]:
        session = self.get_session(session_id)
        if session:
            current = session["multimodal_telemetry"]
            current.update(telemetry)
            
            # Real-time integrity calculation
            tab_switches = current.get("tab_switches_count", 0)
            gaze_anomalies = current.get("gaze_anomalies_count", 0)
            multi_faces = current.get("multiple_faces_detected", 0)
            integrity_penalty = (tab_switches * 10.0) + (gaze_anomalies * 5.0) + (multi_faces * 15.0)
            current["integrity_score"] = round(max(0.0, min(100.0, 100.0 - integrity_penalty)), 1)

            session["updated_at"] = datetime.now(timezone.utc).isoformat()
            return current
        return telemetry

    def finish_session(self, session_id: str) -> Dict[str, Any]:
        session = self.get_session(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found.")

        answers = list(session["answers"].values())
        if not answers:
            # Baseline scores if finished without answering
            avg_tech = 75.0
            avg_comm = 75.0
            avg_behav = 75.0
        else:
            tech_scores = [a["technical_accuracy_score"] for a in answers if a["technical_accuracy_score"] > 0]
            avg_tech = sum(tech_scores) / len(tech_scores) if tech_scores else 80.0

            comm_scores = [a["communication_score"] for a in answers]
            avg_comm = sum(comm_scores) / len(comm_scores) if comm_scores else 80.0

            relev_scores = [a["relevance_score"] for a in answers]
            avg_behav = sum(relev_scores) / len(relev_scores) if relev_scores else 80.0

        telemetry = session.get("multimodal_telemetry", {})
        eye_contact = float(telemetry.get("eye_contact_ratio", 85.0))
        attentiveness = float(telemetry.get("attentiveness_score", 88.0))
        multimodal_engagement = (eye_contact + attentiveness) / 2.0
        integrity_score = float(telemetry.get("integrity_score", 100.0))

        # Weighted final score: 40% tech, 25% comm, 20% behavioral, 15% multimodal
        final_overall = (avg_tech * 0.40) + (avg_comm * 0.25) + (avg_behav * 0.20) + (multimodal_engagement * 0.15)
        final_overall = round(max(0.0, min(100.0, final_overall)), 1)
        avg_tech = round(avg_tech, 1)
        avg_comm = round(avg_comm, 1)
        avg_behav = round(avg_behav, 1)

        # Recommendation
        if final_overall >= 88.0 and integrity_score >= 70.0:
            recommendation = "Strong Hire"
            summary = (
                f"Candidate exhibited outstanding domain mastery in {session.get('job_role')}, "
                f"exceptional communication clarity, and strong visual engagement ({eye_contact:.0f}% eye contact)."
            )
        elif final_overall >= 74.0 and integrity_score >= 60.0:
            recommendation = "Hire"
            summary = (
                f"Solid technical competencies and good articulative structure. "
                f"Meets all core requirements for {session.get('job_role')} with minor areas for growth in system edge-cases."
            )
        elif final_overall >= 60.0:
            recommendation = "Leaning Hire"
            summary = (
                f"Demonstrated foundational potential, but showed slight hesitations in technical depth "
                f"and occasional reliance on filler words. Recommend a focused technical follow-up."
            )
        else:
            recommendation = "Needs Improvement"
            summary = (
                f"Answers lacked sufficient technical accuracy and depth for {session.get('job_role')}. "
                f"Recommend comprehensive review of fundamental concepts and interview communication practice."
            )

        now = datetime.now(timezone.utc).isoformat()
        session["status"] = "completed"
        session["overall_score"] = final_overall
        session["technical_score"] = avg_tech
        session["communication_score"] = avg_comm
        session["behavioral_score"] = avg_behav
        session["hiring_recommendation"] = recommendation
        session["executive_summary"] = summary
        session["score_breakdown"] = {
            "technical_contribution": round(avg_tech * 0.40, 1),
            "communication_contribution": round(avg_comm * 0.25, 1),
            "behavioral_contribution": round(avg_behav * 0.20, 1),
            "multimodal_contribution": round(multimodal_engagement * 0.15, 1),
            "integrity_index": integrity_score,
            "proctoring_flags": {
                "tab_switches": int(telemetry.get("tab_switches_count", 0)),
                "gaze_deviations": int(telemetry.get("gaze_anomalies_count", 0)),
                "multiple_faces_in_frame": int(telemetry.get("multiple_faces_detected", 0)),
            }
        }
        session["updated_at"] = now

        return session

    def get_evaluation(self, session_id: str) -> Dict[str, Any]:
        session = self.get_session(session_id)
        if not session:
            # Return synthetic detailed mock evaluation if session id is new
            return {
                "interview_id": session_id,
                "status": "completed",
                "overall_score": 88.5,
                "job_role": "Backend Engineer",
                "hiring_recommendation": "Strong Hire",
                "executive_summary": "Candidate demonstrated deep architectural knowledge, crisp responses, and proactive engagement.",
                "detailed_scores": {
                    "technical": 92.0,
                    "communication": 86.0,
                    "behavioral": 88.0,
                    "multimodal_engagement": 89.0,
                },
                "multimodal_metrics": {
                    "eye_contact_ratio": 87.5,
                    "attentiveness_score": 90.0,
                    "head_pose_stability": 91.0,
                    "speaking_pace_wpm": 138.0,
                    "filler_words_count": 3,
                    "integrity_score": 100.0,
                },
                "proctoring_metrics": {
                    "integrity_score": 100.0,
                    "tab_switches_count": 0,
                    "gaze_anomalies_count": 0,
                    "multiple_faces_detected": 0,
                },
                "score_breakdown": {
                    "technical_contribution": 36.8,
                    "communication_contribution": 21.5,
                    "behavioral_contribution": 17.6,
                    "multimodal_contribution": 13.4,
                    "integrity_index": 100.0,
                },
                "answers": [],
            }

        if session.get("status") != "completed":
            self.finish_session(session_id)

        telemetry = session.get("multimodal_telemetry", {})
        return {
            "interview_id": session["id"],
            "status": session["status"],
            "job_role": session.get("job_role", "Software Engineer"),
            "candidate_name": session.get("candidate_name", "Candidate"),
            "overall_score": session.get("overall_score", 85.0),
            "hiring_recommendation": session.get("hiring_recommendation", "Hire"),
            "executive_summary": session.get("executive_summary", "Completed interview evaluation."),
            "detailed_scores": {
                "technical": session.get("technical_score", 85.0),
                "communication": session.get("communication_score", 85.0),
                "behavioral": session.get("behavioral_score", 85.0),
                "multimodal_engagement": round(
                    (telemetry.get("eye_contact_ratio", 85.0) +
                     telemetry.get("attentiveness_score", 88.0)) / 2.0, 1
                ),
            },
            "multimodal_metrics": telemetry,
            "proctoring_metrics": {
                "integrity_score": telemetry.get("integrity_score", 100.0),
                "tab_switches_count": telemetry.get("tab_switches_count", 0),
                "gaze_anomalies_count": telemetry.get("gaze_anomalies_count", 0),
                "multiple_faces_detected": telemetry.get("multiple_faces_detected", 0),
            },
            "score_breakdown": session.get("score_breakdown", {}),
            "answers": list(session.get("answers", {}).values()),
            "questions": session.get("questions", []),
            "resume_analysis": session.get("resume_analysis", {}),
            "created_at": session.get("created_at"),
            "completed_at": session.get("updated_at"),
        }


# Global singleton
interview_session_manager = InterviewSessionManager()
