"""tests/test_interviews.py — Interview lifecycle and evaluation tests."""
from __future__ import annotations

import io
import pytest

from app.services.genai_service import genai_service
from app.services.interview_service import interview_session_manager


class TestGenAIService:

    def test_heuristic_resume_analysis(self):
        sample_resume = (
            "Alex Mercer\n"
            "Senior Backend Engineer with 5 years of experience in Python, FastAPI, PostgreSQL, and Docker.\n"
            "Led development of a high-throughput microservices payments engine.\n"
            "Education: Bachelor of Science in Computer Science, State University 2019-2023."
        )
        analysis = genai_service.analyze_resume(sample_resume, "Senior Backend Developer")
        assert "candidate_name" in analysis
        assert "skills" in analysis
        assert any("Python" in s for s in analysis["skills"])
        assert analysis["years_of_experience"] >= 2.0
        assert "role_fit_summary" in analysis

    def test_heuristic_question_generation(self):
        analysis = {
            "skills": ["Python", "FastAPI", "PostgreSQL"],
            "years_of_experience": 4.0,
            "key_projects": ["Distributed Queue"],
        }
        questions = genai_service.generate_questions("Backend Developer", analysis, num_questions=5)
        assert len(questions) == 5
        categories = {q["category"] for q in questions}
        assert "Technical" in categories
        for q in questions:
            assert "question_text" in q
            assert "difficulty" in q

    def test_heuristic_answer_evaluation(self):
        eval_result = genai_service.evaluate_answer(
            question_text="How do you handle database connection pooling in high-load async applications?",
            question_category="Technical",
            candidate_answer=(
                "In FastAPI and asyncpg, we configure connection pool sizing based on Postgres max_connections "
                "and worker thread counts. We use pre-ping checks to prune dead connections, enforce timeouts, "
                "and leverage Redis for caching frequently read queries to reduce read pressure."
            ),
            job_role="Backend Developer",
            generate_follow_up=True,
        )
        assert eval_result["relevance_score"] >= 7
        assert eval_result["technical_accuracy_score"] >= 7
        assert eval_result["communication_score"] >= 7
        assert eval_result["overall_score"] >= 7
        assert len(eval_result["strengths"]) > 0
        assert "follow_up_question" in eval_result


@pytest.mark.asyncio
async def test_interview_session_flow(client):
    # 1. Create interview session
    create_resp = await client.post(
        "/api/v1/interviews/",
        json={
            "job_role": "AI Engineer",
            "candidate_name": "Jordan Lee",
        },
    )
    assert create_resp.status_code == 201
    session = create_resp.json()
    session_id = session["id"]
    questions = session["questions"]
    assert len(questions) > 0
    first_q = questions[0]

    # 2. Get questions
    q_resp = await client.get(f"/api/v1/interviews/{session_id}/questions")
    assert q_resp.status_code == 200
    assert len(q_resp.json()) == len(questions)

    # 3. Submit an answer
    ans_resp = await client.post(
        f"/api/v1/interviews/{session_id}/questions/{first_q['id']}/answers",
        json={
            "answer_text": "I have extensive experience fine-tuning transformer models with PyTorch and deploying them via ONNX runtime.",
        },
    )
    assert ans_resp.status_code == 200
    ans_data = ans_resp.json()
    assert ans_data["overall_score"] is not None
    assert "feedback" in ans_data

    # 4. Ingest multimodal telemetry
    mm_resp = await client.post(
        f"/api/v1/interviews/{session_id}/multimodal",
        json={
            "eye_contact_ratio": 92.5,
            "attentiveness_score": 94.0,
            "head_pose_stability": 89.0,
            "speaking_pace_wpm": 142.0,
            "filler_words_count": 1,
        },
    )
    assert mm_resp.status_code == 200

    # 5. Finish interview
    finish_resp = await client.post(f"/api/v1/interviews/{session_id}/finish")
    assert finish_resp.status_code == 200
    finished = finish_resp.json()
    assert finished["status"] == "completed"
    assert finished["overall_score"] is not None
    assert finished["hiring_recommendation"] in {"Strong Hire", "Hire", "Leaning Hire", "Needs Improvement"}

    # 6. Retrieve full evaluation
    eval_resp = await client.get(f"/api/v1/evaluation/{session_id}")
    assert eval_resp.status_code == 200
    eval_data = eval_resp.json()
    assert eval_data["overall_score"] is not None
    assert "detailed_scores" in eval_data
    assert "multimodal_metrics" in eval_data


@pytest.mark.asyncio
async def test_prepare_from_resume_endpoint(client):
    fake_resume_bytes = (
        b"Jane Doe\nSenior Backend Engineer with 6 years experience in Python, FastAPI, Docker, and PostgreSQL.\n"
        b"Engineered distributed transactional pipelines and caching microservices."
    )
    files = {"resume_file": ("resume.txt", fake_resume_bytes, "text/plain")}
    data = {"job_role": "Backend Engineer", "num_questions": "4"}
    resp = await client.post("/api/v1/interviews/prepare-from-resume", files=files, data=data)
    assert resp.status_code == 200
    body = resp.json()
    assert body["job_role"] == "Backend Engineer"
    assert "resume_analysis" in body
    assert len(body["questions"]) == 4


@pytest.mark.asyncio
async def test_evaluate_live_endpoint(client):
    payload = {
        "question_text": "What is the difference between synchronous and asynchronous I/O?",
        "question_category": "Technical",
        "candidate_answer": (
            "Synchronous I/O blocks the thread execution until the I/O operation returns, "
            "whereas asynchronous I/O utilizes non-blocking system calls and an event loop "
            "to continue processing other tasks concurrently."
        ),
        "job_role": "Backend Engineer",
        "generate_follow_up": True,
    }
    resp = await client.post("/api/v1/interviews/evaluate-live", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["relevance_score"] >= 6
    assert data["overall_score"] >= 6
    assert "follow_up_question" in data

