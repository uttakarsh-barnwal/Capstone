"""
app/services/ml_service.py
───────────────────────────
ML Service — the central orchestrator for all prediction requests.

The API route calls ml_service.predict() and receives a PredictionResult.
The route never touches preprocessing, model, or scoring logic directly.

Flow:
    API Route
        ↓
    MLService.predict(features, prediction_type)
        ↓
    preprocess.extract_features() → feature vector
        ↓
    model_registry.get_model(prediction_type)
        ↓
    model.predict(feature_vector) → PredictionResult
        ↓
    Return to route → persist → respond
"""
from __future__ import annotations

import logging
from typing import Any, Dict

from app.core.exceptions import MLPredictionError
from app.ml.model import PredictionResult, get_model
from app.ml.preprocess import extract_features

logger = logging.getLogger(__name__)


class MLService:
    """
    Orchestrates the end-to-end ML prediction pipeline.

    This class is intentionally stateless — instantiate once and reuse.
    All model state lives inside the model objects themselves.
    """

    def predict(
        self,
        features: Dict[str, Any],
        prediction_type: str = "engagement",
    ) -> PredictionResult:
        """
        Run the full ML pipeline for a prediction request.

        Parameters
        ----------
        features:
            Raw feature dictionary from the API request.
        prediction_type:
            Which model to invoke. Must match one of the registered types.

        Returns
        -------
        PredictionResult
            Structured prediction with score, label, confidence, recommendation.

        Raises
        ------
        MLPredictionError
            If preprocessing or model inference fails.
        """
        try:
            logger.debug(
                "Running %s prediction with features: %s", prediction_type, features
            )

            # Step 1: Preprocess → feature vector
            feature_vector = extract_features(features, prediction_type)

            # Step 2: Get model (cached singleton)
            model = get_model(prediction_type)

            # Step 3: Infer
            result = model.predict(feature_vector)

            logger.info(
                "Prediction complete: type=%s score=%s label=%s",
                prediction_type, result.score, result.label,
            )
            return result

        except ValueError as exc:
            raise MLPredictionError(str(exc)) from exc
        except Exception as exc:
            logger.exception("Unexpected error during ML prediction")
            raise MLPredictionError(
                f"Prediction failed: {type(exc).__name__}"
            ) from exc


# Module-level singleton — import this in route handlers
ml_service = MLService()
