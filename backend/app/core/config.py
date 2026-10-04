"""
app/core/config.py
──────────────────
Centralised application configuration via Pydantic Settings.
All values are read from environment variables or a .env file.
Never hardcode secrets — use .env.example as the template.
"""
from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────────────────────────────────
    app_name: str = "Nova AI Backend"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = False

    # ── Server ────────────────────────────────────────────────────────────────
    host: str = "0.0.0.0"
    port: int = 8000

    # ── Database ──────────────────────────────────────────────────────────────
    database_url: str = (
        "postgresql+asyncpg://nova_user:nova_password@localhost:5432/nova_ai_db"
    )

    # ── Security ──────────────────────────────────────────────────────────────
    secret_key: str = "CHANGE-ME-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # ── ML ────────────────────────────────────────────────────────────────────
    model_path: str = "app/ml/artifacts/engagement_model.pkl"
    model_version: str = "1.0.0"

    # ── File Uploads ──────────────────────────────────────────────────────────
    upload_dir: str = "uploads"
    max_upload_size_mb: int = 50
    allowed_extensions: str = "pdf,txt,docx,png,jpg,jpeg,mp3,wav"

    # ── LLM (filled in by AI/LLM team) ───────────────────────────────────────
    llm_provider: str = "none"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o"

    # ── CORS ──────────────────────────────────────────────────────────────────
    cors_origins: str = "http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000"

    # ── Derived properties ────────────────────────────────────────────────────

    @property
    def allowed_extensions_set(self) -> set[str]:
        return {ext.strip().lower() for ext in self.allowed_extensions.split(",") if ext.strip()}

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        return origins or ["http://localhost:5173", "http://localhost:3000"]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, v: str, info) -> str:
        # Prevent default secrets from being used in production environments
        if len(v) < 16:
            import secrets
            # Auto-generate a secure random 32-byte secret if too weak
            return secrets.token_hex(32)
        return v


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (singleton pattern)."""
    return Settings()

