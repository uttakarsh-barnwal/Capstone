# Nova AI Backend

> **The central integration layer** for Nova AI — a multimodal student productivity and learning assistant.

Built with **FastAPI + PostgreSQL + SQLAlchemy (async) + scikit-learn**.

---

## Architecture

```
Client (Frontend / Multimodal Modules)
              ↓
    FastAPI Backend (this repo)
              ↓
   ┌──────────┬──────────┬──────────┐
   │ ML Layer │ Services │ Database │
   │(sklearn) │  Layer   │(Postgres)│
   └──────────┴──────────┴──────────┘
```

### Project Structure

```
nova-ai-backend/
├── app/
│   ├── main.py               # FastAPI app, routers, middleware
│   ├── core/                 # Config, security (JWT/bcrypt), exceptions
│   ├── database/             # Async SQLAlchemy engine, session, dependencies
│   ├── models/               # SQLAlchemy ORM models (User, Session, Interaction, Prediction, Document)
│   ├── schemas/              # Pydantic request/response schemas
│   ├── api/routes/           # Route handlers (health, auth, users, sessions, interactions, predictions, documents)
│   ├── services/             # Business logic (auth, session, document, ML, AI)
│   ├── ml/                   # ML pipeline (model, preprocess, scoring, artifacts)
│   └── utils/                # Shared utilities
├── tests/                    # Pytest test suite
├── migrations/               # Alembic migration files
├── Dockerfile                # Multi-stage production Docker build
├── docker-compose.yml        # Local dev environment (API + PostgreSQL)
├── requirements.txt
└── .env.example
```

---

## Quick Start

### Option A — Docker Compose (Recommended)

```bash
# 1. Copy and fill in environment config
cp .env.example .env

# 2. Start everything
docker-compose up --build

# 3. Run migrations (first time only)
docker-compose exec api alembic upgrade head

# API available at: http://localhost:8000
# Swagger UI:       http://localhost:8000/docs
# ReDoc:            http://localhost:8000/redoc
```

To also start pgAdmin (database GUI):
```bash
docker-compose --profile dev up --build
# pgAdmin at: http://localhost:5050 (admin@nova.ai / admin)
```

---

### Option B — Local Development (Python venv)

```bash
# 1. Create virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up environment
cp .env.example .env
# Edit .env with your PostgreSQL credentials

# 4. Run database migrations
alembic upgrade head

# 5. Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## Running Tests

Tests use SQLite in-memory — **no PostgreSQL needed**.

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=term-missing

# Run specific test file
pytest tests/test_predictions.py -v
```

---

## API Reference

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| GET | `/api/v1/health` | No | Liveness check |
| GET | `/api/v1/health/ready` | No | Readiness + DB check |
| POST | `/api/v1/auth/register` | No | Register user |
| POST | `/api/v1/auth/login` | No | Login → JWT |
| GET | `/api/v1/users/me` | Yes | Profile |
| POST | `/api/v1/sessions` | Yes | Start session |
| GET | `/api/v1/sessions` | Yes | List sessions |
| GET | `/api/v1/sessions/{id}` | Yes | Get session |
| PATCH | `/api/v1/sessions/{id}` | Yes | Update session |
| POST | `/api/v1/interactions` | Yes | Log interaction |
| GET | `/api/v1/interactions` | Yes | List interactions |
| POST | `/api/v1/predictions` | Yes | ML prediction |
| GET | `/api/v1/predictions` | Yes | List predictions |
| POST | `/api/v1/documents/upload` | Yes | Upload file |
| GET | `/api/v1/documents` | Yes | List documents |
| GET | `/api/v1/documents/{id}` | Yes | Get document |

**Full interactive docs at `/docs` (Swagger UI)**

---

## ML Pipeline

```
POST /api/v1/predictions
         ↓
    Validate request (Pydantic)
         ↓
    MLService.predict(features, type)
         ↓
    preprocess.extract_features() → numpy vector
         ↓
    Model.predict(vector) → PredictionResult
         ↓
    score_to_label_and_recommendation()
         ↓
    Persist to PostgreSQL
         ↓
    Return structured response
```

### Supported Prediction Types

| Type | Output | Model |
|------|--------|-------|
| `engagement` | Score 0–100, label, recommendation | Heuristic weighted sum (baseline) |
| `productivity` | Score 0–100, label, recommendation | Heuristic weighted sum (baseline) |
| `difficulty` | Label: easy/medium/hard | Rule-based classifier (baseline) |
| `recommendation` | Score 0–100, recommendation | Same as engagement |

> **Note:** These are **prototype baseline models** for the MVP. The architecture supports drop-in replacement with trained sklearn, PyTorch, or HuggingFace models via `app/ml/artifacts/`.

### Replacing a Model

1. Train a model: `model.fit(X_train, y_train)`
2. Save: `joblib.dump(model, "app/ml/artifacts/engagement_model.pkl")`
3. On next startup, the `EngagementModel` automatically loads it.

---

## Integration Guide for Team Members

### AI/LLM Team

Implement `BaseAIService` in `app/services/ai_service.py`:

```python
class YourLLMService(BaseAIService):
    async def generate_response(self, context: AIContext, user_input: str) -> AIResponse:
        # Call OpenAI/Gemini/local LLM here
        ...
```

Register it in `get_ai_service()` and set `LLM_PROVIDER` in `.env`.

### Document Processing Team

After uploading, connect text extraction:
```python
await document_service.set_extracted_text(db, document_id, extracted_text)
await document_service.set_embedding_id(db, document_id, vector_store_id)
```

### Frontend Team

1. `POST /api/v1/auth/login` → save Bearer token
2. Include `Authorization: Bearer <token>` header on all requests
3. `POST /api/v1/sessions` at session start
4. `POST /api/v1/interactions` for each user input
5. `POST /api/v1/predictions` to get engagement/productivity scores
6. `POST /api/v1/documents/upload` for file uploads

---

## Database Migrations

```bash
# Create a new migration (after changing ORM models)
alembic revision --autogenerate -m "describe_your_change"

# Apply migrations
alembic upgrade head

# Roll back one step
alembic downgrade -1
```

---

## Environment Variables

See [`.env.example`](.env.example) for all available variables.

Key variables:

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL async URL |
| `SECRET_KEY` | JWT signing secret (keep secret!) |
| `LLM_API_KEY` | LLM provider API key (optional) |
| `LLM_PROVIDER` | `none`, `openai`, `gemini`, etc. |
| `UPLOAD_DIR` | File storage directory |

---

## Optional Server-Side Speech & CV (`requirements-ml.txt`)

The base backend (`requirements.txt`) boots and runs all core routes without ML/CV dependencies. To enable server-side **MediaPipe Face Mesh** and **Whisper speech transcription + delivery metrics**:

### 1. Install Python ML Dependencies
```bash
pip install -r requirements.txt -r requirements-ml.txt
```

### 2. FFmpeg (fallback only)
`faster-whisper` uses PyAV (`av`) to decode browser-recorded `.webm` (Opus) audio directly in-process **without** requiring `ffmpeg` on `PATH`. Installing `ffmpeg` is only needed as a fallback if direct PyAV decoding fails for an unusual container:
* **Ubuntu / Debian:**
  ```bash
  sudo apt update && sudo apt install -y ffmpeg
  ```
* **macOS (Homebrew):**
  ```bash
  brew install ffmpeg
  ```
* **Windows (Chocolatey / Winget):**
  ```powershell
  choco install ffmpeg
  # or: winget install Gyan.FFmpeg
  ```

### 3. Whisper Environment Variables
| Variable | Default | Description |
|----------|---------|-------------|
| `WHISPER_PRELOAD` | `true` | Warm up the Whisper model in a non-blocking background daemon thread at app startup when `faster-whisper` is installed (`"false"` to disable). |
| `WHISPER_MODEL` (or `WHISPER_MODEL_SIZE`) | `base` | Model size (`tiny`, `base`, `small`, `medium`, `large-v3`). Larger models improve accuracy at the cost of RAM/CPU latency. |
| `WHISPER_DEVICE` | `cpu` | Inference device (`cpu` or `cuda`). |
| `WHISPER_COMPUTE_TYPE` | `int8` | Quantization type (`int8`, `float16`, `float32`). `int8` is fastest on CPU. |
| `WHISPER_LANGUAGE` | `en` | Expected language code (e.g. `en`). |

### 4. Latency, Readiness & Graceful Fallbacks
* **Warmup & readiness:** When `WHISPER_PRELOAD=true`, startup spawns a daemon thread to download/load the model without blocking app boot. `GET /api/v1/interviews/capabilities` reports `"speech_transcription"` and `"speech_model_ready"`. While `speech_model_ready` is `false`, the frontend uses browser speech text and polls `/capabilities` every 10s (up to 12 times) until ready.
* **Missing `faster-whisper`:** The backend boots normally, `GET /api/v1/interviews/capabilities` reports `"speech_transcription": false`, `POST .../answers/audio` returns `503 Service Unavailable`, and the frontend silently falls back to browser `SpeechRecognition` + the text `answers` endpoint.
* **Missing `mediapipe` / `opencv`:** `GET /api/v1/interviews/capabilities` reports `"cv_frame_analysis": false`, `POST .../multimodal/frame` returns `503`, and the frontend falls back to browser canvas heuristics.

### 5. Running the Real-Audio Integration Test
`tests/test_speech_integration.py` skips automatically unless `faster-whisper` is installed and `SPEECH_TEST_AUDIO` points to a real speech sample:
```bash
SPEECH_TEST_AUDIO=/path/to/sample.wav pytest tests/test_speech_integration.py
```

---

## Deployment

### Cloud Platforms

The Docker image can be deployed to:
- **Railway** — connect GitHub repo, set env vars, auto-deploy
- **Render** — use Docker deploy, add PostgreSQL addon
- **Azure Container Apps** — push to ACR, deploy from registry

### Production Checklist

- [ ] Set `ENVIRONMENT=production` and `DEBUG=false`
- [ ] Generate a strong `SECRET_KEY` (`python -c "import secrets; print(secrets.token_hex(32))"`)
- [ ] Use a managed PostgreSQL (Azure Database, Railway Postgres, Supabase, etc.)
- [ ] Set `CORS_ORIGINS` to your actual frontend URL(s)
- [ ] Never commit `.env` — use platform environment variable management
- [ ] Run `alembic upgrade head` as part of deploy (or init container)

---

## Technology Stack

| Component | Technology |
|-----------|-----------|
| Web framework | FastAPI 0.115 |
| ASGI server | Uvicorn |
| ORM | SQLAlchemy 2.0 (async) |
| Database | PostgreSQL 16 |
| Migrations | Alembic |
| Validation | Pydantic v2 |
| Auth | JWT (python-jose) + bcrypt (passlib) |
| ML | scikit-learn + NumPy + Pandas |
| Testing | Pytest + HTTPX + aiosqlite |
| Containers | Docker + Docker Compose |
