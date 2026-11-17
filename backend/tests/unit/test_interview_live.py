"""Live voice interview: Gemini Live client helpers and the /interview/live bridge."""

import asyncio
import json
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
from app.services import live_interview_service as svc

USER_ID = 777


class FakeLiveClient:
    """Stands in for GeminiLiveClient: each audio chunk triggers one model reply."""

    instances: ClassVar[list["FakeLiveClient"]] = []

    def __init__(self, **_kwargs) -> None:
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
        self._queue.put_nowait(LiveEvent(input_transcript="I am Ali."))

    async def end_audio_stream(self) -> None:
        self.audio_ends += 1

    async def receive(self):
        while (event := await self._queue.get()) is not None:
            yield event

    async def close(self) -> None:
        self.closed = True


@pytest.fixture
def app(monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    async def fake_auth(token: object) -> int:
        return USER_ID if token == "good" else -interview.WS_UNAUTHORIZED

    FakeLiveClient.instances.clear()
    monkeypatch.setattr(svc, "GeminiLiveClient", FakeLiveClient)
    monkeypatch.setattr(interview, "_authenticate_ws", fake_auth)
    svc._active_users.clear()
    app = FastAPI()
    app.include_router(interview.router, prefix="/interview")
    return app


def _auth(ws, token: str = "good") -> None:  # noqa: S107 - fake test token
    ws.send_json({"type": "auth", "token": token, "university": "MIT", "major": "CS"})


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


def test_system_prompt_truncates_and_defaults() -> None:
    prompt = svc.build_system_prompt("X" * 500, "  ")
    assert "X" * svc.MAX_FIELD_LEN in prompt and "X" * (svc.MAX_FIELD_LEN + 1) not in prompt
    assert "their intended major" in prompt


def test_live_client_requires_api_key() -> None:
    with pytest.raises(GeminiLiveError):
        GeminiLiveClient(api_key="")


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


def test_full_conversation_round_trip(app: FastAPI) -> None:
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws)
        assert ws.receive_json() == {"type": "ready", "max_seconds": svc.MAX_SESSION_SECONDS}
        assert ws.receive_bytes() == b"\x01\x02"  # model audio is relayed as-is
        assert ws.receive_json()["role"] == "model"
        assert ws.receive_json()["text"] == "about yourself."
        assert ws.receive_json() == {"type": "turn_complete"}

        ws.send_bytes(b"\x00" * 3200)  # 100 ms of 16 kHz PCM16
        assert ws.receive_json() == {"type": "transcript", "role": "user", "text": "I am Ali."}
        ws.send_text(json.dumps({"type": "audio_end"}))
        ws.send_text(json.dumps({"type": "end"}))

        end = ws.receive_json()
        assert end["type"] == "session_end" and end["reason"] == "user_ended"
        assert end["transcript"] == [
            {"role": "model", "text": "Tell me about yourself."},
            {"role": "user", "text": "I am Ali."},
        ]
        assert _close_code(ws) == 1000

    fake = FakeLiveClient.instances[0]
    assert fake.audio == [b"\x00" * 3200] and fake.audio_ends == 1 and fake.closed
    assert USER_ID not in svc._active_users  # slot released


def test_oversized_audio_chunk_ends_session(app: FastAPI) -> None:
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws)
        assert ws.receive_json()["type"] == "ready"
        for _ in range(4):  # drain the greeting turn
            ws.receive()
        ws.send_bytes(b"\x00" * (svc.MAX_AUDIO_CHUNK_BYTES + 1))
        assert ws.receive_json()["type"] == "error"
        assert ws.receive_json()["reason"] == "protocol_error"


def test_time_limit_ends_session(app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(svc, "MAX_SESSION_SECONDS", 0.2)
    with TestClient(app).websocket_connect("/interview/live") as ws:
        _auth(ws)
        while True:
            msg = ws.receive()
            if msg.get("text") and (data := json.loads(msg["text"]))["type"] == "session_end":
                break
        assert data["reason"] == "time_limit"
        assert data["transcript"] == [{"role": "model", "text": "Tell me about yourself."}]
