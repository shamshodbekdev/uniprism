"""The Telegram bot token must never reach the logs (it is part of every Bot API URL)."""

import logging

import httpx
import pytest

from app.core.config import settings
from app.core.logging import setup_logging
from app.integrations.telegram import client as tg


def test_httpx_request_logs_are_silenced():
    setup_logging()
    for name in ("httpx", "httpcore"):
        assert not logging.getLogger(name).isEnabledFor(logging.INFO)


@pytest.mark.asyncio
async def test_telegram_errors_redact_token(monkeypatch, capsys, caplog):
    monkeypatch.setattr(settings, "telegram_bot_token", "123456:SECRET-TOKEN-VALUE")

    class Boom:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, **kwargs):
            raise httpx.ConnectError(f"failed to connect to {url}")

    monkeypatch.setattr(tg.httpx, "AsyncClient", Boom)
    assert await tg.send_message(1, "hi") is False
    out = capsys.readouterr().out + caplog.text
    assert "telegram_api_error" in out
    assert "SECRET-TOKEN-VALUE" not in out
    assert "<redacted>" in out
