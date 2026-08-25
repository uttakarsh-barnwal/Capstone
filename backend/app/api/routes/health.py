"""
app/api/routes/health.py
──────────────────────────
Health check endpoint.
No authentication required.
Also exposes a /ready endpoint that verifies DB connectivity.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.database.dependencies import get_db

router = APIRouter(prefix="/health", tags=["Health"])
settings = get_settings()


@router.get(
    "",
    summary="Health check",
    description="Returns service status. Use this to verify the backend is running.",
)
async def health_check():
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
    }


@router.get(
    "/ready",
    summary="Readiness check",
    description="Verifies backend is running AND database is reachable.",
)
async def readiness_check(db: AsyncSession = Depends(get_db)):
    try:
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "unreachable"

    return {
        "status": "ready" if db_status == "connected" else "degraded",
        "database": db_status,
    }
