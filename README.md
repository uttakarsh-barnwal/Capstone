# Nova AI — Intelligent Multimodal Personal Learning & Productivity Assistant

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791.svg?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg?logo=docker&logoColor=white)](https://www.docker.com/)

**Nova AI** is an AI-powered multimodal desktop assistant designed primarily for students and academic productivity. It understands multiple forms of user input — text, voice, documents, notes, desktop/screen content, and webcam/computer vision — and provides personalized learning assistance, study analytics, and intelligent recommendations.

---

## 🏗️ System Architecture

```text
                    ┌───────────────────────────┐
                    │       NOVA AI CLIENT      │
                    │ Desktop / Web Interface   │
                    └─────────────┬─────────────┘
                                  │
                                  ▼
                    ┌───────────────────────────┐
                    │      FASTAPI BACKEND      │
                    │    (Integration Layer)    │
                    └─────────────┬─────────────┘
                                  │
            ┌─────────────────────┼─────────────────────┐
            │                     │                     │
            ▼                     ▼                     ▼
    ┌───────────────┐     ┌───────────────┐     ┌───────────────┐
    │  AI / LLM     │     │  ML SERVICE   │     │   DATABASE    │
    │    Layer      │     │  & Analytics  │     │  PostgreSQL   │
    └───────────────┘     └───────────────┘     └───────────────┘
            │                     │                     │
            ▼                     ▼                     ▼
        LLM / RAG             Scoring /             Users /
        Agents / AI         Predictions            Sessions
                                  │
                                  ▼
                         ┌────────────────┐
                         │   MULTIMODAL   │
                         │ Computer Vision│
                         │ Audio / Screen │
                         └────────────────┘
```

---

## 📁 Repository Structure

```text
Capstone/
│
├── backend/                 # FastAPI REST API, ML scoring, Database, Auth & Services
│   ├── app/                 # Application source code (routes, models, schemas, ML)
│   ├── tests/               # Automated test suite (40/40 tests passing)
│   ├── migrations/          # Alembic database migration scripts
│   ├── Dockerfile           # Multi-stage production container build
│   ├── docker-compose.yml   # Local environment (FastAPI + PostgreSQL)
│   ├── requirements.txt     # Python dependencies
│   └── README.md            # Detailed backend & API documentation
│
├── computer_vision/         # Computer vision & multimodal input processing module
│   └── ...
│
├── .gitignore               # Unified repository ignore rules
└── README.md                # Project overview and navigation (this file)
```

---

## 🚀 Modules Overview

### 1. Backend & ML Integration (`/backend`)
* **Framework**: FastAPI + Uvicorn + Pydantic v2
* **Database**: PostgreSQL 16 + Async SQLAlchemy 2.0 + Alembic migrations
* **Authentication**: JWT tokens + bcrypt password hashing
* **Machine Learning**: Modular scoring pipeline (`EngagementModel`, `ProductivityModel`, `DifficultyModel`)
* **API Documentation**: Interactive Swagger UI at `http://localhost:8000/docs`
* **Test Suite**: 40 automated tests with SQLite in-memory runner
* 📖 See [backend/README.md](backend/README.md) for setup and API reference.

### 2. Computer Vision & Multimodal Input (`/computer_vision`)
* Multimodal visual and screen analysis for student attention and activity detection.

---

## 🛠️ Quick Start (Backend)

```powershell
# Navigate to backend
cd backend

# Option A: Run with Docker Compose
docker-compose up --build

# Option B: Run locally
python -m venv .venv
.venv\Scripts\activate        # Windows (or: source .venv/bin/activate on Linux/Mac)
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

---

## 👥 Team & Modules
* **Backend & ML Integration Layer**: `@aadiykhan`
* **Computer Vision / Multimodal**: Multimodal Team
* **AI / LLM & RAG**: AI Team
