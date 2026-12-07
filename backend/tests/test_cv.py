"""
tests/test_cv.py
────────────────
Unit and integration tests for server-side computer vision analysis:
  - computer_vision.frame_analyzer (skipped if mediapipe/cv2 not installed)
  - app.services.cv_service aggregation, debouncing, and reset
  - /api/v1/interviews/{id}/multimodal/frame, /capabilities, and /multimodal
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from app.services import cv_service
from app.services.interview_service import interview_session_manager

HAS_MEDIAPIPE = (
    importlib.util.find_spec("mediapipe") is not None
    and importlib.util.find_spec("cv2") is not None
)


def _make_frame_result(
    *,
    face_detected: bool = True,
    faces_count: int = 1,
    eye_contact_ratio: float = 90.0,
    attentiveness_score: float = 88.0,
    head_pose_stability: float = 92.0,
    yaw: float = 2.0,
    pitch: float = 1.0,
    roll: float = 0.0,
    eyes_closed: bool = False,
    gaze_anomaly: bool = False,
) -> dict:
    return {
        "face_detected": face_detected,
        "faces_count": faces_count,
        "multiple_faces_detected": faces_count > 1,
        "eye_contact_ratio": eye_contact_ratio,
        "attentiveness_score": attentiveness_score,
        "head_pose": {"yaw": yaw, "pitch": pitch, "roll": roll},
        "head_pose_stability": head_pose_stability,
        "eyes_closed": eyes_closed,
        "gaze_anomaly": gaze_anomaly,
    }


# ─── 1. frame_analyzer Unit Tests ─────────────────────────────────────────────

@pytest.mark.skipif(not HAS_MEDIAPIPE, reason="mediapipe/cv2 not installed in this environment")
def test_analyze_frame_garbage_bytes_raises_value_error():
    from computer_vision.frame_analyzer import analyze_frame

    with pytest.raises(ValueError):
        analyze_frame(b"not-a-valid-image-payload")


@pytest.mark.skipif(not HAS_MEDIAPIPE, reason="mediapipe/cv2 not installed in this environment")
def test_analyze_frame_blank_image_returns_no_face():
    import cv2
    import numpy as np
    from computer_vision.frame_analyzer import analyze_frame

    blank = np.zeros((240, 320, 3), dtype=np.uint8)
    ok, encoded = cv2.imencode(".jpg", blank)
    assert ok
    result = analyze_frame(encoded.tobytes())
    assert result["face_detected"] is False
    assert result["faces_count"] == 0
    assert result["eye_contact_ratio"] == 0.0
    assert result["gaze_anomaly"] is True


@pytest.mark.skipif(not HAS_MEDIAPIPE, reason="mediapipe/cv2 not installed in this environment")
def test_analyze_frame_real_face_fixture():
    from computer_vision.frame_analyzer import analyze_frame

    fixture_path = Path(__file__).resolve().parent / "fixtures" / "face_cc0.jpg"
    assert fixture_path.exists(), f"Missing face fixture at {fixture_path}"

    result = analyze_frame(fixture_path.read_bytes())
    assert result["face_detected"] is True
    assert result["faces_count"] == 1
    assert result["multiple_faces_detected"] is False
    assert 0.0 <= result["eye_contact_ratio"] <= 100.0
    assert 0.0 <= result["attentiveness_score"] <= 100.0
    assert 0.0 <= result["head_pose_stability"] <= 100.0
    assert set(result["head_pose"].keys()) == {"yaw", "pitch", "roll"}
    assert type(result["face_detected"]) is bool
    assert type(result["faces_count"]) is int
    assert type(result["eye_contact_ratio"]) is float
    # Ensure all nested values are JSON-serializable native Python types
    serialized = json.dumps(result)
    assert isinstance(serialized, str)


@pytest.mark.skip(reason="No two-face CC0 fixture committed in backend/tests/fixtures/")
def test_analyze_frame_two_faces():
    pass


# ─── 2. cv_service Aggregator & Debounce Tests ────────────────────────────────

def test_cv_service_gaze_debounce_and_reset():
    session = interview_session_manager.create_session(job_role="Backend Engineer")
    sid = session["id"]
    cv_service.reset(sid)

    normal = _make_frame_result(gaze_anomaly=False)
    anomalous = _make_frame_result(gaze_anomaly=True, eye_contact_ratio=20.0)

    def feed(frame_dict: dict) -> dict:
        with (
            patch.object(cv_service, "CV_AVAILABLE", True),
            patch.object(cv_service, "_analyze_frame_fn", return_value=frame_dict),
        ):
            return cv_service.analyze_and_aggregate(sid, b"dummy")

    # 2 anomalous frames -> 0 episodes
    feed(anomalous)
    res = feed(anomalous)
    assert res["telemetry"]["gaze_anomalies_count"] == 0

    # 3rd consecutive anomalous frame -> 1 episode
    res = feed(anomalous)
    assert res["telemetry"]["gaze_anomalies_count"] == 1

    # 4th, 5th, 6th consecutive anomalous frames -> still 1 episode
    feed(anomalous)
    feed(anomalous)
    res = feed(anomalous)
    assert res["telemetry"]["gaze_anomalies_count"] == 1

    # Recovery frame, then 3 more anomalous frames -> 2 episodes
    feed(normal)
    feed(anomalous)
    feed(anomalous)
    res = feed(anomalous)
    assert res["telemetry"]["gaze_anomalies_count"] == 2

    cv_service.reset(sid)
    res_after_reset = feed(anomalous)
    assert res_after_reset["telemetry"]["gaze_anomalies_count"] == 0


def test_cv_service_multi_face_debounce_and_mean_accumulation():
    session = interview_session_manager.create_session(job_role="Backend Engineer")
    sid = session["id"]
    cv_service.reset(sid)

    one_face = _make_frame_result(faces_count=1, eye_contact_ratio=80.0, attentiveness_score=90.0, head_pose_stability=100.0)
    two_faces = _make_frame_result(faces_count=2, eye_contact_ratio=60.0, attentiveness_score=70.0, head_pose_stability=80.0)

    def feed(frame_dict: dict) -> dict:
        with (
            patch.object(cv_service, "CV_AVAILABLE", True),
            patch.object(cv_service, "_analyze_frame_fn", return_value=frame_dict),
        ):
            return cv_service.analyze_and_aggregate(sid, b"dummy")

    # 1 multi-face frame -> 0 events
    res = feed(two_faces)
    assert res["telemetry"]["multiple_faces_detected"] == 0

    # 2nd consecutive multi-face frame -> 1 event
    res = feed(two_faces)
    assert res["telemetry"]["multiple_faces_detected"] == 1

    # Mean across [80, 60] = 70.0, [90, 70] -> wait: both were two_faces (60, 70, 80)
    res = feed(one_face)
    assert res["telemetry"]["multiple_faces_detected"] == 1
    # Mean of [60, 60, 80] = 66.7, [70, 70, 90] = 76.7, [80, 80, 100] = 86.7
    assert res["telemetry"]["eye_contact_ratio"] == 66.7
    assert res["telemetry"]["attentiveness_score"] == 76.7
    assert res["telemetry"]["head_pose_stability"] == 86.7

    # Recovery happened on one_face; 2 more multi-face frames -> 2 events
    feed(two_faces)
    res = feed(two_faces)
    assert res["telemetry"]["multiple_faces_detected"] == 2
    cv_service.reset(sid)


# ─── 3. Endpoint Tests ────────────────────────────────────────────────────────

async def test_capabilities_not_captured_by_interview_id(client):
    from app.services import speech_service

    with patch.object(speech_service, "ensure_warmup_started"):
        resp = await client.get("/api/v1/interviews/capabilities")
    assert resp.status_code == 200
    body = resp.json()
    assert "cv_frame_analysis" in body
    assert isinstance(body["cv_frame_analysis"], bool)


async def test_frame_endpoint_success_and_exclude_unset_telemetry(client):
    create_resp = await client.post(
        "/api/v1/interviews/",
        json={"job_role": "Backend Engineer", "candidate_name": "Test"},
    )
    assert create_resp.status_code == 201
    sid = create_resp.json()["id"]
    cv_service.reset(sid)

    mock_frame = _make_frame_result(eye_contact_ratio=91.5, attentiveness_score=89.0, head_pose_stability=94.0)
    with (
        patch.object(cv_service, "CV_AVAILABLE", True),
        patch.object(cv_service, "_analyze_frame_fn", return_value=mock_frame),
    ):
        resp = await client.post(
            f"/api/v1/interviews/{sid}/multimodal/frame",
            files={"frame": ("frame.jpg", b"\xff\xd8\xff\xe0fakejpeg", "image/jpeg")},
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["frame"] == mock_frame
    assert set(data["live"].keys()) == {
        "eye_contact_ratio",
        "attentiveness_score",
        "head_pose_stability",
        "eyes_closed",
        "faces_count",
    }
    assert data["telemetry"]["eye_contact_ratio"] == 91.5

    # Posting non-CV fields only must NOT overwrite server CV fields with defaults
    update_resp = await client.post(
        f"/api/v1/interviews/{sid}/multimodal",
        json={"speaking_pace_wpm": 152.0, "filler_words_count": 1, "tab_switches_count": 0},
    )
    assert update_resp.status_code == 200
    telemetry = update_resp.json()["multimodal_telemetry"]
    assert telemetry["eye_contact_ratio"] == 91.5
    assert telemetry["speaking_pace_wpm"] == 152.0
    cv_service.reset(sid)


async def test_frame_endpoint_error_status_codes(client):
    # 404 on unknown interview id
    resp_404 = await client.post(
        "/api/v1/interviews/nonexistent-id/multimodal/frame",
        files={"frame": ("frame.jpg", b"123", "image/jpeg")},
    )
    assert resp_404.status_code == 404

    create_resp = await client.post(
        "/api/v1/interviews/",
        json={"job_role": "Backend Engineer", "candidate_name": "Test"},
    )
    sid = create_resp.json()["id"]

    # 503 when CV unavailable
    with patch.object(cv_service, "CV_AVAILABLE", False):
        resp_503 = await client.post(
            f"/api/v1/interviews/{sid}/multimodal/frame",
            files={"frame": ("frame.jpg", b"123", "image/jpeg")},
        )
        assert resp_503.status_code == 503
        assert resp_503.json()["cv_available"] is False

    with (
        patch.object(cv_service, "CV_AVAILABLE", True),
        patch.object(cv_service, "_analyze_frame_fn", return_value=_make_frame_result()),
    ):
        # 415 on unsupported media type
        resp_415 = await client.post(
            f"/api/v1/interviews/{sid}/multimodal/frame",
            files={"frame": ("frame.txt", b"hello", "text/plain")},
        )
        assert resp_415.status_code == 415

        # 413 on payload > 300 KB
        oversized = b"a" * (301 * 1024)
        resp_413 = await client.post(
            f"/api/v1/interviews/{sid}/multimodal/frame",
            files={"frame": ("big.jpg", oversized, "image/jpeg")},
        )
        assert resp_413.status_code == 413

    # 422 on ValueError from analyzer
    with (
        patch.object(cv_service, "CV_AVAILABLE", True),
        patch.object(cv_service, "_analyze_frame_fn", side_effect=ValueError("bad image")),
    ):
        resp_422 = await client.post(
            f"/api/v1/interviews/{sid}/multimodal/frame",
            files={"frame": ("bad.jpg", b"garbage", "image/jpeg")},
        )
        assert resp_422.status_code == 422
