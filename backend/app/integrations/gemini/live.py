"""
Gemini Live API client (skeleton).

Bidirectional voice session for Speaking practice:
  - input:  16 kHz, 16-bit, mono little-endian PCM from the user's microphone
  - output: 24 kHz, 16-bit, mono PCM audio from the model + text transcriptions

NOTE: the Live API only answers on API version ``v1alpha`` for our key —
``v1beta`` rejects the WebSocket handshake with HTTP 404.

This is a Phase 0 skeleton: only the structure is defined, the session
logic lands in Phase 1.
"""

from collections.abc import AsyncIterator
from dataclasses import dataclass

import structlog

logger = structlog.get_logger(__name__)

LIVE_API_VERSION = "v1alpha"
DEFAULT_LIVE_MODEL = "gemini-3.8-live"
INPUT_SAMPLE_RATE = 16_000
OUTPUT_SAMPLE_RATE = 24_000
INPUT_MIME_TYPE = f"audio/pcm;rate={INPUT_SAMPLE_RATE}"


class GeminiLiveError(Exception):
    """Raised when a Live API session fails."""


@dataclass(slots=True)
class LiveEvent:
    """One item received from the Live session.

    Exactly one of ``audio`` / ``input_transcript`` / ``output_transcript`` is
    set, or ``turn_complete`` is True.
    """

    audio: bytes | None = None  # 24 kHz PCM chunk
    input_transcript: str | None = None  # what the user said
    output_transcript: str | None = None  # what the model said
    turn_complete: bool = False


class GeminiLiveClient:
    """Async wrapper around one Gemini Live API (bidiGenerateContent) session."""

    def __init__(self, api_key: str, model: str = DEFAULT_LIVE_MODEL) -> None:
        if not api_key:
            raise GeminiLiveError("GEMINI_API_KEY is not configured")
        self._api_key = api_key
        self._model = model
        self._session = None  # google.genai.live.AsyncSession once connected

    @property
    def is_connected(self) -> bool:
        return self._session is not None

    async def connect(self) -> None:
        """Open the Live WebSocket session (``client.aio.live.connect``)."""
        raise NotImplementedError("Phase 1")

    async def send_audio(self, audio_chunk: bytes) -> None:
        """Stream one chunk of 16 kHz PCM microphone audio to the model."""
        raise NotImplementedError("Phase 1")

    async def receive(self) -> AsyncIterator[LiveEvent]:
        """Yield model audio (24 kHz PCM) and transcriptions as they arrive."""
        raise NotImplementedError("Phase 1")
        yield  # pragma: no cover  (makes this an async generator)

    async def close(self) -> None:
        """Close the session. Safe to call more than once."""
        self._session = None
