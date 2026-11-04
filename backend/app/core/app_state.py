"""
Runtime state shared by the API and the bot: admin identity and maintenance mode.

Maintenance mode lives in Redis so a toggle in the bot's admin panel takes
effect in the API immediately, without a restart. Reads fail open: if Redis is
unavailable the app keeps serving instead of locking everyone out.
"""

import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)

MAINTENANCE_KEY = "app:maintenance"


def is_admin(telegram_id: int | None) -> bool:
    return telegram_id is not None and telegram_id in settings.admin_ids_list


def _client():
    from app.db import redis as redis_module

    return redis_module.redis_client


async def is_maintenance() -> bool:
    client = _client()
    if client is None:
        return False
    try:
        return bool(await client.get(MAINTENANCE_KEY))
    except Exception as exc:
        logger.warning("maintenance_flag_read_failed", error=str(exc))
        return False


async def set_maintenance(enabled: bool) -> None:
    client = _client()
    if client is None:
        raise RuntimeError("Redis is not initialized")
    if enabled:
        await client.set(MAINTENANCE_KEY, "1")
    else:
        await client.delete(MAINTENANCE_KEY)
