"""OpenAlex API integration."""

from app.integrations.openalex.client import OpenAlexClient, get_openalex_client

__all__ = ["OpenAlexClient", "get_openalex_client"]
