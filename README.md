# Smart Interview Platform

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB.svg?logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791.svg?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg?logo=docker&logoColor=white)](https://www.docker.com/)

**Smart Interview Platform** is an AI-powered system designed to automate and evaluate candidate interviews. It uses multimodal input (text, voice, and computer vision) to provide realistic interview scenarios, complete with AI-generated questions, real-time response analysis, and comprehensive candidate scoring (technical, communication, and behavioral).

---

## 🏗️ System Architecture

```text
                    ┌───────────────────────────┐
                    │      CANDIDATE PORTAL     │
                    │ React / Web Interface     │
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
      Question Gen /       Technical & Comm         Users / Resumes /
     Resume Analysis       Score Models             Interviews / Answers
                                  │
                                  ▼
                         ┌────────────────┐
                         │   MULTIMODAL   │
                         │ Computer Vision│
                         │ Voice / Whisper│
                         └────────────────┘
```

---

## 📁 Repository Structure

```text
Capstone/
│
├── backend/                 # FastAPI REST API, ML scoring, Database, Auth & Services
│   ├── app/                 # Application source code (routes, models, schemas, ML)
│   ├── migrations/          # Alembic database migration scripts
│   ├── Dockerfile           # Multi-stage production container build
│   ├── docker-compose.yml   # Local environment (FastAPI + PostgreSQL)
│   ├── requirements.txt     # Python dependencies
│   └── README.md            # Detailed backend & API documentation
│
├── computer_vision/         # Computer vision & multimodal input processing module
│   └── main.py              # Prototype for face mesh & eye contact tracking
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
* **Machine Learning**: Modular interview scoring pipeline (`TechnicalScoreModel`, `CommunicationScoreModel`)
* **API Documentation**: Interactive Swagger UI at `http://localhost:8000/docs`
* 📖 See [backend/README.md](backend/README.md) for detailed setup instructions.

### 2. Computer Vision & Multimodal Input (`/computer_vision`)
* Multimodal visual analysis (OpenCV + MediaPipe) for candidate eye contact, head pose, and engagement tracking during interviews.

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
* **Member 1**: AI Interviewer & GenAI (LLM connection, question generation)
* **Member 2**: NLP & Speech (Whisper, speech-to-text)
* **Member 3**: Computer Vision (Webcam, face/eye detection)
* **Member 4**: Backend & ML Integration (FastAPI, DB, APIs, scoring)
* **Member 5**: Frontend & Dashboard (React, interview UI, analytics)
