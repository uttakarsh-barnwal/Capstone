"""tests/test_documents.py — Document upload and retrieval tests."""
from __future__ import annotations

import io

import pytest


@pytest.mark.asyncio
async def test_upload_text_file(client, auth_headers):
    file_content = b"This is a sample study note for Nova AI."
    response = await client.post(
        "/api/v1/documents/upload",
        files={"file": ("study_notes.txt", io.BytesIO(file_content), "text/plain")},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert "document_id" in data
    assert data["original_filename"] == "study_notes.txt"


@pytest.mark.asyncio
async def test_upload_invalid_extension(client, auth_headers):
    response = await client.post(
        "/api/v1/documents/upload",
        files={"file": ("malware.exe", io.BytesIO(b"evil"), "application/octet-stream")},
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert response.json()["error"] == "FILE_UPLOAD_ERROR"


@pytest.mark.asyncio
async def test_upload_empty_file(client, auth_headers):
    response = await client.post(
        "/api/v1/documents/upload",
        files={"file": ("empty.txt", io.BytesIO(b""), "text/plain")},
        headers=auth_headers,
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_list_documents(client, auth_headers):
    # Upload one first
    await client.post(
        "/api/v1/documents/upload",
        files={"file": ("list_test.txt", io.BytesIO(b"content"), "text/plain")},
        headers=auth_headers,
    )
    response = await client.get("/api/v1/documents", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert len(response.json()) >= 1


@pytest.mark.asyncio
async def test_get_specific_document(client, auth_headers):
    upload_resp = await client.post(
        "/api/v1/documents/upload",
        files={"file": ("specific.txt", io.BytesIO(b"specific content"), "text/plain")},
        headers=auth_headers,
    )
    document_id = upload_resp.json()["document_id"]

    response = await client.get(
        f"/api/v1/documents/{document_id}", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["id"] == document_id


@pytest.mark.asyncio
async def test_document_requires_auth(client):
    response = await client.get("/api/v1/documents")
    assert response.status_code == 401
