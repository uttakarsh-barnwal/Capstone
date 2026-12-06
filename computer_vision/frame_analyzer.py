"""
computer_vision/frame_analyzer.py
─────────────────────────────────
Stateless per-frame Computer Vision analyzer using OpenCV and MediaPipe Face Mesh.

Computes:
  - face_detected, faces_count, multiple_faces_detected
  - eye_contact_ratio (0-100): gaze-on-camera score from iris landmarks (468-477)
    relative to horizontal eye corners (33/133 and 362/263).
  - head_pose ({yaw, pitch, roll} in degrees) via cv2.solvePnP on 6 facial landmarks.
  - head_pose_stability (0-100): 100 when frontal, falling linearly with |yaw| and |pitch|.
  - eyes_closed (bool): Eye Aspect Ratio (EAR) below EYE_CLOSED_EAR_THRESHOLD.
  - attentiveness_score (0-100): weighted combination of eye contact, head-pose stability,
    and open-eye state.
  - gaze_anomaly (bool): True when no face is detected, eye_contact_ratio is below
    GAZE_ANOMALY_EYE_CONTACT_THRESHOLD, or |yaw| exceeds GAZE_ANOMALY_YAW_THRESHOLD.
"""
from __future__ import annotations

import math
import threading
from typing import Any, Dict, Tuple

import numpy as np

try:
    import cv2
    import mediapipe as mp
except ImportError as exc:
    raise ImportError(
        "computer_vision.frame_analyzer requires 'opencv-python-headless' (or 'opencv-python') "
        "and 'mediapipe' to be installed."
    ) from exc

# ─── Module Constants & Thresholds ────────────────────────────────────────────

EYE_CLOSED_EAR_THRESHOLD: float = 0.20
GAZE_ANOMALY_EYE_CONTACT_THRESHOLD: float = 55.0
GAZE_ANOMALY_YAW_THRESHOLD: float = 22.0
HEAD_POSE_YAW_PENALTY_MAX: float = 45.0
HEAD_POSE_PITCH_PENALTY_MAX: float = 35.0
IRIS_MAX_HORIZONTAL_DEVIATION: float = 0.32

# Generic 3D face model coordinates (mm) for 6 fixed MediaPipe landmarks:
# Nose tip (1), Chin (152), Left eye outer (263), Right eye outer (33),
# Left mouth corner (287), Right mouth corner (57)
_MODEL_POINTS_3D = np.array(
    [
        (0.0, 0.0, 0.0),          # Nose tip
        (0.0, -330.0, -65.0),     # Chin
        (-225.0, 170.0, -135.0),  # Left eye outer corner
        (225.0, 170.0, -135.0),   # Right eye outer corner
        (-150.0, -150.0, -125.0), # Left mouth corner
        (150.0, -150.0, -125.0),  # Right mouth corner
    ],
    dtype=np.float64,
)
_POSE_LANDMARK_INDICES = (1, 152, 263, 33, 287, 57)

# ─── Lazy Thread-Safe FaceMesh Singleton ──────────────────────────────────────

_face_mesh_lock = threading.Lock()
_face_mesh_instance = None


def _get_face_mesh():
    """Return a lazily initialized, thread-safe MediaPipe FaceMesh singleton."""
    global _face_mesh_instance
    if _face_mesh_instance is None:
        with _face_mesh_lock:
            if _face_mesh_instance is None:
                _face_mesh_instance = mp.solutions.face_mesh.FaceMesh(
                    static_image_mode=True,
                    max_num_faces=2,
                    refine_landmarks=True,
                    min_detection_confidence=0.5,
                )
    return _face_mesh_instance


# ─── Geometry Helpers ─────────────────────────────────────────────────────────

def _clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return float(max(low, min(high, value)))


def _dist_2d(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    return float(math.hypot(p1[0] - p2[0], p1[1] - p2[1]))


def _compute_eye_aspect_ratio(landmarks: Any, w: int, h: int) -> float:
    """Compute average Eye Aspect Ratio (EAR) across both eyes."""
    def pt(idx: int) -> Tuple[float, float]:
        lm = landmarks[idx]
        return (lm.x * w, lm.y * h)

    # Right eye: corners (33, 133), vertical pairs (159, 145) & (158, 153)
    r_horiz = _dist_2d(pt(33), pt(133))
    r_v1 = _dist_2d(pt(159), pt(145))
    r_v2 = _dist_2d(pt(158), pt(153))
    r_ear = (r_v1 + r_v2) / (2.0 * r_horiz) if r_horiz > 1e-6 else 0.0

    # Left eye: corners (362, 263), vertical pairs (386, 374) & (385, 380)
    l_horiz = _dist_2d(pt(362), pt(263))
    l_v1 = _dist_2d(pt(386), pt(374))
    l_v2 = _dist_2d(pt(385), pt(380))
    l_ear = (l_v1 + l_v2) / (2.0 * l_horiz) if l_horiz > 1e-6 else 0.0

    return float((r_ear + l_ear) / 2.0)


def _compute_eye_contact_ratio(landmarks: Any, w: int, h: int) -> float:
    """
    Compute per-frame gaze-on-camera score (0-100) using refined iris landmarks (468-477).

    Landmarks 468..472 correspond to the right iris (center 468) within corners (33, 133).
    Landmarks 473..477 correspond to the left iris (center 473) within corners (362, 263).
    Horizontal centering ratio t=0.5 indicates direct forward gaze; deviation from 0.5
    reduces the score linearly down to 0.
    """
    if len(landmarks) < 478:
        return 75.0

    def iris_centering(iris_indices: Tuple[int, ...], corner_a_idx: int, corner_b_idx: int) -> float:
        ix = sum(landmarks[i].x for i in iris_indices) / len(iris_indices) * w
        iy = sum(landmarks[i].y for i in iris_indices) / len(iris_indices) * h
        ax, ay = landmarks[corner_a_idx].x * w, landmarks[corner_a_idx].y * h
        bx, by = landmarks[corner_b_idx].x * w, landmarks[corner_b_idx].y * h

        dx, dy = bx - ax, by - ay
        seg_len_sq = dx * dx + dy * dy
        if seg_len_sq < 1e-6:
            return 0.5
        t = ((ix - ax) * dx + (iy - ay) * dy) / seg_len_sq
        return abs(t - 0.5)

    r_dev = iris_centering((468, 469, 470, 471, 472), 33, 133)
    l_dev = iris_centering((473, 474, 475, 476, 477), 362, 263)
    avg_dev = (r_dev + l_dev) / 2.0

    score = 100.0 * (1.0 - min(1.0, avg_dev / IRIS_MAX_HORIZONTAL_DEVIATION))
    return round(_clamp(score), 1)


def _compute_head_pose(landmarks: Any, w: int, h: int) -> Tuple[float, float, float]:
    """Estimate (yaw, pitch, roll) in degrees using cv2.solvePnP."""
    image_points = np.array(
        [(landmarks[idx].x * w, landmarks[idx].y * h) for idx in _POSE_LANDMARK_INDICES],
        dtype=np.float64,
    )
    focal_length = float(w)
    center = (w / 2.0, h / 2.0)
    camera_matrix = np.array(
        [
            [focal_length, 0.0, center[0]],
            [0.0, focal_length, center[1]],
            [0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    dist_coeffs = np.zeros((4, 1), dtype=np.float64)

    success, rotation_vec, translation_vec = cv2.solvePnP(
        _MODEL_POINTS_3D,
        image_points,
        camera_matrix,
        dist_coeffs,
        flags=cv2.SOLVEPNP_ITERATIVE,
    )
    if not success:
        return (0.0, 0.0, 0.0)

    rmat, _ = cv2.Rodrigues(rotation_vec)
    proj_matrix = np.hstack((rmat, translation_vec))
    _, _, _, _, _, _, euler_angles = cv2.decomposeProjectionMatrix(proj_matrix)

    pitch = float(euler_angles[0, 0])
    yaw = float(euler_angles[1, 0])
    roll = float(euler_angles[2, 0])

    # Normalize angles to [-90, 90] around frontal orientation
    def norm_angle(a: float) -> float:
        while a > 90.0:
            a -= 180.0
        while a < -90.0:
            a += 180.0
        return round(a, 1)

    return (norm_angle(yaw), norm_angle(pitch), norm_angle(roll))


# ─── Public API ───────────────────────────────────────────────────────────────

def analyze_frame(image_bytes: bytes) -> Dict[str, Any]:
    """
    Analyze a single encoded image frame (JPEG/PNG bytes) and return CV telemetry.

    Stateless per call. Raises ValueError if image_bytes cannot be decoded.
    Zero faces is a normal result (face_detected=False, faces_count=0, gaze_anomaly=True).
    """
    if not image_bytes:
        raise ValueError("Empty image payload.")

    np_buf = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(np_buf, cv2.IMREAD_COLOR)
    if frame is None or frame.size == 0:
        raise ValueError("Unable to decode image bytes.")

    h, w = frame.shape[:2]
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    face_mesh = _get_face_mesh()
    with _face_mesh_lock:
        results = face_mesh.process(rgb_frame)

    face_landmarks_list = results.multi_face_landmarks or []
    faces_count = int(len(face_landmarks_list))

    if faces_count == 0:
        return {
            "face_detected": False,
            "faces_count": 0,
            "multiple_faces_detected": False,
            "eye_contact_ratio": 0.0,
            "attentiveness_score": 0.0,
            "head_pose": {"yaw": 0.0, "pitch": 0.0, "roll": 0.0},
            "head_pose_stability": 0.0,
            "eyes_closed": False,
            "gaze_anomaly": True,
        }

    primary_landmarks = face_landmarks_list[0].landmark

    ear = _compute_eye_aspect_ratio(primary_landmarks, w, h)
    eyes_closed = bool(ear < EYE_CLOSED_EAR_THRESHOLD)

    eye_contact_ratio = 0.0 if eyes_closed else _compute_eye_contact_ratio(primary_landmarks, w, h)

    yaw, pitch, roll = _compute_head_pose(primary_landmarks, w, h)
    pose_penalty = min(
        1.0,
        0.6 * (abs(yaw) / HEAD_POSE_YAW_PENALTY_MAX)
        + 0.4 * (abs(pitch) / HEAD_POSE_PITCH_PENALTY_MAX),
    )
    head_pose_stability = round(_clamp(100.0 * (1.0 - pose_penalty)), 1)

    # Attentiveness combines eye contact (55%) and head-pose stability (45%);
    # closed eyes cap attentiveness to 25% of head-pose stability.
    if eyes_closed:
        attentiveness_score = round(_clamp(0.25 * head_pose_stability), 1)
    else:
        attentiveness_score = round(
            _clamp(0.55 * eye_contact_ratio + 0.45 * head_pose_stability),
            1,
        )

    gaze_anomaly = bool(
        eyes_closed
        or eye_contact_ratio < GAZE_ANOMALY_EYE_CONTACT_THRESHOLD
        or abs(yaw) > GAZE_ANOMALY_YAW_THRESHOLD
    )

    return {
        "face_detected": True,
        "faces_count": faces_count,
        "multiple_faces_detected": bool(faces_count > 1),
        "eye_contact_ratio": float(eye_contact_ratio),
        "attentiveness_score": float(attentiveness_score),
        "head_pose": {
            "yaw": float(yaw),
            "pitch": float(pitch),
            "roll": float(roll),
        },
        "head_pose_stability": float(head_pose_stability),
        "eyes_closed": bool(eyes_closed),
        "gaze_anomaly": gaze_anomaly,
    }
