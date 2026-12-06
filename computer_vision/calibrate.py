"""
computer_vision/calibrate.py
────────────────────────────
Standalone webcam calibration script (NOT imported by the backend app).

Runs 3 guided 10-second phases at ~0.5s intervals:
  1. "look at camera"
  2. "look away"
  3. "close eyes"

Prints per-sample metrics, per-phase means, current frame_analyzer.py
thresholds, and flags any phase whose mean contradicts expectation.

Usage:
    python calibrate.py
"""
from __future__ import annotations

import time
from typing import Dict, List

import cv2

from frame_analyzer import (
    EYE_CLOSED_EAR_THRESHOLD,
    GAZE_ANOMALY_EYE_CONTACT_THRESHOLD,
    GAZE_ANOMALY_YAW_THRESHOLD,
    HEAD_POSE_PITCH_PENALTY_MAX,
    HEAD_POSE_YAW_PENALTY_MAX,
    IRIS_MAX_HORIZONTAL_DEVIATION,
    analyze_frame,
)

PHASE_DURATION_SECONDS = 10.0
SAMPLE_INTERVAL_SECONDS = 0.5

PHASES = [
    ("look at camera", "Look directly into the webcam lens."),
    ("look away", "Turn your head / gaze noticeably away from the camera."),
    ("close eyes", "Keep your eyes closed while facing the camera."),
]


def _run_phase(cap: cv2.VideoCapture, phase_name: str, instruction: str) -> List[Dict]:
    print(f"\n=== PHASE: {phase_name.upper()} ({PHASE_DURATION_SECONDS:.0f}s) ===")
    print(f"Instruction: {instruction}")
    time.sleep(1.5)

    samples: List[Dict] = []
    start = time.monotonic()
    next_sample = start

    while True:
        now = time.monotonic()
        elapsed = now - start
        if elapsed >= PHASE_DURATION_SECONDS:
            break

        ret, frame = cap.read()
        if not ret:
            print("Warning: failed to read webcam frame.")
            time.sleep(0.1)
            continue

        if now >= next_sample:
            next_sample += SAMPLE_INTERVAL_SECONDS
            ok, encoded = cv2.imencode(".jpg", frame)
            if ok:
                res = analyze_frame(encoded.tobytes())
                samples.append(res)
                hp = res["head_pose"]
                print(
                    f"[{elapsed:4.1f}s] eye_contact={res['eye_contact_ratio']:5.1f} "
                    f"attentiveness={res['attentiveness_score']:5.1f} "
                    f"yaw={hp['yaw']:5.1f} pitch={hp['pitch']:5.1f} roll={hp['roll']:5.1f} "
                    f"eyes_closed={str(res['eyes_closed']):5s} "
                    f"gaze_anomaly={str(res['gaze_anomaly']):5s} "
                    f"faces={res['faces_count']}"
                )

    return samples


def main() -> None:
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam (device 0).")
        return

    phase_results: Dict[str, List[Dict]] = {}
    try:
        for name, instruction in PHASES:
            phase_results[name] = _run_phase(cap, name, instruction)
    finally:
        cap.release()

    print("\n=== CALIBRATION SUMMARY ===")
    for name, samples in phase_results.items():
        if not samples:
            print(f"{name}: NO SAMPLES COLLECTED")
            continue

        n = len(samples)
        mean_eye = sum(s["eye_contact_ratio"] for s in samples) / n
        mean_att = sum(s["attentiveness_score"] for s in samples) / n
        mean_yaw = sum(abs(s["head_pose"]["yaw"]) for s in samples) / n
        eyes_closed_rate = sum(1 for s in samples if s["eyes_closed"]) / n
        anomaly_rate = sum(1 for s in samples if s["gaze_anomaly"]) / n

        print(
            f"{name:16s} | n={n:2d} | mean_eye_contact={mean_eye:5.1f} | "
            f"mean_attentiveness={mean_att:5.1f} | mean_|yaw|={mean_yaw:4.1f} | "
            f"eyes_closed_rate={eyes_closed_rate*100:5.1f}% | "
            f"gaze_anomaly_rate={anomaly_rate*100:5.1f}%"
        )

        if name == "look at camera":
            if mean_eye <= GAZE_ANOMALY_EYE_CONTACT_THRESHOLD or anomaly_rate > 0.25:
                print(
                    f"  [FLAG] '{name}' expected high eye_contact (>{GAZE_ANOMALY_EYE_CONTACT_THRESHOLD}) "
                    f"and low anomaly rate; got mean_eye={mean_eye:.1f}, anomaly_rate={anomaly_rate*100:.1f}%."
                )
        elif name == "look away":
            if anomaly_rate < 0.60:
                print(
                    f"  [FLAG] '{name}' expected gaze_anomaly to trigger (>=60%); "
                    f"got {anomaly_rate*100:.1f}%."
                )
        elif name == "close eyes":
            if eyes_closed_rate < 0.60 or anomaly_rate < 0.60:
                print(
                    f"  [FLAG] '{name}' expected eyes_closed and gaze_anomaly to trigger (>=60%); "
                    f"got eyes_closed={eyes_closed_rate*100:.1f}%, anomaly={anomaly_rate*100:.1f}%."
                )

    print("\n=== CURRENT THRESHOLDS (frame_analyzer.py) ===")
    print(f"EYE_CLOSED_EAR_THRESHOLD         = {EYE_CLOSED_EAR_THRESHOLD}")
    print(f"GAZE_ANOMALY_EYE_CONTACT_THRESHOLD = {GAZE_ANOMALY_EYE_CONTACT_THRESHOLD}")
    print(f"GAZE_ANOMALY_YAW_THRESHOLD       = {GAZE_ANOMALY_YAW_THRESHOLD}")
    print(f"HEAD_POSE_YAW_PENALTY_MAX        = {HEAD_POSE_YAW_PENALTY_MAX}")
    print(f"HEAD_POSE_PITCH_PENALTY_MAX      = {HEAD_POSE_PITCH_PENALTY_MAX}")
    print(f"IRIS_MAX_HORIZONTAL_DEVIATION  = {IRIS_MAX_HORIZONTAL_DEVIATION}")


if __name__ == "__main__":
    main()
