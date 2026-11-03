"""
AI Chat service with guardrails.

Filters out off-topic questions before calling Gemini.
"""

import structlog

from app.integrations.gemini import get_gemini_client
from app.integrations.gemini.prompts.chat import (
    BLOCKED_KEYWORDS,
    CHAT_SYSTEM_INSTRUCTION,
)
from app.schemas.chat import ChatRequest

logger = structlog.get_logger(__name__)


REFUSAL_MESSAGE = (
    "Kechirasiz, men faqat kollej qabuliga oid savollarga javob beraman. "
    "Admissions, essay, SAT, yoki grant haqida savolingiz bo'lsa — yordam beraman.\n\n"
    "I can only help with college admissions — essays, SAT, scholarships, "
    "or university selection. Please ask in that area."
)


class ChatService:
    """Business logic for AI Chat."""

    def __init__(self) -> None:
        self._gemini = get_gemini_client()

    def _is_blocked(self, message: str) -> bool:
        """Check if message contains blocked keywords."""
        lower = message.lower()
        return any(kw in lower for kw in BLOCKED_KEYWORDS)

    async def reply(self, request: ChatRequest) -> tuple[str, bool]:
        """
        Generate a reply. Returns (text, refused_flag).

        If the message contains blocked keywords, refuse immediately
        without calling Gemini (saves tokens + guarantees safety).
        """
        if self._is_blocked(request.message):
            logger.info("chat_refused_keyword", preview=request.message[:50])
            return REFUSAL_MESSAGE, True

        # Build conversation context
        context_parts: list[str] = []
        for msg in request.history[-10:]:  # last 10 messages
            prefix = "Student" if msg.role == "user" else "UniPrism AI"
            context_parts.append(f"{prefix}: {msg.content}")

        context_parts.append(f"Student: {request.message}")

        prompt = "\n\n".join(context_parts) + "\n\nUniPrism AI:"

        try:
            reply_text = await self._gemini.generate_text(
                prompt=prompt,
                system_instruction=CHAT_SYSTEM_INSTRUCTION,
                temperature=0.7,
                max_output_tokens=800,
            )
        except Exception as exc:
            logger.error("chat_gemini_failed", error=str(exc))
            raise

        # Second-layer check: ensure Gemini didn't leak model name
        reply_text = self._sanitize(reply_text)

        return reply_text.strip(), False

    @staticmethod
    def _sanitize(text: str) -> str:
        """Remove any AI model mentions from the response."""
        for bad in ["Gemini", "gemini", "Google AI", "OpenAI", "GPT"]:
            text = text.replace(bad, "UniPrism AI")
        return text
