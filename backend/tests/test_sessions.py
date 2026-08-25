"""tests/test_sessions.py — Session endpoint tests."""
from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_create_session(client, auth_headers):
    response = await client.post(
        "/api/v1/sessions",
        json={"session_type": "study", "metadata": {"subject": "Physics"}},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["session_type"] == "study"
    assert "id" in data
    assert "user_id" in data


@pytest.mark.asyncio
async def test_list_sessions(client, auth_headers):
    response = await client.get("/api/v1/sessions", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_get_session_by_id(client, auth_headers):
    # Create one first
    create_resp = await client.post(
        "/api/v1/sessions",
        json={"session_type": "revision"},
        headers=auth_headers,
    )
    session_id = create_resp.json()["id"]

    response = await client.get(f"/api/v1/sessions/{session_id}", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["id"] == session_id


@pytest.mark.asyncio
async def test_update_session(client, auth_headers):
    create_resp = await client.post(
        "/api/v1/sessions",
        json={"session_type": "general"},
        headers=auth_headers,
    )
    session_id = create_resp.json()["id"]

    response = await client.patch(
        f"/api/v1/sessions/{session_id}",
        json={"session_type": "quiz"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["session_type"] == "quiz"


@pytest.mark.asyncio
async def test_get_nonexistent_session(client, auth_headers):
    fake_id = "00000000-0000-0000-0000-000000000000"
    response = await client.get(f"/api/v1/sessions/{fake_id}", headers=auth_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_session_requires_auth(client):
    response = await client.get("/api/v1/sessions")
    assert response.status_code == 401
