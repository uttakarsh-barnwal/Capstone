"""tests/test_resumes.py — Resume upload and retrieval tests."""
from __future__ import annotations

import io
import pytest


@pytest.mark.asyncio
async def test_upload_text_resume(client, auth_headers):
    file_content = b"Candidate Resume: John Doe, 5 years Python experience."
    response = await client.post(
        "/api/v1/resumes/upload",
        files={"file": ("resume.txt", io.BytesIO(file_content), "text/plain")},
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert "resume_id" in data
    assert data["original_filename"] == "resume.txt"


@pytest.mark.asyncio
async def test_upload_invalid_extension(client, auth_headers):
    response = await client.post(
        "/api/v1/resumes/upload",
        files={"file": ("script.exe", io.BytesIO(b"binary"), "application/octet-stream")},
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert response.json()["error"] == "FILE_UPLOAD_ERROR"


@pytest.mark.asyncio
async def test_upload_empty_resume(client, auth_headers):
    response = await client.post(
        "/api/v1/resumes/upload",
        files={"file": ("empty.pdf", io.BytesIO(b""), "application/pdf")},
        headers=auth_headers,
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_list_resumes(client, auth_headers):
    # Upload one first
    await client.post(
        "/api/v1/resumes/upload",
        files={"file": ("list_test.pdf", io.BytesIO(b"%PDF-1.4 sample content"), "application/pdf")},
        headers=auth_headers,
    )
    response = await client.get("/api/v1/resumes", headers=auth_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert len(response.json()) >= 1


@pytest.mark.asyncio
async def test_get_specific_resume(client, auth_headers):
    upload_resp = await client.post(
        "/api/v1/resumes/upload",
        files={"file": ("specific.pdf", io.BytesIO(b"%PDF-1.4 content"), "application/pdf")},
        headers=auth_headers,
    )
    resume_id = upload_resp.json()["resume_id"]

    response = await client.get(
        f"/api/v1/resumes/{resume_id}", headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["id"] == resume_id


@pytest.mark.asyncio
async def test_resume_requires_auth(client):
    response = await client.get("/api/v1/resumes")
    assert response.status_code == 401
