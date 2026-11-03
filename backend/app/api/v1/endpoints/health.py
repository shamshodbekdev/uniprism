"""
Health check endpoints.
"""

from fastapi import APIRouter
from sqlalchemy import text

from app.api.v1.deps import DBSession

router = APIRouter()


@router.get("")
async def health_check(db: DBSession):
    """Basic health check — verifies DB and Redis connectivity."""
    # Check DB
    db_status = "ok"
    try:
        await db.execute(text("SELECT 1"))
    except Exception as e:
        db_status = f"error: {e}"

    # Check Redis — import inside function for fresh global value
    from app.db import redis as redis_module

    redis_status = "ok"
    try:
        client = redis_module.redis_client
        if client is not None:
            await client.ping()
        else:
            redis_status = "not initialized"
    except Exception as e:
        redis_status = f"error: {e}"

    return {
        "status": "ok" if db_status == "ok" and redis_status == "ok" else "degraded",
        "database": db_status,
        "redis": redis_status,
    }


@router.get("/live")
async def liveness():
    """Liveness probe — always returns 200 if process is alive."""
    return {"status": "alive"}


@router.get("/ready")
async def readiness(db: DBSession):
    """Readiness probe — checks DB."""
    await db.execute(text("SELECT 1"))
    return {"status": "ready"}
