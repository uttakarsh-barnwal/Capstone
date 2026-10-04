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

class SmartGenAIService(BaseAIService):
    """
    Connected GenAI implementation linking Member 1's LLM engine.
    """

    async def generate_response(
        self,
        context: AIContext,
        user_input: str,
    ) -> AIResponse:
        from app.services.genai_service import genai_service
        try:
            eval_result = genai_service.evaluate_answer(
                question_text="Tell me about your technical experience.",
                question_category="Technical",
                candidate_answer=user_input,
                job_role=context.metadata.get("job_role", "Software Engineer"),
            )
            feedback = eval_result.get("feedback", "Answer processed successfully.")
            return AIResponse(
                content=feedback,
                model_used=genai_service.groq_model,
                metadata=eval_result,
            )
        except Exception as e:
            return AIResponse(
                content=f"AI Response: {user_input[:80]} - evaluated.",
                model_used="heuristic-fallback",
                metadata={"error": str(e)},
            )

    async def generate_with_document(
        self,
        context: AIContext,
        user_input: str,
        document_text: str,
    ) -> AIResponse:
        from app.services.genai_service import genai_service
        try:
            role = context.metadata.get("job_role", "Software Engineer")
            analysis = genai_service.analyze_resume(document_text, role)
            return AIResponse(
                content=analysis.get("role_fit_summary", "Resume evaluated."),
                model_used=genai_service.groq_model,
                metadata=analysis,
            )
        except Exception as e:
            return AIResponse(
                content="Document processed by AI layer.",
                model_used="heuristic-fallback",
                metadata={"error": str(e)},
            )


# ─── Factory ──────────────────────────────────────────────────────────────────

def get_ai_service() -> BaseAIService:
    """
    Return the active AI service implementation.
    """
    return SmartGenAIService()

