"""
Faculty Connect service.

Orchestrates:
1. OpenAlex: find professors working on a topic
2. OpenAlex: fetch their latest paper
3. Gemini: summarize the paper (key_finding, challenge, student_role)
4. Gemini: draft a personalized cold email
"""

from typing import Any

import structlog

from app.core.constants import COST_FACULTY_CONNECT
from app.integrations.gemini import get_gemini_client
from app.integrations.gemini.prompts.faculty import (
    COLD_EMAIL_PROMPT,
    PAPER_ANALYSIS_PROMPT,
)
from app.integrations.openalex import get_openalex_client
from app.schemas.faculty import (
    ColdEmail,
    FacultyMatch,
    FacultySearchRequest,
    PaperSummary,
    ProfessorProfile,
)

logger = structlog.get_logger(__name__)


class FacultyServiceError(Exception):
    """Raised when Faculty Connect flow fails."""


class FacultyService:
    """Business logic for Faculty Connect."""

    def __init__(self) -> None:
        self._openalex = get_openalex_client()
        self._gemini = get_gemini_client()

    async def search(
        self,
        request: FacultySearchRequest,
    ) -> list[FacultyMatch]:
        """
        Main flow: topic + student info -> list of FacultyMatch.

        For each professor:
        - Fetch their latest paper on the topic
        - AI-summarize the paper
        - AI-draft a cold email
        """
        # Step 1: Find experts
        experts = await self._openalex.find_experts_by_topic(
            topic=request.topic,
            max_experts=request.max_results,
        )
        if not experts:
            raise FacultyServiceError(f"No professors found for topic: {request.topic}")

        # Step 2: For each expert, build a full match
        matches: list[FacultyMatch] = []
        for expert in experts:
            try:
                match = await self._build_match(expert, request)
                matches.append(match)
            except Exception as exc:
                logger.warning(
                    "faculty_match_failed",
                    author=expert.get("display_name"),
                    error=str(exc),
                )
                continue

        if not matches:
            raise FacultyServiceError(
                "Failed to build any professor matches. Try a different topic."
            )
        return matches

    async def _build_match(
        self,
        expert: dict[str, Any],
        request: FacultySearchRequest,
    ) -> FacultyMatch:
        """Build one FacultyMatch (professor + paper + email)."""
        professor = self._parse_professor(expert)

        # Get their latest paper on the topic
        paper_raw = await self._get_latest_paper(expert["id"], request.topic)
        if paper_raw is None:
            raise FacultyServiceError(f"No recent paper found for {professor.name}")

        paper_summary = await self._summarize_paper(paper_raw, request.student_skills)
        email = await self._draft_email(professor, paper_summary, request)
        match_score = self._compute_match_score(professor, paper_summary)

        return FacultyMatch(
            professor=professor,
            paper=paper_summary,
            email=email,
            match_score=match_score,
        )

    def _parse_professor(self, raw: dict[str, Any]) -> ProfessorProfile:
        """Convert OpenAlex author dict -> ProfessorProfile."""
        insts = raw.get("last_known_institutions") or []
        inst = insts[0] if insts else {}
        topics = raw.get("topics") or []

        return ProfessorProfile(
            openalex_id=raw.get("id", "").rsplit("/", 1)[-1],
            name=raw.get("display_name", "Unknown"),
            institution=inst.get("display_name", "Unknown"),
            country=inst.get("country_code"),
            works_count=raw.get("works_count", 0),
            cited_by_count=raw.get("cited_by_count", 0),
            orcid=raw.get("orcid"),
            homepage_url=raw.get("homepage_url"),
            top_topics=[t.get("display_name", "") for t in topics[:5]],
        )

    async def _get_latest_paper(
        self,
        author_id: str,
        topic: str,
    ) -> dict[str, Any] | None:
        """Find author's most recent work matching the topic."""
        works = await self._openalex.search_works(
            query=topic,
            per_page=50,
            from_year=2022,
        )
        # Filter works by this author
        author_raw_id = author_id.rsplit("/", 1)[-1]
        for work in works:
            for authorship in work.get("authorships", []):
                a = authorship.get("author", {})
                author_full_id = a.get("id") or ""
                if author_full_id.endswith(author_raw_id):
                    return work
        return None

    async def _summarize_paper(
        self,
        paper_raw: dict[str, Any],
        student_skills: str,
    ) -> PaperSummary:
        """Call Gemini to summarize the paper."""
        title = paper_raw.get("title", "Untitled")
        year = paper_raw.get("publication_year")
        abstract = paper_raw.get("abstract") or paper_raw.get("abstract_inverted_index")

        # OpenAlex returns abstract as inverted index dict -> reconstruct
        if isinstance(abstract, dict):
            abstract = self._reconstruct_abstract(abstract)
        if not abstract:
            abstract = "(no abstract available)"

        prompt = PAPER_ANALYSIS_PROMPT.format(
            title=title,
            year=year or "unknown",
            abstract=abstract[:4000],
            student_skills=student_skills,
        )

        schema = {
            "type": "object",
            "properties": {
                "key_finding": {"type": "string"},
                "current_challenge": {"type": "string"},
                "student_role": {"type": "string"},
            },
            "required": ["key_finding", "current_challenge", "student_role"],
        }

        result = await self._gemini.generate_json(
            prompt=prompt,
            schema=schema,
            temperature=0.3,
        )

        return PaperSummary(
            title=title,
            year=year,
            key_finding=result["key_finding"],
            current_challenge=result["current_challenge"],
            student_role=result["student_role"],
        )

    async def _draft_email(
        self,
        professor: ProfessorProfile,
        paper: PaperSummary,
        request: FacultySearchRequest,
    ) -> ColdEmail:
        """Call Gemini to draft a personalized cold email."""
        prompt = COLD_EMAIL_PROMPT.format(
            student_name=request.student_name,
            student_skills=request.student_skills,
            professor_name=professor.name,
            institution=professor.institution,
            paper_title=paper.title,
            key_finding=paper.key_finding,
            current_challenge=paper.current_challenge,
            student_role=paper.student_role,
        )

        schema = {
            "type": "object",
            "properties": {
                "subject": {"type": "string"},
                "body": {"type": "string"},
                "word_count": {"type": "integer"},
            },
            "required": ["subject", "body", "word_count"],
        }

        result = await self._gemini.generate_json(
            prompt=prompt,
            schema=schema,
            temperature=0.6,
        )

        return ColdEmail(
            subject=result["subject"],
            body=result["body"],
            word_count=result["word_count"],
        )

    def _compute_match_score(
        self,
        professor: ProfessorProfile,
        paper: PaperSummary,
    ) -> int:
        """
        Simple heuristic match score (0-100).

        Base: 60
        + min(citations / 500, 20)  -> up to +20 for well-cited professors
        + min(works_count / 50, 10) -> up to +10 for prolific authors
        + 10 if has ORCID (verified researcher)
        """
        score = 60
        score += min(professor.cited_by_count // 500, 20)
        score += min(professor.works_count // 50, 10)
        if professor.orcid:
            score += 10
        return min(score, 100)

    @staticmethod
    def _reconstruct_abstract(inverted: dict[str, list[int]]) -> str:
        """Rebuild abstract text from OpenAlex inverted index."""
        if not inverted:
            return ""
        positions: list[tuple[int, str]] = []
        for word, idxs in inverted.items():
            for idx in idxs:
                positions.append((idx, word))
        positions.sort()
        return " ".join(word for _, word in positions)


COST_FACULTY_CONNECT = COST_FACULTY_CONNECT  # re-export for convenience
