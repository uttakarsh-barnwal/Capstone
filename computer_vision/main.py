"""
Smart Interview Platform - Computer Vision Desktop Demo
──────────────────────────────────────────────────────
Thin webcam demo that passes each captured frame to `frame_analyzer.analyze_frame`
and renders the returned telemetry onto the preview window.

To use:
    pip install -r requirements.txt
    python main.py
"""
from __future__ import annotations

import cv2

from frame_analyzer import analyze_frame


def run_demo() -> None:
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Could not open webcam")
        return

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Could not read frame")
                break

            ok, encoded = cv2.imencode(".jpg", frame)
            if ok:
                metrics = analyze_frame(encoded.tobytes())
                if metrics["face_detected"]:
                    status = (
                        f"EYE CONTACT: {metrics['eye_contact_ratio']:.0f}% | "
                        f"ATTENTIVE: {metrics['attentiveness_score']:.0f}% | "
                        f"YAW: {metrics['head_pose']['yaw']:.1f}deg"
                    )
                    color = (0, 0, 255) if metrics["gaze_anomaly"] else (0, 255, 0)
                else:
                    status = "NO FACE DETECTED"
                    color = (0, 0, 255)

                cv2.putText(
                    frame,
                    status,
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    color,
                    2,
                )

            cv2.imshow("Smart Interview - CV Telemetry", frame)

            # Press Q to quit
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    run_demo()
