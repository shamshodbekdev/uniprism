"""UniSpeak live sessions: Gemini Live client helpers and the /interview/live bridge."""

import asyncio
import json
import random
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import ClassVar

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from google.genai import types

from app.api.v1.endpoints import interview
from app.integrations.gemini.live import (
    GeminiLiveClient,
    GeminiLiveError,
    LiveEvent,
    events_from_message,
)
from app.integrations.gemini.prompts import unispeak
from app.models.user import User
from app.repositories.speaking import SpeakingSessionRepository
from app.services import live_interview_service as svc
from app.services.unispeak_scoring import ScoringError

USER_ID = 777


class FakeLiveClient:
    """Stands in for GeminiLiveClient: each audio chunk triggers one model reply."""

    instances: ClassVar[list["FakeLiveClient"]] = []

    def __init__(self, **kwargs) -> None:
        self.kwargs = kwargs
        self.audio: list[bytes] = []
        self.texts: list[str] = []
        self.audio_ends = 0
        self.closed = False
        self._queue: asyncio.Queue[LiveEvent | None] = asyncio.Queue()
        FakeLiveClient.instances.append(self)

    async def connect(self) -> None:
        pass

    async def send_text(self, text: str) -> None:
        self.texts.append(text)
        for event in (
            LiveEvent(audio=b"\x01\x02"),
            LiveEvent(output_transcript="Tell me "),
            LiveEvent(output_transcript="about yourself."),
            LiveEvent(turn_complete=True),
        ):
            self._queue.put_nowait(event)

    async def send_audio(self, chunk: bytes) -> None:
        self.audio.append(chunk)
        if len(self.audio) == 1:  # the user's words arrive once per answer
            self._queue.put_nowait(LiveEvent(input_transcript="I am Ali."))

    async def end_audio_stream(self) -> None:
        self.audio_ends += 1

    async def receive(self):
        while (event := await self._queue.get()) is not None:
            yield event

    async def close(self) -> None:
        self.closed = True


class FakeDB:
    """Stands in for AsyncSessionLocal(): ``async with X() as db, db.begin():``."""

    async def __aenter__(self) -> "FakeDB":
        return self

    async def __aexit__(self, *_exc) -> None:
        return None

    def begin(self) -> "FakeDB":
        return self


class FakeRepo:
    """In-memory SpeakingSessionRepository, so WS tests never write real rows."""

    rows: ClassVar[list[dict]] = []

    def __init__(self, _db) -> None:
        pass

    async def create(self, **fields) -> SimpleNamespace:
        row = {"id": len(FakeRepo.rows) + 1, "end_reason": None, **fields}
        FakeRepo.rows.append(row)
        return SimpleNamespace(**row)

    async def finish(self, session_id: int, *, end_reason: str, transcript: list) -> None:
        FakeRepo.rows[session_id - 1].update(end_reason=end_reason, transcript=transcript)

    async def save_evaluation(self, session_id: int, evaluation: dict) -> None:
        FakeRepo.rows[session_id - 1]["evaluation"] = evaluation


FAKE_RESULT = {"mode": "admissions", "headline": {"value": 80, "max": 100, "label": "80"}}


class FakeScorer:
    """Stands in for score_session; records what it was asked to score."""

    calls: ClassVar[list[dict]] = []
    error: ClassVar[str | None] = None

    @classmethod
    async def score(cls, scenario, turns, *, audio_wav=None, university=None, major=None):
        cls.calls.append({"scenario": scenario.key, "turns": turns, "audio": audio_wav})
        if cls.error:
            raise ScoringError(cls.error)
        return FAKE_RESULT


async def fake_get_quota(_db, user_id: int) -> svc.Quota:
    used = sum(1 for r in FakeRepo.rows if r["telegram_id"] == user_id)
    return svc.Quota(svc.DAILY_SESSION_LIMIT, used, datetime(2030, 1, 1, tzinfo=UTC))


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    async def fake_auth(token: object) -> int:
        return USER_ID if token == "good" else -interview.WS_UNAUTHORIZED

    FakeLiveClient.instances.clear()
    FakeRepo.rows.clear()
    monkeypatch.setattr(svc, "GeminiLiveClient", FakeLiveClient)
    monkeypatch.setattr(interview, "_authenticate_ws", fake_auth)
    monkeypatch.setattr(interview, "AsyncSessionLocal", FakeDB)
    monkeypatch.setattr(interview, "SpeakingSessionRepository", FakeRepo)
    monkeypatch.setattr(interview, "get_quota", fake_get_quota)
    FakeScorer.calls.clear()
    FakeScorer.error = None
    monkeypatch.setattr(interview, "score_session", FakeScorer.score)
    monkeypatch.setattr(interview, "MIN_WORDS_TO_SCORE", 3)  # "I am Ali." scores
    monkeypatch.setattr(svc, "MIN_HEARD_WORDS", 3)  # ...and counts as heard

    async def no_emotion(_line: str, _base: str) -> None:
        return None

    monkeypatch.setattr(svc, "classify_emotion", no_emotion)
    svc._active_users.clear()
    app = FastAPI()
    app.include_router(interview.router, prefix="/interview")
    return app


def _auth(ws, token: str = "good", scenario: str = "admissions_friendly", **extra) -> None:  # noqa: S107
    ws.send_json(
        {
            "type": "auth",
            "token": token,
            "scenario": scenario,
            "university": "MIT",
            "major": "CS",
            **extra,
        }
    )


def _drain_until_close(ws) -> list[dict]:
    """All JSON messages until the close frame."""
    messages = []
    while True:
        msg = ws.receive()
        if msg["type"] == "websocket.close":
            return messages
        if msg.get("text"):
            messages.append(json.loads(msg["text"]))


def _close_code(ws) -> int:
    """Read until the server's close frame and return its code."""
    while True:
        message = ws.receive()
        if message["type"] == "websocket.close":
            return message["code"]


# ---------- pure helpers ----------


def test_events_from_message_maps_all_parts() -> None:
    message = types.LiveServerMessage(
        server_content=types.LiveServerContent(
            input_transcription=types.Transcription(text="hi"),
            model_turn=types.Content(
                parts=[types.Part(inline_data=types.Blob(data=b"pcm", mime_type="audio/pcm"))]
            ),
            output_transcription=types.Transcription(text="hello"),
            turn_complete=True,
        )
    )
    assert events_from_message(message) == [
        LiveEvent(input_transcript="hi"),
        LiveEvent(audio=b"pcm"),
        LiveEvent(output_transcript="hello"),
        LiveEvent(turn_complete=True),
    ]
    assert events_from_message(types.LiveServerMessage()) == []


def test_transcript_merges_fragments_into_turns() -> None:
    t = svc.Transcript()
    for role, text in [("model", "Why "), ("model", "MIT?"), ("user", " Because  "), ("user", "")]:
        t.add(role, text)
    assert t.as_list() == [
        {"role": "model", "text": "Why MIT?"},
        {"role": "user", "text": "Because"},
    ]


def test_transcript_last_turn_by_role() -> None:
    t = svc.Transcript()
    for role, text in [("model", "Hi."), ("user", "Hello"), ("model", "Name?")]:
        t.add(role, text)
    assert t.last("model") == "Name?" and t.last("user") == "Hello"
    assert svc.Transcript().last("model") == ""


def test_session_prompt_uses_scenario_voice_and_school() -> None:
    scenario = unispeak.SCENARIOS["admissions_friendly"]
    session = svc.LiveInterviewSession(
        None, user_id=1, scenario=scenario, gender="male", university="X" * 500, major="  "
    )
    kwargs = session._client.__dict__
    prompt = kwargs["_system_instruction"]
    assert "X" * svc.MAX_FIELD_LEN in prompt and "X" * (svc.MAX_FIELD_LEN + 1) not in prompt
    assert "their intended major" in prompt and "David" in prompt
    assert kwargs["_voice"] == "Puck" and session.persona_name == "David"
    assert session._max_seconds == scenario.max_seconds


def test_live_client_requires_api_key() -> None:
    with pytest.raises(GeminiLiveError):
        GeminiLiveClient(api_key="")


async def test_live_client_falls_back_to_next_model(monkeypatch) -> None:
    from contextlib import asynccontextmanager

    from app.integrations.gemini import live

    tried: list[str] = []

    class FakeLive:
        @asynccontextmanager
        async def connect(self, *, model, config):
            tried.append(model)
            if model == live.LIVE_MODELS[0]:
                raise RuntimeError("1008 model not found")
            yield SimpleNamespace(model=model)

    class FakeGenai:
        def __init__(self, **_kwargs) -> None:
            self.aio = SimpleNamespace(live=FakeLive())

    monkeypatch.setattr(live.genai, "Client", FakeGenai)
    client = GeminiLiveClient(api_key="k")
    await client.connect()
    assert tried == list(live.LIVE_MODELS) and client.model == live.LIVE_MODELS[1]
    await client.close()

    tried.clear()
    only = GeminiLiveClient(api_key="k", model=live.LIVE_MODELS[0])
    with pytest.raises(GeminiLiveError):
        await only.connect()
    assert tried == [live.LIVE_MODELS[0]]


async def test_live_client_not_connected_guards() -> None:
    client = GeminiLiveClient(api_key="test-key")
    with pytest.raises(GeminiLiveError):
        await client.send_audio(b"x")
    await client.close()
    await client.close()


# ---------- WebSocket bridge ----------


def test_first_message_must_be_auth(app: FastAPI) -> None:
    with TestClient(app).websocket_connect("/interview/live") as ws:
        ws.send_json({"type": "hello"})
        assert _close_code(ws) == interview.WS_BAD_REQUEST


def test_bad_token_is_rejected(app: FastAPI) -> None:
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws, token="bad")
        assert _close_code(ws) == interview.WS_UNAUTHORIZED


async def test_real_auth_rejects_garbage_token() -> None:
    assert await interview._authenticate_ws("not-a-jwt") == -interview.WS_UNAUTHORIZED
    assert await interview._authenticate_ws(None) == -interview.WS_UNAUTHORIZED


def test_second_session_for_same_user_is_rejected(app: FastAPI) -> None:
    svc._active_users.add(USER_ID)
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws)
        assert _close_code(ws) == interview.WS_CONFLICT


def test_full_conversation_round_trip_with_scoring(app: FastAPI) -> None:
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws, voice="female")
        ready = ws.receive_json()
        assert ready["type"] == "ready" and ready["max_seconds"] == 10 * 60
        assert ready["session_id"] == 1 and ready["quota"]["remaining"] == 4
        assert ready["scenario"] == "admissions_friendly" and ready["mode"] == "admissions"
        assert ready["persona"] == {"name": "Emily", "emotion": "neutral"}
        assert ready["parts"] == ["Interview", "Finish"] and ready["uzbek"] is True
        stage = ws.receive_json()
        assert stage["type"] == "stage" and stage["kind"] == "talk" and stage["phase"] == "talk"
        assert ws.receive_bytes() == b"\x01\x02"  # model audio is relayed as-is
        assert ws.receive_json()["role"] == "model"
        assert ws.receive_json()["text"] == "about yourself."
        assert ws.receive_json() == {"type": "turn_complete"}

        speech = b"\x00\x10" * 1600  # 100 ms of loud 16 kHz PCM16
        for _ in range(12):  # 1.2 s: enough voice to send to the scorer
            ws.send_bytes(speech)
        assert ws.receive_json() == {"type": "transcript", "role": "user", "text": "I am Ali."}
        ws.send_text(json.dumps({"type": "audio_end"}))
        ws.send_text(json.dumps({"type": "end"}))

        end = ws.receive_json()
        assert end["type"] == "session_end" and end["reason"] == "user_ended"
        assert end["counted"] is True
        assert end["transcript"] == [
            {"role": "model", "text": "Tell me about yourself."},
            {"role": "user", "text": "I am Ali."},
        ]
        assert ws.receive_json() == {"type": "evaluating"}
        assert ws.receive_json() == {"type": "evaluation", "session_id": 1, "result": FAKE_RESULT}
        assert _close_code(ws) == 1000

    fake = FakeLiveClient.instances[0]
    assert fake.audio == [speech] * 12 and fake.audio_ends == 1 and fake.closed
    assert fake.kwargs["voice"] == "Aoede" and "MIT" in fake.kwargs["system_instruction"]
    assert USER_ID not in svc._active_users  # slot released
    row = FakeRepo.rows[0]  # transcript and score persisted
    assert row["persona"] == "admissions_friendly" and row["mode"] == "admissions"
    assert row["voice"] == "female" and row["end_reason"] == "user_ended"
    assert row["transcript"][1] == {"role": "user", "text": "I am Ali."}
    assert row["evaluation"] == FAKE_RESULT
    call = FakeScorer.calls[0]  # the candidate's speech went to the scorer as WAV
    assert call["scenario"] == "admissions_friendly" and call["audio"][:4] == b"RIFF"


def test_too_little_speech_is_not_scored(app: FastAPI) -> None:
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws)
        assert ws.receive_json()["type"] == "ready"
        ws.send_text(json.dumps({"type": "end"}))
        messages = _drain_until_close(ws)
    assert messages[-1] == {"type": "evaluation_unavailable", "reason": "too_short"}
    assert not FakeScorer.calls and "evaluation" not in FakeRepo.rows[0]


def test_scoring_failure_is_reported(app: FastAPI) -> None:
    FakeScorer.error = "failed"
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws)
        assert ws.receive_json()["type"] == "ready"
        ws.send_bytes(b"\x00" * 3200)
        ws.send_text(json.dumps({"type": "end"}))
        messages = _drain_until_close(ws)
    assert {"type": "evaluating"} in messages
    assert messages[-1] == {"type": "evaluation_unavailable", "reason": "failed"}
    assert "evaluation" not in FakeRepo.rows[0]
    assert 1 not in interview._scoring


def test_daily_limit_closes_with_4429(app: FastAPI) -> None:
    FakeRepo.rows.extend(
        {"id": i + 1, "telegram_id": USER_ID, "end_reason": "user_ended"}
        for i in range(svc.DAILY_SESSION_LIMIT)
    )
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws)
        assert _close_code(ws) == interview.WS_DAILY_LIMIT
    assert not FakeLiveClient.instances  # never reached Gemini


def test_exam_scenario_drops_school_fields_and_uses_male_voice(app: FastAPI) -> None:
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws, scenario="ielts_part2", voice="male")
        ready = ws.receive_json()
        assert ready["persona"]["name"] == "James" and ready["max_seconds"] == 6 * 60
        ws.send_text(json.dumps({"type": "end"}))
        _drain_until_close(ws)
    row = FakeRepo.rows[0]
    assert row["persona"] == "ielts_part2" and row["mode"] == "ielts"
    assert row["university"] is None and row["voice"] == "male"
    fake = FakeLiveClient.instances[0]
    assert fake.kwargs["voice"] == "Charon" and "IELTS" in fake.kwargs["system_instruction"]
    assert "Part 2" in fake.texts[0] and "You should say" in fake.texts[0]


def test_legacy_persona_field_still_works(app: FastAPI) -> None:
    with TestClient(app).websocket_connect("/interview/live") as ws:
        ws.send_json({"type": "auth", "token": "good", "persona": "ielts_examiner"})
        assert ws.receive_json()["scenario"] == "ielts_full"
        ws.send_text(json.dumps({"type": "end"}))
        _drain_until_close(ws)
    assert FakeRepo.rows[0]["persona"] == "ielts_full"


def test_daily_talk_sends_avatar_emotions(app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[str, str]] = []

    async def angry(line: str, base: str) -> str:
        seen.append((line, base))
        return "angry"

    monkeypatch.setattr(svc, "classify_emotion", angry)
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws, scenario="daily_happy")
        ready = ws.receive_json()
        assert ready["mode"] == "daily" and ready["persona"]["emotion"] == "happy"
        assert ws.receive_json()["type"] == "stage"
        for _ in range(4):  # greeting audio, 2 transcript parts, turn_complete
            ws.receive()
        assert ws.receive_json() == {"type": "emotion", "value": "angry"}
        ws.send_text(json.dumps({"type": "end"}))
        _drain_until_close(ws)
    assert seen == [("Tell me about yourself.", "happy")]


def test_oversized_audio_chunk_ends_session(app: FastAPI) -> None:
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws)
        assert ws.receive_json()["type"] == "ready"
        for _ in range(5):  # drain the stage and the greeting turn
            ws.receive()
        ws.send_bytes(b"\x00" * (svc.MAX_AUDIO_CHUNK_BYTES + 1))
        assert ws.receive_json()["type"] == "error"
        assert ws.receive_json()["reason"] == "protocol_error"


def test_time_limit_ends_session(app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(svc, "MAX_SESSION_SECONDS", 0.2)  # ceiling beats the scenario
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws)
        while True:
            msg = ws.receive()
            if msg.get("text") and (data := json.loads(msg["text"]))["type"] == "session_end":
                break
        assert data["reason"] == "time_limit"
        assert data["transcript"] == [{"role": "model", "text": "Tell me about yourself."}]


# ---------- persistence (real DB via the rolled-back db_session fixture) ----------


async def _make_user(db) -> User:
    user = User(
        telegram_id=random.randint(9_300_000_000, 9_399_999_999),
        full_name="Speaker",
        coin_balance=0,
        streak_count=0,
        rating_average=0.0,
        rating_count=0,
    )
    db.add(user)
    await db.flush()
    return user


async def test_repository_quota_history_and_scores(db_session) -> None:
    user = await _make_user(db_session)
    repo = SpeakingSessionRepository(db_session)
    common = {"telegram_id": user.telegram_id, "university": None, "major": None, "model": "m"}

    done = await repo.create(persona="ielts_full", mode="ielts", voice="male", **common)
    failed = await repo.create(persona="admissions_tough", **common)
    daily = await repo.create(persona="daily_happy", mode="daily", **common)
    running = await repo.create(persona="visa_us", mode="visa", **common)
    transcript = [{"role": "model", "text": "Hi"}, {"role": "user", "text": "Hello"}]
    later = done.created_at + timedelta(seconds=95)
    await repo.finish(done.id, end_reason="user_ended", transcript=transcript, now=later)
    await repo.finish(failed.id, end_reason="connect_failed", transcript=[])
    await repo.finish(daily.id, end_reason="time_limit", transcript=transcript)
    silent = await repo.create(persona="visa_uk", mode="visa", **common)
    await repo.finish(silent.id, end_reason="user_ended", transcript=transcript[:1])
    for reason in ("no_speech", "error"):  # the AI didn't hear them / our failure
        free = await repo.create(persona="daily_angry", mode="daily", **common)
        await repo.finish(free.id, end_reason=reason, transcript=transcript)

    assert done.duration_seconds == 95 and done.turn_count == 2
    # connect_failed and sessions where the user never spoke are free;
    # a still-running session counts.
    quota = await svc.get_quota(db_session, user.telegram_id)
    assert quota.used == 3 and quota.remaining == svc.DAILY_SESSION_LIMIT - 3
    # History shows finished sessions only, newest first, filterable by mode.
    history = await repo.list_for_user(user.telegram_id)
    assert {done.id, daily.id, silent.id} <= {r.id for r in history} and len(history) == 5
    assert [r.id for r in await repo.list_for_user(user.telegram_id, mode="ielts")] == [done.id]
    assert running.end_reason is None

    evaluation = {"headline": {"value": 6.5, "max": 9, "label": "6.5"}}
    saved = await repo.save_evaluation(done.id, evaluation)
    assert saved is not None and saved.score == 6.5 and saved.score_label == "6.5"
    assert saved.evaluated_at is not None and saved.evaluation == evaluation
    assert await repo.save_evaluation(999_999_999, evaluation) is None
    # Users only ever see their own sessions.
    assert (await repo.get_for_user(done.id, user.telegram_id)) is done
    assert await repo.get_for_user(done.id, user.telegram_id + 1) is None


# ---------- conductor (exam stages) ----------


def _tiny_plan(*_args, **_kwargs) -> unispeak.SessionPlan:
    card = unispeak.Card("cue_card", "Describe a place", intro="You should say:", bullets=("a",))
    cue = unispeak.CUE_PREFIX
    return unispeak.SessionPlan(
        "You are an examiner.",
        (
            unispeak.Stage("say", "Part 2", "Read your card", f"{cue} read", card=card),
            unispeak.Stage("prep", "Part 2", "Preparation time", seconds=30, card=card),
            unispeak.Stage("ask", "Part 2", "Speak", f"{cue} start", 30, card=card),
            unispeak.Stage("close", "Finish", "End", f"{cue} bye"),
        ),
    )


class ChattyLiveClient(FakeLiveClient):
    """Also "replies" to the candidate's audio, like a real model would."""

    async def send_audio(self, chunk: bytes) -> None:
        await super().send_audio(chunk)
        if len(self.audio) == 1:
            for event in (
                LiveEvent(audio=b"\x09"),
                LiveEvent(output_transcript="Great answer!"),
                LiveEvent(turn_complete=True),
            ):
                self._queue.put_nowait(event)


def _until(ws, kind: str) -> tuple[dict, list[dict]]:
    """Read until a JSON message of ``kind``; returns it and what came before."""
    seen: list[dict] = []
    while True:
        msg = ws.receive()
        if msg.get("bytes") is not None:
            seen.append({"type": "audio"})
            continue
        data = json.loads(msg["text"])
        if data["type"] == kind:
            return data, seen
        seen.append(data)


def test_conductor_runs_card_prep_answer_and_finish(
    app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    heard: list[bytes] = []

    async def transcribe(wav: bytes) -> str:
        heard.append(wav)
        return "I am Ali and I like this place."

    monkeypatch.setattr(svc, "build_plan", _tiny_plan)
    monkeypatch.setattr(svc, "GeminiLiveClient", ChattyLiveClient)
    monkeypatch.setattr(svc, "transcribe_answer", transcribe)
    monkeypatch.setattr(svc, "FINISH_GRACE", 5)
    speech = b"\x00\x10" * 1600
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws, scenario="ielts_part2", uzbek=False)
        ready = ws.receive_json()
        assert ready["parts"] == ["Part 2", "Finish"] and ready["uzbek"] is False

        say, _ = _until(ws, "stage")
        assert (say["kind"], say["phase"], say["index"], say["total"]) == ("say", "listen", 0, 4)
        assert say["card"]["title"] == "Describe a place" and say["card"]["bullets"] == ["a"]
        _until(ws, "turn_complete")  # the examiner read the card

        prep, _ = _until(ws, "stage")
        assert (prep["phase"], prep["seconds"]) == ("prep", 30) and prep["card"]
        ws.send_bytes(speech)  # mic is paused while preparing: not sent to the model
        ws.send_text(json.dumps({"type": "next"}))  # "Start speaking now"

        listen, _ = _until(ws, "stage")
        assert listen["phase"] == "listen" and listen["label"] == "Speak"
        _until(ws, "turn_complete")
        answer, _ = _until(ws, "stage")
        assert (answer["phase"], answer["seconds"]) == ("answer", 30)
        for _ in range(12):  # 1.2 s of speech: recorded, never sent to the examiner
            ws.send_bytes(speech)
        ws.send_text(json.dumps({"type": "help"}))  # Uzbek help is off: ignored
        ws.send_text(json.dumps({"type": "next"}))  # "I've finished"

        closing, before = _until(ws, "stage")
        assert closing["phase"] == "closing"
        assert not any(m["type"] == "stage" for m in before)  # help did nothing
        sync, _ = _until(ws, "transcript_sync")  # the answer's words, in place
        assert sync["turns"][-1] == {"role": "user", "text": "I am Ali and I like this place."}
        _until(ws, "finished")
        ws.send_text(json.dumps({"type": "end"}))  # the last line finished playing
        end, _ = _until(ws, "session_end")
        assert end["reason"] == "completed" and end["counted"] is True
        roles = [t["role"] for t in end["transcript"]]
        assert roles == ["model", "model", "user", "model"] or roles == [
            "model",
            "user",
            "model",
        ]
        assert "Great answer!" not in json.dumps(end["transcript"])
        _drain_until_close(ws)

    fake = FakeLiveClient.instances[0]
    assert fake.texts == [f"{unispeak.CUE_PREFIX} {x}" for x in ("read", "start", "bye")]
    assert fake.audio == []  # preparation and the scripted answer never reached the model
    assert len(heard) == 1 and heard[0][:4] == b"RIFF"
    assert FakeRepo.rows[0]["end_reason"] == "completed"


def test_uzbek_help_pauses_the_answer_clock(app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> None:
    async def transcribe(_wav: bytes) -> str:
        return ""

    monkeypatch.setattr(svc, "build_plan", _tiny_plan)
    monkeypatch.setattr(svc, "transcribe_answer", transcribe)
    monkeypatch.setattr(svc, "FINISH_GRACE", 0.1)
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws, scenario="ielts_part2")  # Uzbek help is on by default
        _until(ws, "stage")
        _until(ws, "stage")  # prep
        ws.send_text(json.dumps({"type": "next"}))
        _until(ws, "stage")  # listen
        answer, _ = _until(ws, "stage")
        assert answer["phase"] == "answer"
        ws.send_text(json.dumps({"type": "help"}))
        again, before = _until(ws, "stage")  # the examiner explained, the clock resumed
        assert again["phase"] == "answer" and 25 <= again["seconds"] <= 30
        assert {"type": "turn_complete"} in before
        ws.send_text(json.dumps({"type": "next"}))
        _until(ws, "finished")
        ws.send_text(json.dumps({"type": "end"}))
        _drain_until_close(ws)
    texts = FakeLiveClient.instances[0].texts
    assert texts[2] == unispeak.help_cue() and "Uzbek" in texts[2]


def test_conductor_moves_on_when_the_model_closes(
    app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    class ClosingClient(FakeLiveClient):
        async def send_text(self, text: str) -> None:
            self.texts.append(text)
            for event in (
                LiveEvent(output_transcript="Thank you, that is all. "),
                LiveEvent(output_transcript="You will be informed of the decision."),
                LiveEvent(turn_complete=True),
            ):
                self._queue.put_nowait(event)

    monkeypatch.setattr(svc, "GeminiLiveClient", ClosingClient)
    monkeypatch.setattr(svc, "FINISH_GRACE", 0.1)
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws, scenario="visa_us")
        assert ws.receive_json()["max_seconds"] == 5 * 60
        _until(ws, "finished")  # no need to wait out the 4-minute budget
        end, _ = _until(ws, "session_end")
        assert end["reason"] == "completed"
        assert end["counted"] is False  # the user never spoke: free
        _drain_until_close(ws)
    assert len(FakeLiveClient.instances[0].texts) == 1  # no separate closing cue
    assert FakeRepo.rows[0]["end_reason"] == "no_speech"


def test_stored_end_reason_and_counting() -> None:
    heard = [{"role": "user", "text": "one two three four five six seven eight"}]
    assert svc.stored_end_reason("completed", heard) == "completed"
    assert svc.stored_end_reason("user_ended", heard[:0]) == "no_speech"
    assert svc.stored_end_reason("error", heard) == "error"
    assert svc.is_counted("completed") and svc.is_counted("time_limit")
    assert not any(svc.is_counted(r) for r in ("no_speech", "error", "connect_failed"))


def test_not_heard_notice(app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> None:
    class DeafClient(FakeLiveClient):
        async def send_audio(self, chunk: bytes) -> None:
            self.audio.append(chunk)  # hears audio, never transcribes it

    monkeypatch.setattr(svc, "GeminiLiveClient", DeafClient)
    monkeypatch.setattr(svc, "NOT_HEARD_SPEECH_SECONDS", 0.5)
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws, scenario="daily_happy")
        for _ in range(8):
            ws.send_bytes(b"\x00\x10" * 1600)
        notice, _ = _until(ws, "notice")
        assert notice == {"type": "notice", "code": "not_heard"}
        ws.send_text(json.dumps({"type": "end"}))
        end, _ = _until(ws, "session_end")
        assert end["counted"] is False
        _drain_until_close(ws)


async def test_parallel_scoring_requests_share_one_job(
    app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    gate = asyncio.Event()
    calls: list[int] = []

    async def slow_score(scenario, turns, **_kwargs):
        calls.append(1)
        await gate.wait()
        return FAKE_RESULT

    monkeypatch.setattr(interview, "score_session", slow_score)
    FakeRepo.rows.append({"id": 1, "telegram_id": USER_ID})
    scenario = unispeak.SCENARIOS["ielts_part1"]
    first = asyncio.ensure_future(
        interview._score_once(1, scenario, [], audio_wav=None, university=None, major=None)
    )
    await asyncio.sleep(0)
    second = asyncio.ensure_future(
        interview._score_once(1, scenario, [], audio_wav=None, university=None, major=None)
    )
    await asyncio.sleep(0)
    gate.set()
    assert await first == FAKE_RESULT and await second == FAKE_RESULT
    assert calls == [1] and FakeRepo.rows[0]["evaluation"] == FAKE_RESULT
    assert 1 not in interview._scoring


async def test_live_client_resumes_after_go_away(monkeypatch) -> None:
    from contextlib import asynccontextmanager

    from app.integrations.gemini import live

    configs: list[types.LiveConnectConfig] = []

    def msg(**kwargs) -> types.LiveServerMessage:
        return types.LiveServerMessage(**kwargs)

    class FakeSession:
        def __init__(self, messages: list[types.LiveServerMessage]) -> None:
            self.messages = messages

        async def receive(self):
            while self.messages:
                yield self.messages.pop(0)

    first = FakeSession(
        [
            msg(
                session_resumption_update=types.LiveServerSessionResumptionUpdate(
                    new_handle="h1", resumable=True
                )
            ),
            msg(server_content=types.LiveServerContent(turn_complete=True)),
            msg(go_away=types.LiveServerGoAway(time_left="5s")),
        ]
    )
    second = FakeSession([msg(server_content=types.LiveServerContent(interrupted=True))])
    sessions = [first, second]

    class FakeLive:
        @asynccontextmanager
        async def connect(self, *, model, config):
            configs.append(config)
            yield sessions.pop(0)

    class FakeGenai:
        def __init__(self, **_kwargs) -> None:
            self.aio = SimpleNamespace(live=FakeLive())

    monkeypatch.setattr(live.genai, "Client", FakeGenai)
    client = GeminiLiveClient(api_key="k")
    await client.connect()
    events = [event async for event in client.receive()]
    assert events == [LiveEvent(turn_complete=True), LiveEvent(interrupted=True)]
    assert configs[0].session_resumption.handle is None
    assert configs[1].session_resumption.handle == "h1"  # resumed the same conversation
    await client.close()
