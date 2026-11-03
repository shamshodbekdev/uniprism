"""Match Assessment service — Gemini profile evaluation."""

import structlog

from app.integrations.gemini import get_gemini_client
from app.integrations.gemini.prompts.match import (
    MATCH_ASSESSMENT_PROMPT,
    MATCH_ASSESSMENT_SCHEMA,
    MATCH_ASSESSMENT_SYSTEM,
)
from app.schemas.match import MatchAssessmentRequest

logger = structlog.get_logger(__name__)


class MatchServiceError(Exception):
    """Raised when Match Assessment fails."""


DISCLAIMER = (
    "This is a profile strength assessment, not an admission probability. "
    "Universities consider many factors beyond scores."
)


class MatchService:
    """Business logic for Match Assessment."""

    def __init__(self) -> None:
        self._gemini = get_gemini_client()

    async def assess(self, request: MatchAssessmentRequest) -> dict:
        """Run Gemini evaluation, return structured result."""
        prompt = MATCH_ASSESSMENT_PROMPT.format(
            target_university=request.target_university,
            sat_total=request.sat_total or "N/A",
            sat_math=request.sat_math or "N/A",
            sat_ebrw=request.sat_ebrw or "N/A",
            ielts=request.ielts or "N/A",
            toefl=request.toefl or "N/A",
            gpa=request.gpa,
            extracurriculars=", ".join(request.extracurriculars) or "None listed",
            intended_major=request.intended_major or "Undecided",
            country=request.country,
        )

        try:
            result = await self._gemini.generate_json(
                prompt=prompt,
                schema=MATCH_ASSESSMENT_SCHEMA,
                system_instruction=MATCH_ASSESSMENT_SYSTEM,
                temperature=0.3,
            )
        except Exception as exc:
            logger.error("match_gemini_failed", error=str(exc))
            raise MatchServiceError("AI assessment failed. Please try again.") from exc

        # Clamp overall
        result["overall_score"] = max(0, min(100, int(result.get("overall_score", 0))))

        # Ensure category matches score
        score = result["overall_score"]
        if score >= 85:
            result["category"] = "Likely"
        elif score >= 70:
            result["category"] = "Match"
        elif score >= 55:
            result["category"] = "Reach"
        else:
            result["category"] = "High Reach"

        # Clamp dimensions
        for k in result["dimensions"]:
            result["dimensions"][k] = max(0, min(100, int(result["dimensions"][k])))

        return result
