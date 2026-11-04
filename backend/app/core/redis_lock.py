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
    Atomically claim a quiz win. Only the first caller succeeds — ever.

    The key never expires: a question has exactly one winner for its whole
    lifetime. (It previously expired after 1 hour, which let a new "first"
    winner be crowned every hour.) The endpoint also checks the DB, so a
    Redis flush cannot produce a second winner either.
    """
    client = await _get_client()
    key = f"quiz:winner:{question_id}"
    result = await client.set(key, str(telegram_id), nx=True)
    return bool(result)


async def release_quiz_win(question_id: int) -> None:
    """Release a quiz win lock (used when resetting a question)."""
    try:
        client = await _get_client()
        await client.delete(f"quiz:winner:{question_id}")
    except RuntimeError:
        # Redis not initialized — ignore
        pass


# ---------------------------------------------------------------------------
# Issued question tracking — which question the server handed a user, and when.
# Lets the server measure answer time itself (instead of trusting the client)
# and stops users from re-rolling questions or submitting arbitrary IDs.
# ---------------------------------------------------------------------------

ISSUED_TTL_SECONDS = 24 * 3600


def _issued_key(telegram_id: int) -> str:
    return f"quiz:issued:{telegram_id}"


async def set_issued_quiz(telegram_id: int, question_id: int, issued_at_ms: int) -> None:
    client = await _get_client()
    await client.set(
        _issued_key(telegram_id), f"{question_id}:{issued_at_ms}", ex=ISSUED_TTL_SECONDS
    )


async def get_issued_quiz(telegram_id: int) -> tuple[int, int] | None:
    """Return (question_id, issued_at_ms) or None."""
    client = await _get_client()
    raw = await client.get(_issued_key(telegram_id))
    if not raw:
        return None
    try:
        qid, ts = str(raw).split(":", 1)
        return int(qid), int(ts)
    except ValueError:
        return None


async def clear_issued_quiz(telegram_id: int) -> None:
    client = await _get_client()
    await client.delete(_issued_key(telegram_id))
