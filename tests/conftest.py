"""
tests/conftest.py
──────────────────
Pytest configuration and shared fixtures.

Uses SQLite (aiosqlite) as the test database so tests
run without a PostgreSQL container.

Fixtures:
    app         — FastAPI test application with test DB
    client      — AsyncClient for making HTTP requests
    db          — AsyncSession for direct DB access in tests
    auth_headers — Authorization header for authenticated routes
"""
from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database.base import Base
from app.database.dependencies import get_db
from app.main import create_app

# ─── Test Database (SQLite in-memory) ────────────────────────────────────────

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


# ─── App Fixture ──────────────────────────────────────────────────────────────

@pytest_asyncio.fixture(scope="session")
async def app():
    """Create a test FastAPI app with an in-memory SQLite database."""
    # Create tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    test_app = create_app()

    async def override_get_db():
        async with TestSessionLocal() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    test_app.dependency_overrides[get_db] = override_get_db

    yield test_app

    # Teardown
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


# ─── Client Fixture ───────────────────────────────────────────────────────────

@pytest_asyncio.fixture(scope="session")
async def client(app):
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac


# ─── DB Fixture ───────────────────────────────────────────────────────────────

@pytest_asyncio.fixture
async def db():
    async with TestSessionLocal() as session:
        yield session


# ─── Auth Fixture ─────────────────────────────────────────────────────────────

@pytest_asyncio.fixture(scope="session")
async def auth_headers(client):
    """Register a test user and return auth headers."""
    # Register
    await client.post(
        "/api/v1/auth/register",
        json={
            "name": "Test User",
            "email": "testuser@nova.ai",
            "password": "TestPass123!",
        },
    )
    # Login
    response = await client.post(
        "/api/v1/auth/login",
        data={
            "username": "testuser@nova.ai",
            "password": "TestPass123!",
        },
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
