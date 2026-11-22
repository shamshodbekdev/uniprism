"""
UniSpeak live session: bridges the browser WebSocket and a Gemini Live session.

Wire protocol (after the auth handshake done by the endpoint):

Browser -> server
  binary frame                 16 kHz mono PCM16 microphone audio
  {"type": "audio_end"}        mic paused; lets the model flush its buffer
  {"type": "end"}              user finished the session

Server -> browser
  {"type": "ready", "max_seconds": int, "session_id": int, "quota": {...},
   "scenario": str, "mode": str, "persona": {"name": str, "emotion": str}}
  binary frame                 24 kHz mono PCM16 model audio
  {"type": "transcript", "role": "user" | "model", "text": str}
  {"type": "emotion", "value": "happy" | ...}   Daily Talk only, after AI turns
  {"type": "interrupted"}      user barged in; drop queued playback
  {"type": "turn_complete"}
  {"type": "session_end", "reason": str, "transcript": [{"role", "text"}]}
  {"type": "evaluating"}       scoring started (sent by the endpoint)
  {"type": "evaluation", "session_id": int, "result": {...}}
  {"type": "evaluation_unavailable", "reason": "too_short" | "failed"}
  {"type": "error", "message": str}
"""

import asyncio
import contextlib
import json
from collections.abc import Awaitable, Callable, Iterator
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

import structlog
from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.integrations.gemini.live import GeminiLiveClient, GeminiLiveError, LiveEvent
from app.integrations.gemini.prompts.unispeak import Scenario, render_prompt
from app.repositories.speaking import SpeakingSessionRepository
from app.services.admin_service import local_day_start
from app.services.unispeak_scoring import SpeechRecorder, classify_emotion

logger = structlog.get_logger(__name__)

MAX_SESSION_SECONDS = 15 * 60  # hard ceiling; each scenario sets its own limit
MAX_AUDIO_CHUNK_BYTES = 64 * 1024  # 16 kHz PCM16 = 32 KB/s; browsers send ~100 ms chunks
MAX_FIELD_LEN = 120
DAILY_SESSION_LIMIT = 5  # per user per Tashkent calendar day, all sections together

EmotionClassifier = Callable[[str, str], Awaitable[str | None]]

# One live session per user at a time (the API runs a single uvicorn worker).
_active_users: set[int] = set()


class SessionBusyError(Exception):
    """The user already has a live session open."""


@contextlib.contextmanager
def claim_user_slot(user_id: int) -> Iterator[None]:
    if user_id in _active_users:
        raise SessionBusyError
    _active_users.add(user_id)
    try:
        yield
    finally:
        _active_users.discard(user_id)


def clean_field(value: object) -> str:
    return " ".join(str(value or "").split())[:MAX_FIELD_LEN]


@dataclass(frozen=True)
class Quota:
    limit: int
    used: int
    resets_at: datetime

    @property
    def remaining(self) -> int:
        return max(0, self.limit - self.used)

    def as_dict(self) -> dict[str, Any]:
        return {
            "limit": self.limit,
            "used": self.used,
            "remaining": self.remaining,
            "resets_at": self.resets_at.isoformat(),
        }


async def get_quota(db: AsyncSession, user_id: int, now: datetime | None = None) -> Quota:
    day_start = local_day_start(now)
    used = await SpeakingSessionRepository(db).count_since(user_id, day_start)
    return Quota(DAILY_SESSION_LIMIT, used, day_start + timedelta(days=1))


@dataclass
class Transcript:
    """Merges streamed transcription fragments into whole speaker turns."""

    turns: list[dict[str, str]] = field(default_factory=list)

    def add(self, role: str, fragment: str) -> None:
        if not fragment:
            return
        if self.turns and self.turns[-1]["role"] == role:
            self.turns[-1]["text"] += fragment
        else:
            self.turns.append({"role": role, "text": fragment})

    def last(self, role: str) -> str:
        for turn in reversed(self.turns):
            if turn["role"] == role:
                return turn["text"]
        return ""

    def as_list(self) -> list[dict[str, str]]:
        cleaned = ({"role": t["role"], "text": " ".join(t["text"].split())} for t in self.turns)
        return [t for t in cleaned if t["text"]]


class LiveInterviewSession:
    """One browser <-> Gemini Live bridge. ``run()`` returns when it is over."""

    def __init__(
        self,
        websocket: WebSocket,
        *,
        user_id: int,
        scenario: Scenario,
        gender: str = "female",
        university: str = "",
        major: str = "",
        client: GeminiLiveClient | None = None,
        max_seconds: float | None = None,
        ready_info: dict[str, Any] | None = None,
        emotion_classifier: EmotionClassifier | None = None,
    ) -> None:
        self._ws = websocket
        self._user_id = user_id
        self.scenario = scenario
        self.persona_name = scenario.persona_name(gender)
        self._max_seconds = min(max_seconds or scenario.max_seconds, MAX_SESSION_SECONDS)
        self._ready_info = ready_info or {}
        self._emotion = scenario.emotion
        self._classify = (
            (emotion_classifier or classify_emotion) if scenario.mode == "daily" else None
        )
        self._side_tasks: set[asyncio.Task[None]] = set()
        prompt = render_prompt(
            scenario,
            gender=gender,
            university=clean_field(university),
            major=clean_field(major),
        )
        self._client = client or GeminiLiveClient(
            api_key=settings.gemini_api_key,
            system_instruction=prompt,
            voice=scenario.voice(gender),
        )
        self.transcript = Transcript()
        self.recorder = SpeechRecorder()

    async def _send_json(self, payload: dict[str, Any]) -> None:
        await self._ws.send_text(json.dumps(payload))

    async def _upstream(self) -> str:
        """Browser -> Gemini. Returns the reason the user side stopped."""
        while True:
            message = await self._ws.receive()
            if message["type"] == "websocket.disconnect":
                return "client_disconnected"
            data = message.get("bytes")
            if data is not None:
                if len(data) > MAX_AUDIO_CHUNK_BYTES:
                    await self._send_json({"type": "error", "message": "Audio chunk too large."})
                    return "protocol_error"
                self.recorder.add(data)
                await self._client.send_audio(data)
                continue
            try:
                control = json.loads(message.get("text") or "")
            except ValueError:
                continue
            kind = control.get("type") if isinstance(control, dict) else None
            if kind == "end":
                return "user_ended"
            if kind == "audio_end":
                await self._client.end_audio_stream()

    async def _downstream(self) -> str:
        """Gemini -> browser. Returns when the model side closes."""
        async for event in self._client.receive():
            await self._forward(event)
        return "model_closed"

    async def _forward(self, event: LiveEvent) -> None:
        if event.audio is not None:
            await self._ws.send_bytes(event.audio)
        elif event.input_transcript is not None:
            self.transcript.add("user", event.input_transcript)
            await self._send_json(
                {"type": "transcript", "role": "user", "text": event.input_transcript}
            )
        elif event.output_transcript is not None:
            self.transcript.add("model", event.output_transcript)
            await self._send_json(
                {"type": "transcript", "role": "model", "text": event.output_transcript}
            )
        elif event.interrupted:
            await self._send_json({"type": "interrupted"})
        elif event.turn_complete:
            await self._send_json({"type": "turn_complete"})
            self._react_to_last_turn()

    def _react_to_last_turn(self) -> None:
        """Daily Talk: classify the AI's last line and update the avatar's mood."""
        if self._classify is None:
            return
        line = self.transcript.last("model")
        if not line:
            return
        task = asyncio.create_task(self._send_emotion(line))
        self._side_tasks.add(task)
        task.add_done_callback(self._side_tasks.discard)

    async def _send_emotion(self, line: str) -> None:
        assert self._classify is not None
        emotion = await self._classify(line, self.scenario.emotion)
        if emotion and emotion != self._emotion:
            self._emotion = emotion
            with contextlib.suppress(Exception):
                await self._send_json({"type": "emotion", "value": emotion})

    async def run(self) -> str:
        """Run the bridge until the user ends, disconnects, or time runs out."""
        try:
            await self._client.connect()
        except GeminiLiveError:
            await self._send_json(
                {"type": "error", "message": "The AI speaker is unavailable. Try again later."}
            )
            return "connect_failed"

        reason = "unknown"
        tasks: list[asyncio.Task[str]] = []
        try:
            await self._send_json(
                {
                    "type": "ready",
                    "max_seconds": self._max_seconds,
                    "scenario": self.scenario.key,
                    "mode": self.scenario.mode,
                    "persona": {"name": self.persona_name, "emotion": self.scenario.emotion},
                    **self._ready_info,
                }
            )
            await self._client.send_text(self.scenario.kickoff)

            tasks = [
                asyncio.create_task(self._upstream()),
                asyncio.create_task(self._downstream()),
            ]
            done, _ = await asyncio.wait(
                tasks, timeout=self._max_seconds, return_when=asyncio.FIRST_COMPLETED
            )
            if not done:
                reason = "time_limit"
            else:
                task = done.pop()
                exc = task.exception()
                if isinstance(exc, WebSocketDisconnect):
                    reason = "client_disconnected"
                elif exc is not None:
                    logger.error("live_interview_failed", user_id=self._user_id, error=repr(exc))
                    reason = "error"
                else:
                    reason = task.result()
        finally:
            for task in [*tasks, *self._side_tasks]:
                task.cancel()
            for task in [*tasks, *self._side_tasks]:
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await task
            await self._client.close()

        if reason != "client_disconnected":
            with contextlib.suppress(Exception):
                await self._send_json(
                    {
                        "type": "session_end",
                        "reason": reason,
                        "transcript": self.transcript.as_list(),
                    }
                )
        logger.info(
            "live_interview_ended",
            user_id=self._user_id,
            scenario=self.scenario.key,
            reason=reason,
            turns=len(self.transcript.turns),
            speech_seconds=round(self.recorder.seconds),
        )
        return reason
