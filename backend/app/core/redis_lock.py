"""Atomic Redis locks for race-free operations."""

import structlog
from redis.asyncio import Redis

logger = structlog.get_logger(__name__)


async def _get_client() -> Redis:
    """Get the current Redis client (always fresh)."""
    # Import inside function to get the latest value
    from app.db import redis as redis_module

    client = redis_module.redis_client
    if client is None:
        raise RuntimeError("Redis is not initialized")
    return client


async def try_win_quiz(question_id: int, telegram_id: int) -> bool:
    """
    Atomically claim a quiz win. Only the first caller succeeds.
    Uses SET NX with 1-hour expiration.
    """
    client = await _get_client()
    key = f"quiz:winner:{question_id}"
    result = await client.set(key, str(telegram_id), nx=True, ex=3600)
    return bool(result)


async def release_quiz_win(question_id: int) -> None:
    """Release a quiz win lock (used when resetting a question)."""
    try:
        client = await _get_client()
        await client.delete(f"quiz:winner:{question_id}")
    except RuntimeError:
        # Redis not initialized — ignore
        pass
