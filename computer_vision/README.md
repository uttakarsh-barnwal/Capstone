# Computer Vision Module (`/computer_vision`)

Real-time facial landmark, iris gaze, head-pose, and eye-aspect-ratio (EAR) analysis using OpenCV and MediaPipe Face Mesh (`mp.solutions.face_mesh`).

## Files
- `frame_analyzer.py`: Stateless `analyze_frame(image_bytes: bytes) -> dict` used by the FastAPI backend (`backend/app/services/cv_service.py`) and the desktop demo.
- `main.py`: Thin desktop webcam demo (`python main.py`, press `Q` to quit).
- `calibrate.py`: Guided 3-phase webcam calibration script (`"look at camera"`, `"look away"`, `"close eyes"`, 10s each at 0.5s intervals) that prints per-sample metrics, per-phase means, and flags threshold contradictions. (Import-verified; live webcam calibration requires a physical camera and human subject, so default thresholds in `frame_analyzer.py` were kept unchanged.)

## Dependencies Note
- `requirements.txt` keeps `opencv-python` (with GUI support) so `cv2.imshow` in `main.py` works on desktop.
- For headless server deployment (`backend/requirements-ml.txt`), `opencv-python-headless` is used instead.
- `mediapipe==0.10.21` (which retains `mp.solutions.face_mesh`) requires `numpy<2` (`numpy==1.26.4`). If installing alongside `backend/requirements.txt` (which pins `numpy==2.2.0`), `pip check` will report a numpy version conflict unless `numpy` is pinned to `<2` (e.g. `numpy==1.26.4`).
