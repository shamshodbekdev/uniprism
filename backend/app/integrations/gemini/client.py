"""
Google Gemini AI client wrapper.

Provides async structured generation with retries, model fallback,
and JSON schema support. Uses the new `google-genai` SDK (v2.x).
"""

import asyncio
import json
from typing import Any

import structlog
from google import genai
from google.genai import errors as genai_errors, types

from app.core.config import settings

logger = structlog.get_logger(__name__)


class GeminiError(Exception):
    """Raised when Gemini API call fails after retries."""


# Fallback order: primary first, then lighter/older models
# Gemini 503 = model overloaded, try next in list
MODEL_FALLBACKS = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-flash-lite-latest",
    "gemini-3.8-flash",
]

# Retry config
MAX_RETRIES = 4
INITIAL_BACKOFF = 10
BACKOFF_MULTIPLIER = 2


class GeminiClient:
    """Async wrapper around Google Gemini SDK."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: int | None = None,
    ) -> None:
        self._api_key = api_key or settings.gemini_api_key
        self._primary_model = model or settings.gemini_model
        self._timeout = timeout_seconds or settings.gemini_timeout_seconds

        if not self._api_key:
            raise GeminiError("GEMINI_API_KEY is not configured")

        self._client = genai.Client(api_key=self._api_key)

        # Build model list: primary first, then fallbacks
        self._models: list[str] = [self._primary_model]
        for m in MODEL_FALLBACKS:
            if m not in self._models:
                self._models.append(m)

    async def generate_text(
        self,
        prompt: str,
        system_instruction: str | None = None,
        temperature: float = 0.7,
        max_output_tokens: int | None = None,
    ) -> str:
        """Generate free-form text response."""
        config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_output_tokens or settings.gemini_max_tokens,
        )
        if system_instruction:
            config.system_instruction = system_instruction

        return await self._call_with_retry(  # type: ignore[return-value]
            prompt=prompt,
            config=config,
            parse_json=False,
        )

    async def generate_json(
        self,
        prompt: str,
        schema: dict[str, Any] | type,
        system_instruction: str | None = None,
        temperature: float = 0.3,
        max_output_tokens: int | None = None,
    ) -> dict[str, Any]:
        """Generate structured JSON response validated against schema."""
        config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_output_tokens or settings.gemini_max_tokens,
            response_mime_type="application/json",
            response_schema=schema,
        )
        if system_instruction:
            config.system_instruction = system_instruction

        return await self._call_with_retry(  # type: ignore[return-value]
            prompt=prompt,
            config=config,
            parse_json=True,
        )

    async def generate_json_quick(
        self,
        contents: Any,
        schema: dict[str, Any],
        *,
        models: list[str],
        system_instruction: str | None = None,
        temperature: float = 0.2,
        per_model_timeout: float = 60,
        max_output_tokens: int | None = None,
        thinking_budget: int | None = None,
    ) -> dict[str, Any]:
        """One attempt per model, in order, with a per-call timeout.

        For latency-sensitive calls (the user is waiting on screen): an
        overloaded model is skipped at once instead of backed off for minutes.
        ``contents`` may mix text and ``types.Part`` (e.g. audio).
        """
        config = types.GenerateContentConfig(
            temperature=temperature,
            max_output_tokens=max_output_tokens or settings.gemini_max_tokens,
            response_mime_type="application/json",
            response_schema=schema,
            system_instruction=system_instruction,
        )
        if thinking_budget is not None:
            # Unlimited thinking made scoring take ~40 s; 1k tokens scores the same in ~5 s.
            config.thinking_config = types.ThinkingConfig(thinking_budget=thinking_budget)
        last_error: Exception | None = None
        for model in models:
            try:
                response = await asyncio.wait_for(
                    self._client.aio.models.generate_content(
                        model=model, contents=contents, config=config
                    ),
                    per_model_timeout,
                )
                result = json.loads(response.text or "")
                if isinstance(result, dict):
                    return result
                last_error = GeminiError("non-object JSON")
            except (genai_errors.APIError, json.JSONDecodeError, TimeoutError) as exc:
                last_error = exc
                logger.warning("gemini_quick_failed", model=model, error=repr(exc)[:200])
        raise GeminiError(f"All models failed. Last error: {last_error!r}")

    async def _call_with_retry(
        self,
        prompt: str,
        config: types.GenerateContentConfig,
        parse_json: bool,
    ) -> str | dict[str, Any]:
        """
        Call Gemini with model fallback + exponential backoff.

        Strategy:
        - For each model in fallback list:
          - Retry MAX_RETRIES times with exponential backoff
          - If 503 (overloaded) -> try next model
          - If 404 (model gone) -> try next model immediately
          - If 429 (rate limit) -> long backoff, then try next
        """
        last_error: Exception | None = None

        for model in self._models:
            for attempt in range(MAX_RETRIES):
                try:
                    response = await self._client.aio.models.generate_content(
                        model=model,
                        contents=prompt,
                        config=config,
                    )
                    text = response.text or ""

                    if parse_json:
                        return json.loads(text)
                    return text

                except genai_errors.APIError as exc:
                    last_error = exc
                    code = getattr(exc, "code", None)

                    logger.warning(
                        "gemini_api_error",
                        model=model,
                        attempt=attempt + 1,
                        max_retries=MAX_RETRIES,
                        code=code,
                    )

                    # 404 (model gone) -> skip to next model immediately
                    if code == 404:
                        break

                    # 503 (overloaded) -> exponential backoff, retry same model
                    if code == 503:
                        if attempt < MAX_RETRIES - 1:
                            wait = INITIAL_BACKOFF * (BACKOFF_MULTIPLIER**attempt)
                            await asyncio.sleep(wait)
                            continue
                        break

                    # 429 (rate limit) -> long wait
                    if code == 429:
                        await asyncio.sleep(INITIAL_BACKOFF * 2)
                        continue

                    # Other errors -> exponential backoff
                    if attempt < MAX_RETRIES - 1:
                        await asyncio.sleep(INITIAL_BACKOFF * (BACKOFF_MULTIPLIER**attempt))

                except json.JSONDecodeError as exc:
                    last_error = exc
                    logger.warning(
                        "gemini_json_decode_error",
                        model=model,
                        attempt=attempt + 1,
                    )
                    if attempt < MAX_RETRIES - 1:
                        await asyncio.sleep(INITIAL_BACKOFF)

        raise GeminiError(f"Gemini call failed across all models. Last error: {last_error}")


_client: GeminiClient | None = None


def get_gemini_client() -> GeminiClient:
    """Get singleton Gemini client (lazy init)."""
    global _client
    if _client is None:
        _client = GeminiClient()
    return _client
