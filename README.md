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
│   ├── app/                 # Application source code (routes, models, schemas, ML, services)
│   ├── migrations/          # Alembic database migration scripts
│   ├── tests/               # Pytest suite for API and ML models
│   ├── Dockerfile           # Multi-stage production container build
│   ├── docker-compose.yml   # Local environment (FastAPI + PostgreSQL)
│   ├── requirements.txt     # Python dependencies
│   └── README.md            # Detailed backend & API documentation
│
├── frontend/                # Member 5: React 19 + Vite Candidate Portal & Analytics UI
│   ├── src/                 # Interactive Arena, Resume Analyzer, Evaluation Dashboard
│   └── package.json         # Frontend dependencies & scripts
│
├── genai/                   # Member 1: GenAI & LLM Service (Groq, questions, resume analysis)
│   ├── llm_service.py       # Groq LLM integration & prompt templates
│   ├── resume_parser.py     # PDF & DOCX text extraction
│   └── schemas.py           # Pydantic data contracts
│
├── nlp/                     # Member 2: NLP & Speech Engine (Whisper transcription & metrics)
│   └── speech_nlp_engine/   # Audio metrics, grammar, WPM, sentiment
│
├── computer_vision/         # Member 3: Computer Vision (OpenCV + MediaPipe face mesh)
│   └── main.py              # Real-time face tracking prototype
│
├── .gitignore               # Unified repository ignore rules
└── README.md                # Project overview and navigation (this file)
```

---

## 🚀 Modules Overview

### 1. Member 1: AI Interviewer & GenAI (`/genai`)
* Groq / OpenAI LLM integration for structured resume parsing, tailored interview question generation, and real-time answer scoring with adaptive follow-ups.

### 2. Member 2: NLP & Speech Processing (`/nlp`)
* Whisper speech-to-text pipeline, speech cadence (WPM), conversational filler word detection, and grammar assessment.

### 3. Member 3: Computer Vision & Engagement (`/computer_vision`)
* Multimodal visual analysis (OpenCV + MediaPipe) for candidate eye contact, head pose stability, and attentiveness tracking during live interviews.

### 4. Member 4: Backend & ML Integration (`/backend`)
* **Framework**: FastAPI + Uvicorn + Pydantic v2
* **Database**: PostgreSQL 16 + Async SQLAlchemy 2.0 + Alembic migrations
* **Authentication**: JWT tokens + bcrypt password hashing
* **Machine Learning**: Modular interview scoring pipeline (`TechnicalScoreModel`, `CommunicationScoreModel`, `GenAIService`)
* **API Documentation**: Interactive Swagger UI at `http://localhost:8000/docs`

### 5. Member 5: Candidate Portal & Analytics UI (`/frontend`)
* React + Vite modern web application featuring an obsidian dark glassmorphic design system, live webcam HUD overlay, Web Speech TTS/STT, real-time score gauges, and downloadable candidate evaluation reports.

---

## 🛠️ Quick Start

### 1. Run the Backend & All-in-One Server
```powershell
cd backend
..\.venv\Scripts\activate
pip install -r requirements.txt
pip install -r ../genai/requirements.txt
uvicorn app.main:app --reload --port 8000
```
* **Interactive API Docs (Swagger)**: `http://localhost:8000/docs`
* **Direct Web App**: `http://localhost:8000/`

### 2. Run the Frontend in Development Mode (Vite)
```powershell
cd frontend
npm install
npm run dev
```
* **Frontend Dev Server**: `http://localhost:5173/`

### 3. Run the Test Suite
```powershell
cd backend
..\.venv\Scripts\pytest
```

