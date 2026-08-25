"""
app/core/exceptions.py
──────────────────────
Custom exception classes and FastAPI exception handlers.
All API errors are returned as: {"error": "ERROR_CODE", "message": "..."}
Internal stack traces are never exposed in production.
"""
from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


# ─── Domain Exceptions ────────────────────────────────────────────────────────

class NovaBaseException(Exception):
    """Base class for all Nova AI domain exceptions."""

    def __init__(self, message: str, error_code: str = "INTERNAL_ERROR") -> None:
        self.message = message
        self.error_code = error_code
        super().__init__(message)


class AuthenticationError(NovaBaseException):
    def __init__(self, message: str = "Authentication failed") -> None:
        super().__init__(message, error_code="AUTHENTICATION_ERROR")


class AuthorizationError(NovaBaseException):
    def __init__(self, message: str = "Insufficient permissions") -> None:
        super().__init__(message, error_code="AUTHORIZATION_ERROR")


class NotFoundError(NovaBaseException):
    def __init__(self, resource: str = "Resource") -> None:
        super().__init__(f"{resource} not found", error_code="NOT_FOUND")


class ConflictError(NovaBaseException):
    def __init__(self, message: str = "Resource already exists") -> None:
        super().__init__(message, error_code="CONFLICT")


class ValidationError(NovaBaseException):
    def __init__(self, message: str = "Invalid input data") -> None:
        super().__init__(message, error_code="VALIDATION_ERROR")


class MLPredictionError(NovaBaseException):
    def __init__(self, message: str = "ML prediction failed") -> None:
        super().__init__(message, error_code="ML_PREDICTION_ERROR")


class FileUploadError(NovaBaseException):
    def __init__(self, message: str = "File upload failed") -> None:
        super().__init__(message, error_code="FILE_UPLOAD_ERROR")


class DatabaseError(NovaBaseException):
    def __init__(self, message: str = "Database operation failed") -> None:
        super().__init__(message, error_code="DATABASE_ERROR")


# ─── Error Response Helper ────────────────────────────────────────────────────

def _error_response(
    status_code: int,
    error_code: str,
    message: str,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": error_code, "message": message},
    )


# ─── Exception Handlers ───────────────────────────────────────────────────────

def register_exception_handlers(app: FastAPI) -> None:
    """Register all custom exception handlers on the FastAPI app."""

    @app.exception_handler(NovaBaseException)
    async def nova_exception_handler(
        request: Request, exc: NovaBaseException
    ) -> JSONResponse:
        status_map = {
            "AUTHENTICATION_ERROR": status.HTTP_401_UNAUTHORIZED,
            "AUTHORIZATION_ERROR": status.HTTP_403_FORBIDDEN,
            "NOT_FOUND": status.HTTP_404_NOT_FOUND,
            "CONFLICT": status.HTTP_409_CONFLICT,
            "VALIDATION_ERROR": status.HTTP_422_UNPROCESSABLE_ENTITY,
            "ML_PREDICTION_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "FILE_UPLOAD_ERROR": status.HTTP_400_BAD_REQUEST,
            "DATABASE_ERROR": status.HTTP_500_INTERNAL_SERVER_ERROR,
        }
        http_status = status_map.get(exc.error_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        return _error_response(http_status, exc.error_code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        # Flatten Pydantic validation errors into a readable message
        errors = exc.errors()
        messages = []
        for err in errors:
            loc = " → ".join(str(l) for l in err.get("loc", []))
            msg = err.get("msg", "Invalid value")
            messages.append(f"{loc}: {msg}" if loc else msg)
        detail = "; ".join(messages)
        return _error_response(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "VALIDATION_ERROR",
            detail,
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        # Never expose internal details in production
        from app.core.config import get_settings

        settings = get_settings()
        if settings.debug:
            message = str(exc)
        else:
            message = "An unexpected error occurred. Please try again."
        return _error_response(
            status.HTTP_500_INTERNAL_SERVER_ERROR,
            "INTERNAL_ERROR",
            message,
        )
