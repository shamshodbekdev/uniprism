"""
OpenAlex API client.

OpenAlex is a free, open catalog of scholarly works, authors, and institutions.
No API key required. Docs: https://docs.openalex.org/

We use it to find professors working in a given field and their latest papers.
"""

from typing import Any

import httpx
import structlog

logger = structlog.get_logger(__name__)

OPENALEX_BASE_URL = "https://api.openalex.org"
DEFAULT_TIMEOUT = 30.0
# Polite pool — gives faster responses
USER_AGENT = "UniPrism/1.0 (mailto:shamshodbekdev@gmail.com)"


class OpenAlexError(Exception):
    """Raised when OpenAlex API call fails."""


class OpenAlexClient:
    """Async OpenAlex API client."""

    def __init__(
        self,
        base_url: str = OPENALEX_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        self._base_url = base_url
        self._timeout = timeout

    async def search_works(
        self,
        query: str,
        per_page: int = 5,
        from_year: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search scholarly works by topic keyword.

        Args:
            query: Search term (e.g. "quantum computing").
            per_page: Number of results (max 200).
            from_year: Filter by publication year.

        Returns:
            List of work dicts with: id, title, doi, publication_year,
            authorships, abstract (if available), cited_by_count.
        """
        params: dict[str, Any] = {
            "search": query,
            "per-page": per_page,
            "sort": "publication_date:desc",
        }
        if from_year:
            params["filter"] = f"from_publication_date:{from_year}-01-01"

        data = await self._request("/works", params=params)
        return data.get("results", [])

    async def search_authors(
        self,
        query: str,
        per_page: int = 10,
    ) -> list[dict[str, Any]]:
        """
        Search authors (professors/researchers) by topic keyword.

        Filters (free tier):
        - At least 10 works (real researchers, not students)
        - At least 100 citations (established)
        - Has a known institution
        """
        params: dict[str, Any] = {
            "search": query,
            "per-page": per_page,
            "sort": "cited_by_count:desc",
            "filter": ("works_count:>10,cited_by_count:>100,last_known_institutions.id:!null"),
        }
        data = await self._request("/authors", params=params)
        return data.get("results", [])

    async def find_experts_by_topic(
        self,
        topic: str,
        max_experts: int = 5,
    ) -> list[dict[str, Any]]:
        """
        Find experts (professors) working on a topic.

        Strategy:
        1. Search recent works on the topic.
        2. Extract unique authors from those works.
        3. Fetch full author profiles (with institution, stats).
        4. Filter: must have institution, >20 works, >200 citations.
        5. Return top-N sorted by citation count.
        """
        # Step 1: Find top cited works on topic
        works = await self.search_works(
            query=topic,
            per_page=25,
            from_year=2022,  # recent only
        )

        # Step 2: Collect unique author IDs
        author_ids: set[str] = set()
        for work in works:
            for authorship in work.get("authorships", []):
                author = authorship.get("author", {})
                author_id = author.get("id") or ""
                if author_id:
                    # Extract raw ID (e.g. "A1234567890")
                    raw_id = author_id.rsplit("/", 1)[-1]
                    author_ids.add(raw_id)

        # Step 3: Fetch each author and filter
        experts: list[dict[str, Any]] = []
        for author_id in list(author_ids)[:30]:  # limit API calls
            try:
                author = await self.get_author(author_id)
            except OpenAlexError:
                continue

            insts = author.get("last_known_institutions") or []
            if not insts:
                continue
            if author.get("works_count", 0) < 20:
                continue
            if author.get("cited_by_count", 0) < 200:
                continue

            experts.append(author)
            if len(experts) >= max_experts * 2:
                break

        # Step 4: Sort by citations, return top-N
        experts.sort(key=lambda a: a.get("cited_by_count", 0), reverse=True)
        return experts[:max_experts]

    async def get_author(self, author_id: str) -> dict[str, Any]:
        """Get detailed author info by OpenAlex ID or ORCID."""
        # Strip base URL if present
        author_id = author_id.replace(f"{OPENALEX_BASE_URL}/authors/", "")
        return await self._request(f"/authors/{author_id}")

    async def get_work(self, work_id: str) -> dict[str, Any]:
        """Get detailed work info by OpenAlex ID or DOI."""
        work_id = work_id.replace(f"{OPENALEX_BASE_URL}/works/", "")
        return await self._request(f"/works/{work_id}")

    async def _request(
        self,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Internal GET request with error handling."""
        url = f"{self._base_url}{path}"
        headers = {"User-Agent": USER_AGENT}

        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.get(url, params=params, headers=headers)
                response.raise_for_status()
                return response.json()
        except httpx.HTTPStatusError as exc:
            logger.error(
                "openalex_http_error",
                url=url,
                status=exc.response.status_code,
                body=exc.response.text[:200],
            )
            raise OpenAlexError(f"OpenAlex returned {exc.response.status_code}") from exc
        except httpx.RequestError as exc:
            logger.error("openalex_request_error", url=url, error=str(exc))
            raise OpenAlexError(f"OpenAlex request failed: {exc}") from exc


_client: OpenAlexClient | None = None


def get_openalex_client() -> OpenAlexClient:
    """Get singleton OpenAlex client."""
    global _client
    if _client is None:
        _client = OpenAlexClient()
    return _client
