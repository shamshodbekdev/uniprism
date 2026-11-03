"""
Scholarship Matcher service.

Flow:
1. Load all scholarships from curated DB.
2. Pre-filter by level + country eligibility.
3. Send top 30 candidates to Gemini for ranking.
4. Return ranked matches with reasons.
"""

import json

import structlog

from app.data.scholarships import SCHOLARSHIPS
from app.integrations.gemini import get_gemini_client
from app.integrations.gemini.prompts.scholarship import (
    SCHOLARSHIP_MATCH_PROMPT,
    SCHOLARSHIP_MATCH_SCHEMA,
    SCHOLARSHIP_SYSTEM,
)
from app.schemas.scholarship import (
    ScholarshipMatch,
    ScholarshipMatchRequest,
)

logger = structlog.get_logger(__name__)


class ScholarshipServiceError(Exception):
    """Raised when Scholarship Matcher fails."""


class ScholarshipService:
    """Business logic for Scholarship Matcher."""

    def __init__(self) -> None:
        self._gemini = get_gemini_client()

    def _prefilter(self, request: ScholarshipMatchRequest) -> list[dict]:
        """Keep scholarships matching level + minimal eligibility."""
        results = []
        for s in SCHOLARSHIPS:
            # Level check
            if request.level != "any" and s["level"] not in (request.level, "any"):
                continue
            # GPA check (must be within 0.3 of min to be considered)
            if request.gpa + 0.3 < s["min_gpa"]:
                continue
            results.append(s)
        return results[:30]  # cap for token budget

    async def match(self, request: ScholarshipMatchRequest) -> tuple[list[ScholarshipMatch], int]:
        """Return ranked matches + total candidates considered."""
        candidates = self._prefilter(request)
        if not candidates:
            raise ScholarshipServiceError(
                "No scholarships match your profile. Try adjusting filters."
            )

        # Build compact candidate list for Gemini
        compact = [
            {
                "id": s["id"],
                "name": s["name"],
                "country": s["country"],
                "level": s["level"],
                "min_gpa": s["min_gpa"],
                "min_ielts": s["min_ielts"],
                "min_sat": s["min_sat"],
                "fields": s["fields"],
                "amount_usd": s["amount_usd"],
            }
            for s in candidates
        ]

        prompt = SCHOLARSHIP_MATCH_PROMPT.format(
            country=request.country,
            level=request.level,
            gpa=request.gpa,
            ielts=request.ielts or "N/A",
            sat_total=request.sat_total or "N/A",
            field=request.field,
            scholarships_json=json.dumps(compact, ensure_ascii=False),
        )

        try:
            result = await self._gemini.generate_json(
                prompt=prompt,
                schema=SCHOLARSHIP_MATCH_SCHEMA,
                system_instruction=SCHOLARSHIP_SYSTEM,
                temperature=0.2,
                max_output_tokens=2000,
            )
        except Exception as exc:
            logger.error("scholarship_gemini_failed", error=str(exc))
            raise ScholarshipServiceError("AI matching failed. Try again.") from exc

        # Build lookup
        lookup = {s["id"]: s for s in candidates}

        matches: list[ScholarshipMatch] = []
        for item in result.get("matches", []):
            s = lookup.get(item["id"])
            if not s:
                continue
            matches.append(
                ScholarshipMatch(
                    id=s["id"],
                    name=s["name"],
                    country=s["country"],
                    level=s["level"],
                    amount_usd=s["amount_usd"],
                    deadline=s["deadline"],
                    link=s["link"],
                    description=s["description"],
                    eligible=bool(item.get("eligible", False)),
                    match_score=max(0, min(100, int(item.get("match_score", 0)))),
                    reason=item.get("reason", ""),
                )
            )

        matches.sort(key=lambda m: m.match_score, reverse=True)
        return matches, len(candidates)
