"""
tests/test_speech_integration.py
────────────────────────────────
Optional real-audio end-to-end integration test (no mocks).

Skipped automatically unless:
  1. faster_whisper is installed, AND
  2. SPEECH_TEST_AUDIO env var points to an existing readable audio file (.wav/.webm/.mp3/.m4a).
"""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import pytest

from app.services.interview_service import interview_session_manager

_HAS_FASTER_WHISPER = importlib.util.find_spec("faster_whisper") is not None
_AUDIO_PATH_STR = os.getenv("SPEECH_TEST_AUDIO", "").strip()
_AUDIO_PATH = Path(_AUDIO_PATH_STR) if _AUDIO_PATH_STR else None
_HAS_SAMPLE_AUDIO = bool(_AUDIO_PATH and _AUDIO_PATH.is_file())


@pytest.mark.skipif(
    not (_HAS_FASTER_WHISPER and _HAS_SAMPLE_AUDIO),
    reason="Requires faster_whisper installed and SPEECH_TEST_AUDIO pointing to a real audio file.",
)
async def test_real_audio_transcription_endpoint(client):
    assert _AUDIO_PATH is not None
    ext = _AUDIO_PATH.suffix.lower()
    mime_map = {
        ".wav": "audio/wav",
        ".webm": "audio/webm",
        ".mp3": "audio/mpeg",
        ".m4a": "audio/mp4",
    }
    mime_type = mime_map.get(ext, "audio/wav")

    create_resp = await client.post(
        "/api/v1/interviews/",
        json={"job_role": "Backend Engineer", "candidate_name": "Integration Test"},
    )
    assert create_resp.status_code == 201
    session = create_resp.json()
    sid = session["id"]
    qid = session["questions"][0]["id"]

    resp = await client.post(
        f"/api/v1/interviews/{sid}/questions/{qid}/answers/audio",
        files={"audio": (_AUDIO_PATH.name, _AUDIO_PATH.read_bytes(), mime_type)},
    )
    if resp.status_code == 503:
        pytest.skip("Whisper model could not be loaded in this environment.")

    assert resp.status_code == 200
    body = resp.json()
    assert len(body["transcript"].strip()) > 0
    assert body["speech_metrics"]["words_per_minute"] > 0

    telemetry = interview_session_manager.get_session(sid)["multimodal_telemetry"]
    assert telemetry["speaking_pace_wpm"] > 0
    assert telemetry["filler_words_count"] >= 0
    assert telemetry["speech_delivery_score"] is not None
