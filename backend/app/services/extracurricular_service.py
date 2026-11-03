"""Extracurricular Architect service."""

import structlog

from app.integrations.gemini import get_gemini_client
from app.integrations.gemini.prompts.extracurricular import (
    EXTRACURRICULAR_PROMPT,
    EXTRACURRICULAR_SCHEMA,
    EXTRACURRICULAR_SYSTEM,
)
from app.schemas.extracurricular import ExtracurricularRequest

logger = structlog.get_logger(__name__)


class ExtracurricularServiceError(Exception):
    """Raised when Extracurricular Architect fails."""


class ExtracurricularService:
    """Business logic for Extracurricular Architect."""

    def __init__(self) -> None:
        self._gemini = get_gemini_client()

    async def design(self, request: ExtracurricularRequest) -> dict:
        """Generate 3 project ideas + positioning tip."""
        prompt = EXTRACURRICULAR_PROMPT.format(
            interests=request.interests,
            major=request.major,
            hours_per_week=request.hours_per_week,
            budget=request.budget,
            country=request.country,
            grade=request.grade,
        )

        try:
            result = await self._gemini.generate_json(
                prompt=prompt,
                schema=EXTRACURRICULAR_SCHEMA,
                system_instruction=EXTRACURRICULAR_SYSTEM,
                temperature=0.7,
                max_output_tokens=2500,
            )
        except Exception as exc:
            logger.error("extracurricular_gemini_failed", error=str(exc))
            raise ExtracurricularServiceError("AI design failed. Please try again.") from exc

        return result
