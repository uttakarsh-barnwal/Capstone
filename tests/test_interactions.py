"""tests/test_interactions.py — Interaction endpoint tests."""
from __future__ import annotations

import pytest


async def _create_session(client, auth_headers):
    """Helper to create a session and return its ID."""
    resp = await client.post(
        "/api/v1/sessions",
        json={"session_type": "study"},
        headers=auth_headers,
    )
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_create_text_interaction(client, auth_headers):
    session_id = await _create_session(client, auth_headers)
    response = await client.post(
        "/api/v1/interactions",
        json={
            "session_id": session_id,
            "input_type": "text",
            "input_text": "What is Newton's second law?",
            "source": "frontend",
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["input_type"] == "text"
    assert data["input_text"] == "What is Newton's second law?"


@pytest.mark.asyncio
async def test_create_voice_interaction(client, auth_headers):
    session_id = await _create_session(client, auth_headers)
    response = await client.post(
        "/api/v1/interactions",
        json={
            "session_id": session_id,
            "input_type": "voice",
            "input_text": "Transcribed: Explain photosynthesis",
            "source": "voice_module",
            "metadata": {"confidence": 0.95, "language": "en"},
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    assert response.json()["input_type"] == "voice"


@pytest.mark.asyncio
async def test_list_interactions(client, auth_headers):
    response = await client.get("/api/v1/interactions", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_list_interactions_by_session(client, auth_headers):
    session_id = await _create_session(client, auth_headers)
    await client.post(
        "/api/v1/interactions",
        json={"session_id": session_id, "input_type": "text", "input_text": "Filter test"},
        headers=auth_headers,
    )
    response = await client.get(
        f"/api/v1/interactions?session_id={session_id}", headers=auth_headers
    )
    assert response.status_code == 200
    results = response.json()
    assert all(r["session_id"] == session_id for r in results)


@pytest.mark.asyncio
async def test_invalid_input_type(client, auth_headers):
    session_id = await _create_session(client, auth_headers)
    response = await client.post(
        "/api/v1/interactions",
        json={"session_id": session_id, "input_type": "telepathy"},
        headers=auth_headers,
    )
    assert response.status_code == 422
