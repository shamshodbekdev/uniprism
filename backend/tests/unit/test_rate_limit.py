"""
Rate limiter tests.

Regression: rate_limit.py used to bind ``redis_client`` at import time (None),
so limiting was silently disabled. It must read the client at call time.
"""

import pytest
from fastapi import HTTPException

from app.core.rate_limit import rate_limit
from app.db import redis as redis_module

from .test_quiz import FakeRedis


@pytest.mark.asyncio
async def test_rate_limit_uses_client_set_after_import(monkeypatch):
    monkeypatch.setattr(redis_module, "redis_client", FakeRedis())
    for _ in range(3):
        await rate_limit("t:ip", max_requests=3, window_seconds=60)
    with pytest.raises(HTTPException) as exc:
        await rate_limit("t:ip", max_requests=3, window_seconds=60)
    assert exc.value.status_code == 429
    assert "Retry-After" in exc.value.headers


@pytest.mark.asyncio
async def test_rate_limit_keys_are_independent(monkeypatch):
    monkeypatch.setattr(redis_module, "redis_client", FakeRedis())
    await rate_limit("a", max_requests=1, window_seconds=60)
    await rate_limit("b", max_requests=1, window_seconds=60)  # different key, still allowed


@pytest.mark.asyncio
async def test_rate_limit_fails_open_without_redis(monkeypatch):
    monkeypatch.setattr(redis_module, "redis_client", None)
    for _ in range(10):
        await rate_limit("t:none", max_requests=1, window_seconds=60)
