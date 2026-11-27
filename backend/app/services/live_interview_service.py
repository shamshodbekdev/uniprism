"""
UniSpeak live session: bridges the browser WebSocket and a Gemini Live session,
and conducts the session plan (exam stages, timers, task cards).

Wire protocol (after the auth handshake done by the endpoint):

Browser -> server
  binary frame                 16 kHz mono PCM16 microphone audio
  {"type": "audio_end"}        mic paused; lets the model flush its buffer
  {"type": "next"}             candidate is done with this answer / preparation
  {"type": "help"}             "Explain in Uzbek" during a scripted answer
  {"type": "end"}              user finished the session

Server -> browser
  {"type": "ready", "max_seconds": int, "session_id": int, "quota": {...},
   "scenario": str, "mode": str, "parts": [str], "uzbek": bool,
   "persona": {"name": str, "emotion": str}}
  {"type": "stage", "index": int, "total": int, "kind": str, "part": str,
   "label": str, "phase": "listen" | "answer" | "prep" | "talk" | "closing",
   "seconds": int | None, "card": {...} | None}
  binary frame                 24 kHz mono PCM16 model audio
  {"type": "transcript", "role": "user" | "model", "text": str}
  {"type": "transcript_sync", "turns": [{"role", "text"}]}   full transcript, sent
                               when a scripted answer's words arrive (the
                               examiner model does not hear those answers; they
                               are recorded and transcribed separately)
  {"type": "emotion", "value": "happy" | ...}   Daily Talk only, after AI turns
  {"type": "notice", "code": "not_heard"}      we hear speech but get no words
  {"type": "interrupted"}      user barged in; drop queued playback
  {"type": "turn_complete"}
  {"type": "finished"}         the test is over; client sends "end" once the
                               last line has played (the server also ends it)
  {"type": "session_end", "reason": str, "counted": bool,
   "transcript": [{"role", "text"}]}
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
from app.integrations.gemini.prompts.unispeak import (
    Scenario,
    SessionPlan,
    Stage,
    build_plan,
    help_cue,
    is_closing_line,
    resolve_scenario,
)
from app.repositories.speaking import SpeakingSessionRepository
from app.services.admin_service import local_day_start
from app.services.premium import PLAN_FREE, plan_of
from app.services.unispeak_scoring import (
    SpeechRecorder,
    classify_emotion,
    transcribe_answer,
    user_word_count,
)

logger = structlog.get_logger(__name__)

MAX_SESSION_SECONDS = 16 * 60  # hard ceiling; each scenario sets its own limit
MAX_AUDIO_CHUNK_BYTES = 64 * 1024  # 16 kHz PCM16 = 32 KB/s; browsers send ~100 ms chunks
MAX_FIELD_LEN = 120
DAILY_SESSION_LIMIT = 5  # per user per Tashkent calendar day, all sections together

# Conductor timings (seconds).
CUE_TURN_TIMEOUT = 45  # longest the model may take to deliver one cue (reading a card)
ANSWER_SILENCE_ADVANCE = 8  # the candidate spoke, then stayed silent this long: move on
TALK_QUIET_GAP = 1.2  # end a free-talk part only after this much user silence...
TALK_QUIET_MAX_WAIT = 12  # ...but never wait longer than this past the budget
FINISH_GRACE = 15  # after "finished", wait this long for the client's "end"
NOT_HEARD_SPEECH_SECONDS = 20  # this much speech sent to the AI with no words back = not heard
TRANSCRIBE_WAIT = 20  # at the end, wait this long for scripted answers' transcripts
PCM_BYTES_PER_SECOND = 32_000  # 16 kHz mono PCM16

# A finished session counts toward the daily limit only if the AI heard at
# least this many of the user's words; less means a technical problem.
MIN_HEARD_WORDS = 8

EmotionClassifier = Callable[[str, str], Awaitable[str | None]]
Transcriber = Callable[[bytes], Awaitable[str]]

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


# Sent as limit/remaining on paid plans, so app builds that predate the
# `unlimited` flag (and only compare numbers) never block them.
UNLIMITED_DISPLAY = 999


@dataclass(frozen=True)
class Quota:
    limit: int
    used: int
    resets_at: datetime
    unlimited: bool = False  # a paid plan (Premium or VIP)
    plan: str = PLAN_FREE  # plan in force: "free" | "premium" | "vip"

    @property
    def remaining(self) -> int:
        if self.unlimited:
            return UNLIMITED_DISPLAY
        return max(0, self.limit - self.used)

    def as_dict(self) -> dict[str, Any]:
        return {
            "limit": UNLIMITED_DISPLAY if self.unlimited else self.limit,
            "used": self.used,
            "remaining": self.remaining,
            "resets_at": self.resets_at.isoformat(),
            "unlimited": self.unlimited,
            "plan": self.plan,
        }


async def get_quota(db: AsyncSession, user_id: int, now: datetime | None = None) -> Quota:
    """Today's sessions (Tashkent day): DAILY_SESSION_LIMIT, or unlimited on a paid plan."""
    day_start = local_day_start(now)
    used = await SpeakingSessionRepository(db).count_since(user_id, day_start)
    plan = await plan_of(db, user_id, now)
    return Quota(
        DAILY_SESSION_LIMIT, used, day_start + timedelta(days=1), plan != PLAN_FREE, plan
    )


MENTOR_HISTORY_SESSIONS = 5
MENTOR_NOTE_ITEMS = 3


async def mentor_notes(db: AsyncSession, user_id: int) -> str:
    """What the Personal Mentor knows: the student's last scored sessions."""
    rows = await SpeakingSessionRepository(db).list_for_user(user_id, limit=20)
    lines: list[str] = []
    for row in rows:
        ev = row.evaluation
        if not isinstance(ev, dict):
            continue
        scenario = resolve_scenario(row.persona)
        when = row.created_at.strftime("%d %b") if row.created_at else ""
        head = f"- {when} {scenario.title}: {row.score_label or 'scored'}"
        if ev.get("estimated_cefr"):
            head += f" (about CEFR {ev['estimated_cefr']})"
        lines.append(clean_note(head))
        for key, label in (("improvements", "to improve"), ("strengths", "strong")):
            items = [clean_note(i) for i in (ev.get(key) or [])[:MENTOR_NOTE_ITEMS]]
            if items:
                lines.append(f"  {label}: " + "; ".join(i for i in items if i))
        fixes = [
            clean_note(f"'{c.get('original')}' -> '{c.get('better')}'")
            for c in (ev.get("corrections") or [])[:2]
            if isinstance(c, dict)
        ]
        if fixes:
            lines.append("  mistakes: " + "; ".join(fixes))
        if len([ln for ln in lines if ln.startswith("- ")]) >= MENTOR_HISTORY_SESSIONS:
            break
    return "\n".join(lines)


def clean_note(text: object) -> str:
    return " ".join(str(text or "").split())[:200]


def stored_end_reason(reason: str, turns: list[dict[str, str]]) -> str:
    """The end_reason to save. Sessions where the AI barely heard the user are
    saved as "no_speech", which (like errors) does not count toward the limit."""
    if reason in ("connect_failed", "error"):
        return reason
    return reason if user_word_count(turns) >= MIN_HEARD_WORDS else "no_speech"


def is_counted(end_reason: str) -> bool:
    return end_reason not in ("connect_failed", "error", "no_speech")


@dataclass
class Transcript:
    """Merges streamed transcription fragments into whole speaker turns."""

    turns: list[dict[str, str]] = field(default_factory=list)

    def add(self, role: str, fragment: str) -> None:
        if not fragment:
            return
        last = self.turns[-1] if self.turns else None
        if last is not None and last["role"] == role and "slot" not in last and "done" not in last:
            last["text"] += fragment
        else:
            self.turns.append({"role": role, "text": fragment})

    def end_turn(self, role: str) -> None:
        """The speaker finished a turn: their next words start a new one."""
        if self.turns and self.turns[-1]["role"] == role:
            self.turns[-1]["done"] = "1"

    def reserve(self, role: str) -> int:
        """Hold a place for a turn whose words arrive later (a scripted answer)."""
        self.turns.append({"role": role, "text": "", "slot": "1"})
        return len(self.turns) - 1

    def fill(self, index: int, text: str) -> None:
        self.turns[index]["text"] = text

    def last(self, role: str) -> str:
        for turn in reversed(self.turns):
            if turn["role"] == role:
                return turn["text"]
        return ""

    def has_role(self, role: str) -> bool:
        return any(t["role"] == role and t["text"].strip() for t in self.turns)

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
        uzbek: bool = True,
        client: GeminiLiveClient | None = None,
        max_seconds: float | None = None,
        ready_info: dict[str, Any] | None = None,
        emotion_classifier: EmotionClassifier | None = None,
        transcriber: Transcriber | None = None,
        plan: SessionPlan | None = None,
        notes: str = "",
    ) -> None:
        self._ws = websocket
        self._user_id = user_id
        self.scenario = scenario
        self.persona_name = scenario.persona_name(gender)
        self._max_seconds = min(max_seconds or scenario.max_seconds, MAX_SESSION_SECONDS)
        self._ready_info = ready_info or {}
        self._uzbek = uzbek
        self._emotion = scenario.emotion
        self._classify = (
            (emotion_classifier or classify_emotion) if scenario.mode == "daily" else None
        )
        self._transcriber = transcriber
        self._side_tasks: set[asyncio.Task[None]] = set()
        self._transcribing: set[asyncio.Task[None]] = set()
        self.plan = plan or build_plan(
            scenario,
            gender=gender,
            university=clean_field(university),
            major=clean_field(major),
            uzbek=uzbek,
            notes=notes,
        )
        self._client = client or GeminiLiveClient(
            api_key=settings.gemini_api_key,
            system_instruction=self.plan.prompt,
            voice=scenario.voice(gender),
        )
        self.transcript = Transcript()
        self.recorder = SpeechRecorder()

        # Conductor state.
        self.stage_index = -1
        self._suppress = False  # examiner stays silent: drop model output
        self._drain = False  # drop a suppressed turn still streaming after a new cue
        # The mic goes to the model only in free-talk stages; in scripted stages
        # it is dropped (examiner speaking, preparation) or recorded (answers).
        self._mic_open = False
        self._model_active = False  # a model turn is streaming right now
        self._turn_done = asyncio.Event()  # set when a forwarded model turn ends
        self._wake = asyncio.Event()  # the client pressed "next" or "help"
        self._want_next = False
        self._want_help = False
        self._answer: SpeechRecorder | None = None  # recording a scripted answer
        self._closed_by_model = asyncio.Event()  # the model said its closing line
        self._finished = False
        self._last_voice = 0.0  # loop time of the last voiced mic chunk
        self._heard_seconds = 0.0  # speech the examiner model was sent
        self._notified_not_heard = False

    # ------------------------------------------------------------ plumbing

    async def _send_json(self, payload: dict[str, Any]) -> None:
        await self._ws.send_text(json.dumps(payload))

    def _now(self) -> float:
        return asyncio.get_running_loop().time()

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
                if self._answer is None and not self._mic_open:
                    continue
                voiced = self.recorder.add(data)
                if voiced:
                    self._last_voice = self._now()
                if self._answer is not None:  # scripted answer: recorded, not sent
                    self._answer.add(data)
                    continue
                if voiced:
                    self._heard_seconds += len(data) / PCM_BYTES_PER_SECOND
                await self._client.send_audio(data)
                continue
            try:
                control = json.loads(message.get("text") or "")
            except ValueError:
                continue
            kind = control.get("type") if isinstance(control, dict) else None
            if kind == "end":
                return "completed" if self._finished else "user_ended"
            if kind in ("next", "help"):
                if kind == "next":
                    self._want_next = True
                else:
                    self._want_help = True
                self._wake.set()
            elif kind == "audio_end" and self._mic_open:
                await self._client.end_audio_stream()

    async def _downstream(self) -> str:
        """Gemini -> browser. Returns when the model side closes."""
        async for event in self._client.receive():
            await self._forward(event)
        return "model_closed"

    async def _forward(self, event: LiveEvent) -> None:
        if event.input_transcript is not None:
            self.transcript.add("user", event.input_transcript)
            await self._send_json(
                {"type": "transcript", "role": "user", "text": event.input_transcript}
            )
            return
        if event.turn_complete or event.interrupted:
            self._model_active = False
            if self._drain:  # end of a suppressed turn that outlived its window
                self._drain = False
                return
            if self._suppress:
                return
            if event.interrupted:
                await self._send_json({"type": "interrupted"})
            else:
                await self._send_json({"type": "turn_complete"})
                self.transcript.end_turn("model")
                if is_closing_line(self.transcript.last("model")):
                    self._closed_by_model.set()
                self._react_to_last_turn()
            self._turn_done.set()
            return
        # Model output (audio or its transcript).
        self._model_active = True
        if self._suppress or self._drain:
            return
        if event.audio is not None:
            await self._ws.send_bytes(event.audio)
        elif event.output_transcript is not None:
            self.transcript.add("model", event.output_transcript)
            await self._send_json(
                {"type": "transcript", "role": "model", "text": event.output_transcript}
            )

    def _spawn(self, coro: Awaitable[None]) -> None:
        task = asyncio.ensure_future(coro)
        self._side_tasks.add(task)
        task.add_done_callback(self._side_tasks.discard)

    def _react_to_last_turn(self) -> None:
        """Daily Talk: classify the AI's last line and update the avatar's mood."""
        if self._classify is None:
            return
        line = self.transcript.last("model")
        if line:
            self._spawn(self._send_emotion(line))

    async def _send_emotion(self, line: str) -> None:
        assert self._classify is not None
        emotion = await self._classify(line, self.scenario.emotion)
        if emotion and emotion != self._emotion:
            self._emotion = emotion
            with contextlib.suppress(Exception):
                await self._send_json({"type": "emotion", "value": emotion})

    # ------------------------------------------------------------ conductor

    async def _send_stage(self, stage: Stage, phase: str, seconds: int | None = None) -> None:
        await self._send_json(
            {
                "type": "stage",
                "index": self.stage_index,
                "total": len(self.plan.stages),
                "kind": stage.kind,
                "part": stage.part,
                "label": stage.label,
                "phase": phase,
                "seconds": seconds,
                "card": stage.card.as_dict() if stage.card else None,
            }
        )

    async def _deliver(self, cue: str, *, wait: bool) -> None:
        """Send a cue to the model; optionally wait until it has said its turn."""
        if self._suppress and self._model_active:
            self._drain = True  # the leftover suppressed turn must not leak out
        self._suppress = False
        self._turn_done.clear()
        await self._client.send_text(cue)
        if wait:
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._turn_done.wait(), CUE_TURN_TIMEOUT)

    async def _wait_window(
        self, seconds: int, *, advance_on_silence: bool, stage: Stage | None = None
    ) -> None:
        """Answer / preparation window: ends on time, on "next", or after the
        candidate has spoken and then gone quiet. "help" (answers only) makes
        the examiner explain the question in Uzbek, with the clock paused."""
        self._want_next = self._want_help = False
        self._wake.clear()
        start = self._now()
        deadline = start + seconds
        while self._now() < deadline and not self._want_next:
            now = self._now()
            if (
                advance_on_silence
                and self._last_voice > start
                and now - self._last_voice >= ANSWER_SILENCE_ADVANCE
            ):
                break
            if self._want_help:
                self._want_help = False
                if stage is not None and self._uzbek:
                    left = deadline - now
                    await self._deliver(help_cue(), wait=True)
                    self._suppress = True
                    start = self._now()
                    deadline = start + left
                    await self._send_stage(stage, "answer", round(left))
                continue
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._wake.wait(), 0.25)
            self._wake.clear()

    async def _record_answer(self, stage: Stage) -> None:
        """A scripted answer: recorded and transcribed apart from the examiner,
        so the model never reacts to it (it would ad-lib and break the script)."""
        self._answer = SpeechRecorder()
        try:
            await self._send_stage(stage, "answer", stage.seconds)
            await self._wait_window(stage.seconds, advance_on_silence=True, stage=stage)
        finally:
            answer, self._answer = self._answer, None
        wav = answer.wav()
        if wav is None:
            return
        slot = self.transcript.reserve("user")
        task = asyncio.ensure_future(self._fill_answer(slot, wav))
        self._transcribing.add(task)
        task.add_done_callback(self._transcribing.discard)

    async def _fill_answer(self, slot: int, wav: bytes) -> None:
        transcribe = self._transcriber or transcribe_answer
        text = await transcribe(wav)
        if not text:
            return
        self.transcript.fill(slot, text)
        with contextlib.suppress(Exception):
            await self._send_json({"type": "transcript_sync", "turns": self.transcript.as_list()})

    async def _wait_talk(self, seconds: int) -> None:
        """Free conversation: run for the budget, then end at a quiet moment."""
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(self._closed_by_model.wait(), seconds)
            return
        hard_stop = self._now() + TALK_QUIET_MAX_WAIT
        while self._now() < hard_stop:
            quiet = self._now() - self._last_voice >= TALK_QUIET_GAP
            if quiet and not self._model_active:
                return
            await asyncio.sleep(0.2)

    async def _run_stage(self, stage: Stage) -> None:
        self._mic_open = stage.kind == "talk"
        if stage.kind == "prep":
            await self._send_stage(stage, "prep", stage.seconds)
            self._suppress = True  # nothing from the examiner while they prepare
            await self._wait_window(stage.seconds, advance_on_silence=False)
            return
        if stage.kind == "talk":
            await self._send_stage(stage, "talk", stage.seconds)
            await self._deliver(stage.cue, wait=False)
            await self._wait_talk(stage.seconds)
            return
        if stage.kind == "close":
            await self._send_stage(stage, "closing")
            await self._deliver(stage.cue, wait=True)
            return
        await self._send_stage(stage, "listen")
        await self._deliver(stage.cue, wait=True)
        if stage.kind == "ask":
            self._suppress = True  # the examiner stays silent while they answer
            await self._record_answer(stage)

    async def _conduct(self) -> str:
        """Run the plan's stages in order. Returns when the session is over."""
        stages = self.plan.stages
        for index, stage in enumerate(stages):
            self.stage_index = index
            await self._run_stage(stage)
            if stage.kind == "close":
                break
            if self._closed_by_model.is_set():  # e.g. the officer ended the interview early
                break
        else:
            # A plan without a closing stage (Daily Talk) just runs out of time.
            return "time_limit"
        self._suppress = False
        self._finished = True
        await self._send_json({"type": "finished"})
        # Give the client time to play the last line and send "end".
        await asyncio.sleep(FINISH_GRACE)
        return "completed"

    async def _watch_hearing(self) -> None:
        """Tell the user once if we hear their voice but the AI gets no words."""
        while not self._notified_not_heard:
            await asyncio.sleep(2)
            if self.transcript.has_role("user"):
                return
            if self._heard_seconds >= NOT_HEARD_SPEECH_SECONDS:
                self._notified_not_heard = True
                logger.warning("unispeak_not_heard", user_id=self._user_id)
                with contextlib.suppress(Exception):
                    await self._send_json({"type": "notice", "code": "not_heard"})

    # ------------------------------------------------------------ run

    async def run(self) -> str:
        """Run the session until it finishes, the user ends, disconnects, or time runs out."""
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
                    "parts": self.plan.parts,
                    "uzbek": self._uzbek,
                    "persona": {"name": self.persona_name, "emotion": self.scenario.emotion},
                    **self._ready_info,
                }
            )
            tasks = [
                asyncio.create_task(self._upstream()),
                asyncio.create_task(self._downstream()),
                asyncio.create_task(self._conduct()),
            ]
            self._spawn(self._watch_hearing())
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
            for task in tasks:
                task.cancel()
            if self._transcribing:  # scripted answers still being transcribed
                await asyncio.wait(set(self._transcribing), timeout=TRANSCRIBE_WAIT)
            for task in [*tasks, *self._side_tasks, *self._transcribing]:
                task.cancel()
            for task in [*tasks, *self._side_tasks, *self._transcribing]:
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await task
            await self._client.close()

        if reason == "client_disconnected" and self._finished:
            reason = "completed"
        if reason != "client_disconnected":
            turns = self.transcript.as_list()
            with contextlib.suppress(Exception):
                await self._send_json(
                    {
                        "type": "session_end",
                        "reason": reason,
                        "counted": is_counted(stored_end_reason(reason, turns)),
                        "transcript": turns,
                    }
                )
        logger.info(
            "live_interview_ended",
            user_id=self._user_id,
            scenario=self.scenario.key,
            reason=reason,
            stage=self.stage_index,
            turns=len(self.transcript.turns),
            speech_seconds=round(self.recorder.seconds),
        )
        return reason
