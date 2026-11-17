"""Phase 0 skeleton tests for the Gemini Live voice interview."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.api.v1.deps import get_current_user
from app.api.v1.endpoints import interview
from app.integrations.gemini.live import GeminiLiveClient, GeminiLiveError


def _app() -> FastAPI:
    app = FastAPI()
    app.include_router(interview.router, prefix="/interview")
    app.dependency_overrides[get_current_user] = lambda: object()
    return app


def test_live_token_returns_placeholder() -> None:
    res = TestClient(_app()).post("/interview/live-token")
    assert res.status_code == 200
    assert res.json()["status"] == "not_implemented"


def test_live_websocket_accepts_then_closes() -> None:
    with (
        TestClient(_app()).websocket_connect("/interview/live") as ws,
        pytest.raises(WebSocketDisconnect) as exc,
    ):
        ws.receive_text()
    assert exc.value.code == 1000


def test_live_client_requires_api_key() -> None:
    with pytest.raises(GeminiLiveError):
        GeminiLiveClient(api_key="")


async def test_live_client_close_is_idempotent() -> None:
    client = GeminiLiveClient(api_key="test-key")
    assert client.is_connected is False
    await client.close()
    await client.close()
