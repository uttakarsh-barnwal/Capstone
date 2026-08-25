"""tests/test_predictions.py — ML prediction endpoint and service tests."""
from __future__ import annotations

import pytest

from app.ml.model import EngagementModel, DifficultyModel, ProductivityModel
from app.ml.preprocess import extract_features
from app.services.ml_service import MLService


# ─── Unit Tests: ML Service ───────────────────────────────────────────────────

class TestMLService:

    def setup_method(self):
        self.service = MLService()

    def test_engagement_prediction(self):
        result = self.service.predict(
            features={
                "session_duration_minutes": 60,
                "interactions_count": 20,
                "tasks_completed": 5,
                "questions_asked": 10,
                "revision_events": 3,
            },
            prediction_type="engagement",
        )
        assert result.score is not None
        assert 0.0 <= result.score <= 100.0
        assert result.label in {"high_engagement", "medium_engagement", "low_engagement"}
        assert 0.0 <= result.confidence <= 1.0
        assert isinstance(result.recommendation, str)

    def test_productivity_prediction(self):
        result = self.service.predict(
            features={
                "active_time_minutes": 45,
                "tasks_completed": 8,
                "interruption_count": 2,
                "interaction_count": 15,
            },
            prediction_type="productivity",
        )
        assert 0.0 <= result.score <= 100.0

    def test_difficulty_prediction(self):
        result = self.service.predict(
            features={
                "avg_response_time_seconds": 120,
                "incorrect_attempts": 5,
                "hints_requested": 3,
                "task_completion_rate": 0.7,
            },
            prediction_type="difficulty",
        )
        assert result.label in {"easy", "medium", "hard"}
        assert result.score is None  # classifier has no continuous score

    def test_zero_features(self):
        result = self.service.predict(features={}, prediction_type="engagement")
        assert result.score is not None
        assert result.label == "low_engagement"

    def test_invalid_prediction_type(self):
        from app.core.exceptions import MLPredictionError
        with pytest.raises(MLPredictionError):
            self.service.predict(features={}, prediction_type="nonexistent")


class TestPreprocessing:

    def test_engagement_feature_extraction(self):
        vector = extract_features(
            {"session_duration_minutes": 60, "interactions_count": 10},
            "engagement",
        )
        assert vector.shape == (5,)
        assert all(0.0 <= v <= 1.0 for v in vector)

    def test_clipping(self):
        vector = extract_features(
            {"session_duration_minutes": 9999},  # way above max
            "engagement",
        )
        assert vector[0] == pytest.approx(1.0)

    def test_invalid_type(self):
        with pytest.raises(ValueError):
            extract_features({}, "unknown_type")


# ─── Integration Tests: Prediction API ───────────────────────────────────────

async def _create_session(client, auth_headers):
    resp = await client.post(
        "/api/v1/sessions",
        json={"session_type": "study"},
        headers=auth_headers,
    )
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_prediction_endpoint(client, auth_headers):
    session_id = await _create_session(client, auth_headers)
    response = await client.post(
        "/api/v1/predictions",
        json={
            "session_id": session_id,
            "prediction_type": "engagement",
            "features": {
                "session_duration_minutes": 45,
                "interactions_count": 12,
                "tasks_completed": 4,
                "questions_asked": 7,
                "revision_events": 2,
            },
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert "prediction_id" in data
    assert data["prediction_type"] == "engagement"
    assert data["score"] is not None
    assert data["label"] is not None
    assert data["recommendation"] is not None
    assert data["model_version"] is not None


@pytest.mark.asyncio
async def test_prediction_persisted(client, auth_headers):
    session_id = await _create_session(client, auth_headers)
    create_resp = await client.post(
        "/api/v1/predictions",
        json={
            "session_id": session_id,
            "prediction_type": "engagement",
            "features": {"session_duration_minutes": 30},
        },
        headers=auth_headers,
    )
    prediction_id = create_resp.json()["prediction_id"]

    list_resp = await client.get("/api/v1/predictions", headers=auth_headers)
    ids = [p["prediction_id"] for p in list_resp.json()]
    assert prediction_id in ids


@pytest.mark.asyncio
async def test_prediction_missing_session(client, auth_headers):
    response = await client.post(
        "/api/v1/predictions",
        json={
            "session_id": "00000000-0000-0000-0000-000000000000",
            "prediction_type": "engagement",
            "features": {},
        },
        headers=auth_headers,
    )
    assert response.status_code == 404
