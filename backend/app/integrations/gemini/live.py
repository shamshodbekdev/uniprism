"""
Gemini Live API client.

Bidirectional voice session for Speaking practice:
  - input:  16 kHz, 16-bit, mono little-endian PCM from the user's microphone
  - output: 24 kHz, 16-bit, mono PCM audio from the model + text transcriptions

NOTE: the Live API only answers on API version ``v1alpha`` for our key —
``v1beta`` rejects the WebSocket handshake with HTTP 404.
"""

from collections.abc import AsyncIterator
from contextlib import AsyncExitStack
from dataclasses import dataclass

import structlog
from google import genai
from google.genai import types
from google.genai.live import AsyncSession

logger = structlog.get_logger(__name__)

LIVE_API_VERSION = "v1alpha"
# Tried in order at connect. gemini-3.8-live was dropped on 2026-11-22: it
# kept speaking but silently ignored all incoming audio (verified with a
# raw SDK probe); these two heard and answered the same audio correctly.
LIVE_MODELS = ("gemini-3.1-flash-live-preview", "gemini-2.5-flash-native-audio-latest")
DEFAULT_LIVE_MODEL = LIVE_MODELS[0]
INPUT_SAMPLE_RATE = 16_000
OUTPUT_SAMPLE_RATE = 24_000
INPUT_MIME_TYPE = f"audio/pcm;rate={INPUT_SAMPLE_RATE}"
# A Live connection lasts ~10 minutes, then the server sends GoAway. With a
# resumption handle we reconnect transparently; compression lifts the 15-minute
# cap on audio sessions.
MAX_RESUMES = 4
COMPRESSION_TRIGGER_TOKENS = 100_000


class GeminiLiveError(Exception):
    """Raised when a Live API session fails."""


@dataclass(slots=True)
class LiveEvent:
    """One item received from the Live session.

    Exactly one of ``audio`` / ``input_transcript`` / ``output_transcript`` is
    set, or one of the ``turn_complete`` / ``interrupted`` flags is True.
    """

    audio: bytes | None = None  # 24 kHz PCM chunk
    input_transcript: str | None = None  # what the user said
    output_transcript: str | None = None  # what the model said
    turn_complete: bool = False
    interrupted: bool = False  # user barged in; drop queued playback


def events_from_message(message: types.LiveServerMessage) -> list[LiveEvent]:
    """Flatten one Live server message into LiveEvents (pure, unit-testable)."""
    events: list[LiveEvent] = []
    content = message.server_content
    if content is None:
        return events
    if content.interrupted:
        events.append(LiveEvent(interrupted=True))
    if content.input_transcription and content.input_transcription.text:
        events.append(LiveEvent(input_transcript=content.input_transcription.text))
    if content.model_turn and content.model_turn.parts:
        for part in content.model_turn.parts:
            if part.inline_data and part.inline_data.data:
                events.append(LiveEvent(audio=part.inline_data.data))
    if content.output_transcription and content.output_transcription.text:
        events.append(LiveEvent(output_transcript=content.output_transcription.text))
    if content.turn_complete:
        events.append(LiveEvent(turn_complete=True))
    return events


class GeminiLiveClient:
    """Async wrapper around one Gemini Live API (bidiGenerateContent) session."""

    def __init__(
        self,
        api_key: str,
        model: str | None = None,
        system_instruction: str | None = None,
        voice: str | None = None,
    ) -> None:
        if not api_key:
            raise GeminiLiveError("GEMINI_API_KEY is not configured")
        self._api_key = api_key
        # An explicit model is used alone; by default fall back through LIVE_MODELS.
        self._models = (model,) if model else LIVE_MODELS
        self._model = self._models[0]
        self._system_instruction = system_instruction
        self._voice = voice
        self._stack: AsyncExitStack | None = None
        self._session: AsyncSession | None = None
        self._client: genai.Client | None = None
        self._handle: str | None = None  # latest session resumption handle
        self._resumes = 0

    @property
    def is_connected(self) -> bool:
        return self._session is not None

    def _config(self) -> types.LiveConnectConfig:
        config = types.LiveConnectConfig(
            response_modalities=[types.Modality.AUDIO],
            input_audio_transcription=types.AudioTranscriptionConfig(),
            output_audio_transcription=types.AudioTranscriptionConfig(),
            session_resumption=types.SessionResumptionConfig(handle=self._handle),
            context_window_compression=types.ContextWindowCompressionConfig(
                sliding_window=types.SlidingWindow(),
                trigger_tokens=COMPRESSION_TRIGGER_TOKENS,
            ),
        )
        if self._system_instruction:
            config.system_instruction = self._system_instruction
        if self._voice:
            config.speech_config = types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=self._voice)
                )
            )
        return config

    async def connect(self) -> None:
        """Open the Live WebSocket session (``client.aio.live.connect``)."""
        if self._session is not None:
            return
        self._client = genai.Client(
            api_key=self._api_key,
            http_options=types.HttpOptions(api_version=LIVE_API_VERSION),
        )
        last_error: Exception | None = None
        for model in self._models:
            try:
                self._stack, self._session = await self._open(model)
            except Exception as exc:
                last_error = exc
                logger.error("gemini_live_connect_failed", model=model, error=str(exc))
                continue
            self._model = model
            logger.info("gemini_live_connected", model=model)
            return
        raise GeminiLiveError("Could not connect to Gemini Live.") from last_error

    async def _open(self, model: str) -> tuple[AsyncExitStack, AsyncSession]:
        assert self._client is not None
        stack = AsyncExitStack()
        try:
            session = await stack.enter_async_context(
                self._client.aio.live.connect(model=model, config=self._config())
            )
        except BaseException:
            await stack.aclose()
            raise
        return stack, session

    async def _resume(self) -> bool:
        """Reconnect with the latest resumption handle; the conversation carries on."""
        if self._handle is None or self._resumes >= MAX_RESUMES or self._session is None:
            return False
        self._resumes += 1
        try:
            stack, session = await self._open(self._model)
        except Exception as exc:
            logger.error("gemini_live_resume_failed", model=self._model, error=str(exc))
            return False
        old_stack, self._stack, self._session = self._stack, stack, session
        logger.info("gemini_live_resumed", model=self._model, resumes=self._resumes)
        if old_stack is not None:
            try:
                await old_stack.aclose()
            except Exception as exc:
                logger.warning("gemini_live_close_failed", error=str(exc))
        return True

    @property
    def model(self) -> str:
        """The model in use (after connect: the one that accepted the session)."""
        return self._model

    def _require_session(self) -> AsyncSession:
        if self._session is None:
            raise GeminiLiveError("Live session is not connected")
        return self._session

    async def _send(self, **kwargs: object) -> None:
        session = self._require_session()
        try:
            await session.send_realtime_input(**kwargs)  # type: ignore[arg-type]
        except Exception:
            if self._session is not session:  # swapped by a resume mid-send: drop it
                return
            raise

    async def send_audio(self, audio_chunk: bytes) -> None:
        """Stream one chunk of 16 kHz PCM microphone audio to the model."""
        if not audio_chunk:
            return
        await self._send(audio=types.Blob(data=audio_chunk, mime_type=INPUT_MIME_TYPE))

    async def send_text(self, text: str) -> None:
        """Send a text cue (e.g. "start the interview") as realtime input."""
        await self._send(text=text)

    async def end_audio_stream(self) -> None:
        """Tell the model the mic was paused, so it flushes buffered audio."""
        await self._send(audio_stream_end=True)

    async def receive(self) -> AsyncIterator[LiveEvent]:
        """Yield model audio (24 kHz PCM) and transcriptions as they arrive.

        The SDK's ``receive()`` stops after every completed turn, so loop over
        turns until the server closes the session. On GoAway (or a dropped
        connection) the session is resumed with the latest handle.
        """
        while self._session is not None:
            session = self._session
            got_any = False
            go_away = False
            try:
                async for message in session.receive():
                    got_any = True
                    update = message.session_resumption_update
                    if update is not None and update.resumable and update.new_handle:
                        self._handle = update.new_handle
                    if message.go_away is not None:
                        logger.info("gemini_live_go_away", time_left=message.go_away.time_left)
                        go_away = True
                        break
                    for event in events_from_message(message):
                        yield event
            except Exception as exc:
                if self._session is not session:  # replaced by a resume meanwhile
                    continue
                logger.warning("gemini_live_receive_failed", error=repr(exc)[:200])
                if await self._resume():
                    continue
                raise
            if go_away:
                if await self._resume():
                    continue
                return
            if not got_any:  # connection closed by the server
                return

    async def close(self) -> None:
        """Close the session. Safe to call more than once."""
        stack, self._stack, self._session = self._stack, None, None
        if stack is not None:
            try:
                await stack.aclose()
            except Exception as exc:  # closing must never raise into callers
                logger.warning("gemini_live_close_failed", error=str(exc))
