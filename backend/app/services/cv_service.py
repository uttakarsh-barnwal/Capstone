"""
app/services/cv_service.py
──────────────────────────
Server-side Computer Vision orchestration and per-interview telemetry aggregation.

Responsibilities:
  - Guarded import of computer_vision.frame_analyzer (degrades gracefully if
    opencv / mediapipe are not installed).
  - Thread-safe per-interview aggregation state (stored here, NOT on the session dict).
  - Session-cumulative running means for eye_contact_ratio, attentiveness_score,
    and head_pose_stability.
  - Rolling 30-frame window for live UI metrics, including live head-pose stability
    computed from yaw/pitch standard deviation.
  - Debounced episode counting for gaze_anomalies_count and multiple_faces_detected.
"""
from __future__ import annotations

import logging
import math
import sys
import threading
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Deque, Dict, Optional

from app.services.interview_service import interview_session_manager

logger = logging.getLogger(__name__)

# ─── Module Constants ─────────────────────────────────────────────────────────

ROLLING_WINDOW_SIZE: int = 30
GAZE_ANOMALY_CONSECUTIVE_THRESHOLD: int = 3
MULTI_FACE_CONSECUTIVE_THRESHOLD: int = 2
HEAD_POSE_STD_DIVISOR: float = 15.0

# ─── Guarded Import of computer_vision.frame_analyzer ─────────────────────────

_analyze_frame_fn = None

try:
    repo_root = Path(__file__).resolve().parent.parent.parent.parent
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from computer_vision.frame_analyzer import analyze_frame as _analyze_frame_fn
    CV_AVAILABLE = True
except Exception as exc:
    logger.warning("Computer vision module unavailable: %s", exc)
    _analyze_frame_fn = None
    CV_AVAILABLE = False


# ─── Per-Interview Aggregation State ──────────────────────────────────────────

@dataclass
class _SessionCVState:
    frame_count: int = 0
    eye_contact_sum: float = 0.0
    attentiveness_sum: float = 0.0
    head_pose_stability_sum: float = 0.0

    # Debounce tracking for gaze anomalies
    gaze_streak: int = 0
    in_gaze_episode: bool = False
    gaze_anomalies_count: int = 0

    # Debounce tracking for multiple faces
    multi_face_streak: int = 0
    in_multi_face_episode: bool = False
    multiple_faces_detected: int = 0

    # Rolling window of recent yaw/pitch angles for live stability
    recent_poses: Deque[tuple[float, float]] = field(
        default_factory=lambda: deque(maxlen=ROLLING_WINDOW_SIZE)
    )


_state_lock = threading.Lock()
_session_states: Dict[str, _SessionCVState] = {}


def is_available() -> bool:
    """Return True if computer_vision.frame_analyzer imported cleanly."""
    return bool(CV_AVAILABLE and _analyze_frame_fn is not None)


def reset(interview_id: str) -> None:
    """Clear aggregated CV state for an interview session."""
    with _state_lock:
        _session_states.pop(str(interview_id), None)


def _std_dev(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    mean = sum(values) / len(values)
    variance = sum((v - mean) ** 2 for v in values) / len(values)
    return math.sqrt(variance)


def analyze_and_aggregate(interview_id: str, image_bytes: bytes) -> Dict[str, Any]:
    """
    Analyze a single frame and update session-level CV aggregates + telemetry.

    Raises:
        RuntimeError: if CV dependencies are unavailable.
        ValueError: if image_bytes cannot be decoded.
    """
    if not is_available() or _analyze_frame_fn is None:
        raise RuntimeError("Computer vision dependencies are not installed.")

    frame_result = _analyze_frame_fn(image_bytes)
    sid = str(interview_id)

    with _state_lock:
        state = _session_states.get(sid)
        if state is None:
            state = _SessionCVState()
            _session_states[sid] = state

        state.frame_count += 1
        state.eye_contact_sum += float(frame_result["eye_contact_ratio"])
        state.attentiveness_sum += float(frame_result["attentiveness_score"])
        state.head_pose_stability_sum += float(frame_result["head_pose_stability"])

        # Rolling window for live head-pose stability
        if frame_result["face_detected"]:
            pose = frame_result["head_pose"]
            state.recent_poses.append((float(pose["yaw"]), float(pose["pitch"])))

        if len(state.recent_poses) >= 2:
            yaws = [p[0] for p in state.recent_poses]
            pitches = [p[1] for p in state.recent_poses]
            combined_std = (_std_dev(yaws) + _std_dev(pitches)) / 2.0
            clamped_ratio = max(0.0, min(1.0, combined_std / HEAD_POSE_STD_DIVISOR))
            live_head_stability = round(100.0 * (1.0 - clamped_ratio), 1)
        else:
            live_head_stability = round(float(frame_result["head_pose_stability"]), 1)

        # Debounced episode counting: gaze anomaly (>= 3 consecutive frames)
        if frame_result["gaze_anomaly"]:
            state.gaze_streak += 1
            if not state.in_gaze_episode and state.gaze_streak >= GAZE_ANOMALY_CONSECUTIVE_THRESHOLD:
                state.in_gaze_episode = True
                state.gaze_anomalies_count += 1
        else:
            state.gaze_streak = 0
            state.in_gaze_episode = False

        # Debounced episode counting: multiple faces (>= 2 consecutive frames)
        if int(frame_result["faces_count"]) > 1:
            state.multi_face_streak += 1
            if not state.in_multi_face_episode and state.multi_face_streak >= MULTI_FACE_CONSECUTIVE_THRESHOLD:
                state.in_multi_face_episode = True
                state.multiple_faces_detected += 1
        else:
            state.multi_face_streak = 0
            state.in_multi_face_episode = False

        telemetry_patch = {
            "eye_contact_ratio": round(state.eye_contact_sum / state.frame_count, 1),
            "attentiveness_score": round(state.attentiveness_sum / state.frame_count, 1),
            "head_pose_stability": round(state.head_pose_stability_sum / state.frame_count, 1),
            "gaze_anomalies_count": int(state.gaze_anomalies_count),
            "multiple_faces_detected": int(state.multiple_faces_detected),
        }

    updated_telemetry = interview_session_manager.update_multimodal(sid, telemetry_patch)

    live_metrics = {
        "eye_contact_ratio": round(float(frame_result["eye_contact_ratio"]), 1),
        "attentiveness_score": round(float(frame_result["attentiveness_score"]), 1),
        "head_pose_stability": live_head_stability,
        "eyes_closed": bool(frame_result["eyes_closed"]),
        "faces_count": int(frame_result["faces_count"]),
    }

    return {
        "status": "ok",
        "frame": frame_result,
        "live": live_metrics,
        "telemetry": updated_telemetry,
    }
