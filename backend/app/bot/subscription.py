"""Mandatory channel subscription check, with a short positive-result cache."""

import time

import structlog
from aiogram import Bot

from app.core.config import settings

logger = structlog.get_logger(__name__)

_MEMBER = ("member", "administrator", "creator")  # tuple: compares str-enum statuses by value
_CACHE_TTL = 600.0
_subscribed_at: dict[int, float] = {}


async def is_subscribed(bot: Bot, user_id: int, *, fresh: bool = False) -> bool:
    """
    True if the user is in the channel. Positive answers are cached for
    10 minutes so ordinary commands don't call getChatMember every time;
    `fresh=True` (the "check" button, /start) always asks Telegram.
    """
    now = time.monotonic()
    if not fresh and now - _subscribed_at.get(user_id, 0.0) < _CACHE_TTL:
        return True
    try:
        member = await bot.get_chat_member(settings.telegram_channel_username, user_id)
    except Exception as exc:
        logger.warning("subscription_check_failed", user_id=user_id, error=str(exc))
        return False
    status = getattr(member, "status", None)
    ok = status in _MEMBER or (status == "restricted" and bool(getattr(member, "is_member", False)))
    if ok:
        _subscribed_at[user_id] = now
    else:
        _subscribed_at.pop(user_id, None)
    return ok
