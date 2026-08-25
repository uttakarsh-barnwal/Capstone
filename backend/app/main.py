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

from app.api.routes import auth, documents, health, interactions, predictions, sessions, users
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

    yield

    # Shutdown
    logger.info("Shutting down %s", settings.app_name)


# ─── Application Factory ──────────────────────────────────────────────────────

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "**Nova AI Backend** — The central integration layer for the Nova AI "
            "multimodal student productivity assistant.\n\n"
            "## Authentication\n"
            "Use the **Authorize** button to enter your Bearer JWT token after logging in.\n\n"
            "## API Groups\n"
            "- **Health** — liveness and readiness probes\n"
            "- **Authentication** — register and login\n"
            "- **Users** — user profile management\n"
            "- **Sessions** — study session lifecycle\n"
            "- **Interactions** — multimodal interaction logging\n"
            "- **Predictions** — ML scoring and engagement prediction\n"
            "- **Documents** — file upload and metadata management\n"
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ── CORS ─────────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Exception handlers ────────────────────────────────────────────────────
    register_exception_handlers(app)

    # ── Routers ───────────────────────────────────────────────────────────────
    API_PREFIX = "/api/v1"

    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(auth.router, prefix=API_PREFIX)
    app.include_router(users.router, prefix=API_PREFIX)
    app.include_router(sessions.router, prefix=API_PREFIX)
    app.include_router(interactions.router, prefix=API_PREFIX)
    app.include_router(predictions.router, prefix=API_PREFIX)
    app.include_router(documents.router, prefix=API_PREFIX)

    return app


app = create_app()
