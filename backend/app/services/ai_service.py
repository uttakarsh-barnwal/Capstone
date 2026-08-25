"""
app/services/ai_service.py
───────────────────────────
AI/LLM Service Interface — stub for the AI/LLM team member.

This module defines the contract between the backend and the AI layer.
The backend calls this service; it does not care which LLM is used.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
FOR THE AI/LLM TEAM MEMBER:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Implement a concrete subclass of BaseAIService.
2. Set LLM_PROVIDER in your .env (e.g., "openai", "gemini", "local").
3. Replace the NoOpAIService returned by get_ai_service() with your impl.
4. The interaction route will automatically call your implementation.

Interface contract:
    async def generate_response(context, user_input) → AIResponse
    async def generate_with_document(context, user_input, document_text) → AIResponse
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


# ─── Data Contracts ───────────────────────────────────────────────────────────

@dataclass
class ConversationMessage:
    role: str   # "user" | "assistant" | "system"
    content: str


@dataclass
class AIContext:
    """Session-level context passed to the LLM."""
    session_id: str
    user_id: str
    conversation_history: List[ConversationMessage] = field(default_factory=list)
    system_prompt: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AIResponse:
    """Structured response from the AI/LLM layer."""
    content: str
    model_used: str
    tokens_used: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


# ─── Abstract Base ────────────────────────────────────────────────────────────

class BaseAIService(ABC):
    """
    Abstract interface for the Nova AI LLM service.

    All LLM providers must implement this interface.
    The backend calls this — it never depends on a specific provider.
    """

    @abstractmethod
    async def generate_response(
        self,
        context: AIContext,
        user_input: str,
    ) -> AIResponse: ...

    @abstractmethod
    async def generate_with_document(
        self,
        context: AIContext,
        user_input: str,
        document_text: str,
    ) -> AIResponse: ...


# ─── No-Op Implementation (placeholder until AI team connects) ───────────────

class NoOpAIService(BaseAIService):
    """
    Placeholder AI service that returns a descriptive stub response.
    Replace this with your real implementation.
    """

    async def generate_response(
        self,
        context: AIContext,
        user_input: str,
    ) -> AIResponse:
        logger.info(
            "NoOpAIService called for session=%s — AI module not yet connected.",
            context.session_id,
        )
        return AIResponse(
            content=(
                "[AI Module Not Connected] "
                "This endpoint is ready for the AI/LLM team to implement. "
                f"Your input was received: '{user_input[:100]}...'"
            ),
            model_used="none",
        )

    async def generate_with_document(
        self,
        context: AIContext,
        user_input: str,
        document_text: str,
    ) -> AIResponse:
        return AIResponse(
            content=(
                "[AI Module Not Connected] "
                f"Document context received ({len(document_text)} chars). "
                "Connect the AI/LLM module to activate document-aware responses."
            ),
            model_used="none",
        )


# ─── Factory ──────────────────────────────────────────────────────────────────

def get_ai_service() -> BaseAIService:
    """
    Return the active AI service implementation.

    AI/LLM team: swap NoOpAIService() with your implementation here.
    You can also check settings.llm_provider to choose dynamically.
    """
    from app.core.config import get_settings
    settings = get_settings()

    if settings.llm_provider == "none":
        return NoOpAIService()

    # Example future hook:
    # elif settings.llm_provider == "openai":
    #     from app.services.openai_service import OpenAIService
    #     return OpenAIService(api_key=settings.llm_api_key, model=settings.llm_model)
    # elif settings.llm_provider == "gemini":
    #     from app.services.gemini_service import GeminiService
    #     return GeminiService(api_key=settings.llm_api_key)

    logger.warning("Unknown LLM provider '%s', using NoOp.", settings.llm_provider)
    return NoOpAIService()
