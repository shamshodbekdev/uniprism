"""
Redis-based rate limiter.

Simple sliding-window counter using INCR + EXPIRE.
No external dependencies, works with our existing async Redis client.
"""

from fastapi import HTTPException, Request, status

from app.db import redis as _redis  # read .redis_client at call time; it is set after startup


async def rate_limit(
    key: str,
    max_requests: int,
    window_seconds: int,
) -> None:
    """
    Enforce a rate limit.

    Raises HTTPException 429 if exceeded.
    """
    redis_client = _redis.redis_client
    if redis_client is None:
        # Fail open if Redis is unavailable — do not block traffic
        return

    redis_key = f"rl:{key}"
    try:
        current = await redis_client.incr(redis_key)
        if current == 1:
            await redis_client.expire(redis_key, window_seconds)
        if current > max_requests:
            ttl = await redis_client.ttl(redis_key)
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Too many requests. Try again in {max(ttl, 1)}s.",
                headers={"Retry-After": str(max(ttl, 1))},
            )
    except HTTPException:
        raise
    except Exception:
        # Fail open on Redis errors
        return


def client_key(request: Request, scope: str) -> str:
    """Compose a rate-limit key from client IP + scope."""
    ip = request.client.host if request.client else "unknown"
    return f"{scope}:{ip}"
