"""
tests/test_speech.py
────────────────────
Unit and integration tests for server-side speech transcription & delivery metrics:
  - app.services.speech_service (suffix mapping, mocked NLP pipeline, temp file cleanup, unavailable)
  - /api/v1/interviews/{id}/questions/{qid}/answers/audio (200/404/413/415/422/503)
  - /api/v1/interviews/capabilities speech_transcription key
  - session telemetry aggregation (speaking_pace_wpm, filler_words_count, speech_delivery_score)
"""
from __future__ import annotations

import os
import threading
import time
from unittest.mock import MagicMock, patch

import pytest

from app.services import speech_service
from app.services.interview_service import interview_session_manager
from app.services.speech_service import SpeechServiceError, content_type_to_suffix


# ─── 1. speech_service Unit Tests ─────────────────────────────────────────────

def test_content_type_to_suffix_mapping():
    assert content_type_to_suffix("audio/webm;codecs=opus") == ".webm"
    assert content_type_to_suffix("audio/webm") == ".webm"
    assert content_type_to_suffix("audio/wav") == ".wav"
    assert content_type_to_suffix("audio/x-wav") == ".wav"
    assert content_type_to_suffix("audio/wave") == ".wav"
    assert content_type_to_suffix("audio/mpeg") == ".mp3"
    assert content_type_to_suffix("audio/mp4") == ".m4a"
    assert content_type_to_suffix("audio/x-m4a") == ".m4a"
    assert content_type_to_suffix("application/ogg") is None
    assert content_type_to_suffix(None) is None


def test_speech_service_unavailable_raises():
    with patch.object(speech_service, "is_available", return_value=False):
        with pytest.raises(SpeechServiceError) as exc_info:
            speech_service.process_audio(b"audio-bytes", ".webm")
        assert exc_info.value.code == "unavailable"


def test_speech_service_process_audio_and_temp_cleanup():
    created_paths: list[str] = []

    mock_trans = MagicMock()
    def fake_transcribe(path: str):
        created_paths.append(path)
        assert os.path.exists(path)
        return {
            "transcript": "Um we use async FastAPI with PostgreSQL",
            "detected_language": "en",
            "duration": 4.0,
            "segments": [{"id": 0, "start": 0.0, "end": 4.0, "text": "Um we use async FastAPI with PostgreSQL"}],
        }
    mock_trans.transcribe.side_effect = fake_transcribe

    mock_text = MagicMock()
    mock_text.process_transcript.return_value = {
        "cleaned_transcript": "we use async FastAPI with PostgreSQL",
        "word_count": 6,
        "filler_word_count": 1,
        "filler_words_found": {"um": 1},
    }

    mock_metrics = MagicMock()
    mock_metrics.compute_metrics.return_value = {
        "words_per_minute": 120.0,
        "pace_label": "Optimal",
        "pause_count": 0,
        "long_pauses_count": 0,
        "total_pause_duration": 0.0,
        "speech_delivery_score": 88.5,
        "answer_duration_label": "Short",
        "feedback": "Clear pacing.",
    }

    with (
        patch.object(speech_service, "is_available", return_value=True),
        patch.object(speech_service, "is_model_ready", return_value=True),
        patch.object(speech_service, "_get_services", return_value=(mock_trans, mock_text, mock_metrics)),
    ):
        result = speech_service.process_audio(b"fake-webm-bytes", ".webm")

    assert result["transcript"] == "we use async FastAPI with PostgreSQL"
    assert result["language"] == "en"
    assert result["duration_seconds"] == 4.0
    assert result["speech_metrics"]["words_per_minute"] == 120.0
    assert result["speech_metrics"]["filler_word_count"] == 1
    assert result["speech_metrics"]["speech_delivery_score"] == 88.5
    assert len(created_paths) == 1
    assert not os.path.exists(created_paths[0])


def test_speech_service_temp_cleanup_on_exception():
    created_paths: list[str] = []

    mock_trans = MagicMock()
    def fail_transcribe(path: str):
        created_paths.append(path)
        assert os.path.exists(path)
        raise RuntimeError("corrupt stream")
    mock_trans.transcribe.side_effect = fail_transcribe

    with (
        patch.object(speech_service, "is_available", return_value=True),
        patch.object(speech_service, "is_model_ready", return_value=True),
        patch.object(speech_service, "_get_services", return_value=(mock_trans, MagicMock(), MagicMock())),
    ):
        with pytest.raises(SpeechServiceError) as exc_info:
            speech_service.process_audio(b"bad-bytes", ".webm")
        assert exc_info.value.code == "corrupt_audio"

    assert len(created_paths) == 1
    assert not os.path.exists(created_paths[0])


# ─── 2. Endpoint Tests ────────────────────────────────────────────────────────

async def test_capabilities_includes_speech_transcription(client):
    with patch.object(speech_service, "ensure_warmup_started"):
        resp = await client.get("/api/v1/interviews/capabilities")
    assert resp.status_code == 200
    data = resp.json()
    assert "speech_transcription" in data
    assert "speech_model_ready" in data
    assert isinstance(data["speech_transcription"], bool)
    assert isinstance(data["speech_model_ready"], bool)


async def test_audio_then_text_same_question_is_idempotent(client):
    create_resp = await client.post(
        "/api/v1/interviews/",
        json={"job_role": "Backend Engineer", "candidate_name": "Test"},
    )
    sid = create_resp.json()["id"]
    qid = create_resp.json()["questions"][0]["id"]

    mock_speech = {
        "transcript": "Async SQLAlchemy keeps connections non-blocking.",
        "language": "en",
        "duration_seconds": 3.0,
        "speech_metrics": {
            "words_per_minute": 132.0,
            "pace_label": "Optimal",
            "pause_count": 0,
            "long_pauses_count": 0,
            "total_pause_duration": 0.0,
            "filler_word_count": 3,
            "filler_words_found": {"um": 3},
            "speech_delivery_score": 88.0,
            "answer_duration_label": "Short",
            "feedback": "Good.",
        },
    }

    with (
        patch.object(speech_service, "is_available", return_value=True),
        patch.object(speech_service, "process_audio", return_value=mock_speech),
    ):
        resp_audio = await client.post(
            f"/api/v1/interviews/{sid}/questions/{qid}/answers/audio",
            files={"audio": ("a.webm", b"webm", "audio/webm")},
        )
    assert resp_audio.status_code == 200
    assert interview_session_manager.get_session(sid)["multimodal_telemetry"]["filler_words_count"] == 3

    # Overwrite the SAME question with a text fallback answer
    resp_text = await client.post(
        f"/api/v1/interviews/{sid}/questions/{qid}/answers",
        json={"answer_text": "Replaced with text fallback answer."},
    )
    assert resp_text.status_code == 200
    telemetry = interview_session_manager.get_session(sid)["multimodal_telemetry"]
    assert telemetry["filler_words_count"] == 0
    assert telemetry["speech_delivery_score"] is None


def test_get_services_setup_failure_maps_to_model_load_error():
    with (
        patch.object(speech_service, "_transcription_service", None),
        patch.object(speech_service, "_text_service", None),
        patch.object(speech_service, "_metrics_service", None),
        patch.object(speech_service, "_NLP_SPEECH_IMPORTED", True),
        patch.object(speech_service, "_EngineConfig", side_effect=RuntimeError("bad config")),
    ):
        with pytest.raises(SpeechServiceError) as exc_info:
            speech_service._get_services()
        assert exc_info.value.code == "model_load_error"


async def test_capabilities_triggers_warmup_once_and_respects_preload_env(client, monkeypatch):
    monkeypatch.setenv("WHISPER_PRELOAD", "false")
    started_threads = []

    class FakeThread:
        def __init__(self, target=None, daemon=None, name=None):
            self.target = target
            self.daemon = daemon
            self.name = name

        def start(self):
            started_threads.append(self)

    with (
        patch.object(speech_service, "is_available", return_value=True),
        patch.object(speech_service, "is_model_ready", return_value=False),
        patch.object(speech_service, "_warmup_in_progress", False),
        patch("app.services.speech_service.threading.Thread", FakeThread),
    ):
        # WHISPER_PRELOAD=false -> startup preload does NOT start a thread
        speech_service.preload_model_async()
        assert len(started_threads) == 0

        # Calling /capabilities multiple times starts warmup at most ONCE
        r1 = await client.get("/api/v1/interviews/capabilities")
        r2 = await client.get("/api/v1/interviews/capabilities")
        r3 = await client.get("/api/v1/interviews/capabilities")
        assert r1.status_code == 200
        assert r2.status_code == 200
        assert r3.status_code == 200
        assert len(started_threads) == 1


def test_concurrent_warmup_and_process_audio_loads_model_once():
    load_calls = 0
    cache: dict = {}

    mock_trans = MagicMock()

    def slow_get_model():
        nonlocal load_calls
        time.sleep(0.05)
        load_calls += 1
        cache["base_cpu_int8"] = object()
        return cache["base_cpu_int8"]

    mock_trans.get_model.side_effect = slow_get_model
    mock_trans.transcribe.return_value = {
        "transcript": "Async FastAPI handles concurrent requests cleanly.",
        "detected_language": "en",
        "duration": 2.5,
        "segments": [{"id": 0, "start": 0.0, "end": 2.5, "text": "Async FastAPI handles concurrent requests cleanly."}],
    }

    mock_text = MagicMock()
    mock_text.process_transcript.return_value = {
        "cleaned_transcript": "Async FastAPI handles concurrent requests cleanly.",
        "word_count": 6,
        "filler_word_count": 0,
        "filler_words_found": {},
    }

    mock_metrics = MagicMock()
    mock_metrics.compute_metrics.return_value = {
        "words_per_minute": 144.0,
        "pace_label": "Optimal",
        "pause_count": 0,
        "long_pauses_count": 0,
        "total_pause_duration": 0.0,
        "speech_delivery_score": 90.0,
        "answer_duration_label": "Short",
        "feedback": "Clear.",
    }

    with (
        patch.object(speech_service, "is_available", return_value=True),
        patch.object(speech_service, "_model_ready", False),
        patch.object(speech_service, "_warmup_in_progress", False),
        patch.object(speech_service._TranscriptionService, "_model_cache", cache),
        patch.object(speech_service, "_get_services", return_value=(mock_trans, mock_text, mock_metrics)),
    ):
        errors: list[Exception] = []

        def run_warmup():
            try:
                speech_service._ensure_model_loaded(mock_trans)
            except Exception as exc:
                errors.append(exc)

        def run_process():
            try:
                speech_service.process_audio(b"fake-audio", ".webm")
            except Exception as exc:
                errors.append(exc)

        t1 = threading.Thread(target=run_warmup)
        t2 = threading.Thread(target=run_process)
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        assert errors == []
        assert load_calls == 1
        assert speech_service.is_model_ready() is True


async def test_audio_answer_endpoint_success_and_telemetry_update(client):
    create_resp = await client.post(
        "/api/v1/interviews/",
        json={"job_role": "Backend Engineer", "candidate_name": "Test"},
    )
    assert create_resp.status_code == 201
    session = create_resp.json()
    sid = session["id"]
    qid = session["questions"][0]["id"]

    mock_speech = {
        "transcript": "We use connection pooling and async SQLAlchemy sessions for throughput.",
        "language": "en",
        "duration_seconds": 5.0,
        "speech_metrics": {
            "words_per_minute": 144.0,
            "pace_label": "Optimal",
            "pause_count": 1,
            "long_pauses_count": 0,
            "total_pause_duration": 0.4,
            "filler_word_count": 2,
            "filler_words_found": {"um": 2},
            "speech_delivery_score": 91.0,
            "answer_duration_label": "Short",
            "feedback": "Good pacing.",
        },
    }

    with (
        patch.object(speech_service, "is_available", return_value=True),
        patch.object(speech_service, "process_audio", return_value=mock_speech),
    ):
        resp = await client.post(
            f"/api/v1/interviews/{sid}/questions/{qid}/answers/audio",
            files={"audio": ("answer.webm", b"fake-webm-data", "audio/webm;codecs=opus")},
        )

    assert resp.status_code == 200
    body = resp.json()
    assert body["transcript"] == mock_speech["transcript"]
    assert body["speech_metrics"]["words_per_minute"] == 144.0
    assert "overall_score" in body
    assert "feedback" in body

    # Check session telemetry updated
    stored_session = interview_session_manager.get_session(sid)
    assert stored_session is not None
    assert stored_session["answers"][qid]["speech_metrics"] == mock_speech["speech_metrics"]
    assert stored_session["multimodal_telemetry"]["speaking_pace_wpm"] == 144.0
    assert stored_session["multimodal_telemetry"]["filler_words_count"] == 2
    assert stored_session["multimodal_telemetry"]["speech_delivery_score"] == 91.0

    # Existing text answers route still works unchanged
    qid2 = session["questions"][1]["id"]
    text_resp = await client.post(
        f"/api/v1/interviews/{sid}/questions/{qid2}/answers",
        json={"answer_text": "We partition indexes by tenant id and use read replicas."},
    )
    assert text_resp.status_code == 200
    assert "speech_metrics" not in text_resp.json()


async def test_audio_answer_endpoint_error_status_codes(client):
    # 404 unknown interview
    resp_404 = await client.post(
        "/api/v1/interviews/unknown-session/questions/q1/answers/audio",
        files={"audio": ("answer.webm", b"123", "audio/webm")},
    )
    assert resp_404.status_code == 404

    create_resp = await client.post(
        "/api/v1/interviews/",
        json={"job_role": "Backend Engineer", "candidate_name": "Test"},
    )
    sid = create_resp.json()["id"]

    # 503 when unavailable
    with patch.object(speech_service, "is_available", return_value=False):
        resp_503 = await client.post(
            f"/api/v1/interviews/{sid}/questions/q1/answers/audio",
            files={"audio": ("answer.webm", b"123", "audio/webm")},
        )
        assert resp_503.status_code == 503
        assert resp_503.json()["speech_available"] is False

    with patch.object(speech_service, "is_available", return_value=True):
        # 415 unsupported type
        resp_415 = await client.post(
            f"/api/v1/interviews/{sid}/questions/q1/answers/audio",
            files={"audio": ("answer.ogg", b"123", "application/ogg")},
        )
        assert resp_415.status_code == 415

        # 413 > 15 MB
        oversized = b"a" * (15 * 1024 * 1024 + 1024)
        resp_413 = await client.post(
            f"/api/v1/interviews/{sid}/questions/q1/answers/audio",
            files={"audio": ("big.webm", oversized, "audio/webm")},
        )
        assert resp_413.status_code == 413

        # 422 no_speech (< 2 words)
        with patch.object(
            speech_service,
            "process_audio",
            return_value={
                "transcript": "um",
                "language": "en",
                "duration_seconds": 1.0,
                "speech_metrics": {},
            },
        ):
            resp_422 = await client.post(
                f"/api/v1/interviews/{sid}/questions/q1/answers/audio",
                files={"audio": ("short.webm", b"123", "audio/webm")},
            )
            assert resp_422.status_code == 422
            assert resp_422.json()["code"] == "no_speech"
