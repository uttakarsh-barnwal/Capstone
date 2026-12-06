"""
app/main.py
─────────────
Nova AI FastAPI application entry point.

Responsibilities:
    - Create and configure the FastAPI app instance
    - Register all routers under /api/v1
    - Register exception handlers
    - Configure CORS
    - Lifespan startup/shutdown events (DB verification, upload dir creation)
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import auth, resumes, health, users
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers

settings = get_settings()

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


# ─── Lifespan ─────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    # Startup
    logger.info("Starting %s v%s [%s]", settings.app_name, settings.app_version, settings.environment)

    # Ensure upload directory exists
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    logger.info("Upload directory: %s", upload_dir.resolve())

    # Warm up Whisper model in background daemon thread (if enabled & installed)
    from app.services import speech_service
    speech_service.preload_model_async()

    yield

    # Shutdown
    logger.info("Shutting down %s", settings.app_name)


# ─── Application Factory ──────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "**Smart Interview Platform** — The central integration layer for the AI Interviewer.\n\n"
            "## Authentication\n"
            "Use the **Authorize** button to enter your Bearer JWT token after logging in.\n\n"
            "## API Groups\n"
            "- **Health** — liveness and readiness probes\n"
            "- **Authentication** — register and login\n"
            "- **Users** — candidate profile management\n"
            "- **Interviews** — interview session lifecycle, questions, and answers\n"
            "- **Evaluation** — ML scoring and candidate analytics\n"
            "- **Documents** — Resume/CV upload and management\n"
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── Security Headers Middleware ──────────────────────────────────────────
    @app.middleware("http")
    async def add_security_headers(request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    # ── CORS ─────────────────────────────────────────────────────────────────
    cors_origins = settings.cors_origins_list
    allow_credentials = "*" not in cors_origins  # Prevent wildcard credential leakage
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins,
        allow_credentials=allow_credentials,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=["*"],
    )

    # ── Exception handlers ────────────────────────────────────────────────────
    register_exception_handlers(app)


    # ── Routers ───────────────────────────────────────────────────────────────
    API_PREFIX = "/api/v1"

    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(auth.router, prefix=API_PREFIX)
    app.include_router(users.router, prefix=API_PREFIX)
    app.include_router(resumes.router, prefix=API_PREFIX)
    
    from app.api.routes import interviews, evaluation
    app.include_router(interviews.router, prefix=API_PREFIX)
    app.include_router(evaluation.router, prefix=API_PREFIX)

    # ── Mount Frontend (if built) ─────────────────────────────────────────────
    from fastapi.staticfiles import StaticFiles
    frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
    if frontend_dist.exists():
        app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")

    return app


app = create_app()
