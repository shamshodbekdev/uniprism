"""
Essay Audit service.

Orchestrates: Gemini analysis -> DB save -> coin deduction.
"""

import structlog

from app.core.constants import COST_ESSAY_AUDIT
from app.integrations.gemini import get_gemini_client
from app.integrations.gemini.prompts.essay import (
    ESSAY_AUDIT_PROMPT,
    ESSAY_AUDIT_SCHEMA,
    ESSAY_AUDIT_SYSTEM,
)
from app.models.essay import EssayAudit
from app.schemas.essay import EssayAuditRequest

logger = structlog.get_logger(__name__)


class EssayServiceError(Exception):
    """Raised when Essay Audit fails."""


class EssayService:
    """Business logic for Essay Audit."""

    def __init__(self) -> None:
        self._gemini = get_gemini_client()

    async def analyze(self, request: EssayAuditRequest) -> dict:
        """Run Gemini analysis, return structured result."""
        prompt = ESSAY_AUDIT_PROMPT.format(essay_text=request.essay_text)

        try:
            result = await self._gemini.generate_json(
                prompt=prompt,
                schema=ESSAY_AUDIT_SCHEMA,
                system_instruction=ESSAY_AUDIT_SYSTEM,
                temperature=0.3,
            )
        except Exception as exc:
            logger.error("essay_gemini_failed", error=str(exc))
            raise EssayServiceError("AI analysis failed. Please try again.") from exc

        # Clamp scores to 0-100
        for key in (
            "overall_score",
            "hook_score",
            "show_dont_tell_score",
            "cliche_score",
            "reflection_score",
        ):
            result[key] = max(0, min(100, int(result.get(key, 0))))

        return result

    def build_model(
        self,
        telegram_id: int,
        request: EssayAuditRequest,
        result: dict,
    ) -> EssayAudit:
        """Build EssayAudit DB model from Gemini result."""
        return EssayAudit(
            telegram_id=telegram_id,
            essay_text=request.essay_text,
            prompt_type=request.prompt_type,
            overall_score=result["overall_score"],
            hook_score=result["hook_score"],
            show_dont_tell_score=result["show_dont_tell_score"],
            cliche_score=result["cliche_score"],
            reflection_score=result["reflection_score"],
            critical_flaws=result["critical_flaws"],
            actionable_tips=result["actionable_tips"],
            strengths=result["strengths"],
            model_used="gemini-3.8-flash",
            tokens_used=0,
        )


COST = COST_ESSAY_AUDIT  # re-export
