"""
OpenAlex API client.

OpenAlex is a free, open catalog of scholarly works, authors, and institutions.
No API key required. Docs: https://docs.openalex.org/

We use it to find professors working in a given field and their latest papers.
"""

import asyncio
from typing import Any

import httpx
import structlog

logger = structlog.get_logger(__name__)

OPENALEX_BASE_URL = "https://api.openalex.org"
DEFAULT_TIMEOUT = 30.0
# OpenAlex OR-filters accept at most 50 values per request
AUTHOR_BATCH_SIZE = 50
AUTHOR_FIELDS = "id,display_name,works_count,cited_by_count,last_known_institutions,orcid,topics"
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

    async def get_authors(self, author_ids: list[str]) -> list[dict[str, Any]]:
        """
        Fetch many author profiles in batched requests (50 per call, run
        concurrently) instead of one request per author. Failed batches are
        skipped. IDs are raw OpenAlex IDs ("A1234567890").
        """
        batches = [
            author_ids[i : i + AUTHOR_BATCH_SIZE]
            for i in range(0, len(author_ids), AUTHOR_BATCH_SIZE)
        ]

        async def fetch(batch: list[str]) -> list[dict[str, Any]]:
            params = {
                "filter": "openalex:" + "|".join(batch),
                "per-page": AUTHOR_BATCH_SIZE,
                "select": AUTHOR_FIELDS,
            }
            data = await self._request("/authors", params=params)
            return data.get("results", [])

        results = await asyncio.gather(*(fetch(b) for b in batches), return_exceptions=True)
        authors: list[dict[str, Any]] = []
        for result in results:
            if isinstance(result, BaseException):
                logger.warning("openalex_author_batch_failed", error=str(result))
                continue
            authors.extend(result)
        return authors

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
