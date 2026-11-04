"""
Outer middleware applied to every message and callback query.

- Ignores non-private chats (the bot is a launcher; groups aren't supported).
- Admins always pass — maintenance mode and bans never lock them out.
- Banned users get a short notice; maintenance mode shows a "back soon" notice.
- Records user activity (throttled) for the "active today" statistic.
"""

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import Any

import structlog
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from sqlalchemy import select

from app.core.app_state import is_admin, is_maintenance
from app.db.session import AsyncSessionLocal
from app.models.user import User
from app.services.admin_service import touch_activity

logger = structlog.get_logger(__name__)

BAN_CACHE_TTL = 60.0
ACTIVITY_TTL = 300.0

_ban_cache: dict[int, tuple[bool, float]] = {}
_last_touch: dict[int, float] = {}
_background: set[asyncio.Task] = set()

BANNED_TEXT = "⛔ Your UniPrism account has been suspended. Contact @uniprism_support if you think this is a mistake."
MAINTENANCE_TEXT = (
    "🛠 <b>UniPrism is under maintenance</b>\n\n"
    "We're making things better and will be back shortly. Thanks for your patience!"
)


def forget_ban_status(telegram_id: int) -> None:
    """Drop the cached ban flag so a ban/unban from the panel applies immediately."""
    _ban_cache.pop(telegram_id, None)


async def _is_banned(telegram_id: int) -> bool:
    now = time.monotonic()
    cached = _ban_cache.get(telegram_id)
    if cached and now - cached[1] < BAN_CACHE_TTL:
        return cached[0]
    try:
        async with AsyncSessionLocal() as s:
            banned = bool(
                (
                    await s.execute(select(User.is_banned).where(User.telegram_id == telegram_id))
                ).scalar_one_or_none()
            )
    except Exception as exc:
        logger.warning("ban_lookup_failed", user_id=telegram_id, error=str(exc))
        return False
    _ban_cache[telegram_id] = (banned, now)
    return banned


def _schedule_touch(telegram_id: int) -> None:
    now = time.monotonic()
    if now - _last_touch.get(telegram_id, 0.0) < ACTIVITY_TTL:
        return
    _last_touch[telegram_id] = now

    async def _run() -> None:
        try:
            await touch_activity(telegram_id)
        except Exception as exc:
            logger.warning("touch_activity_failed", user_id=telegram_id, error=str(exc))

    task = asyncio.create_task(_run())
    _background.add(task)
    task.add_done_callback(_background.discard)


class AccessMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = getattr(event, "from_user", None)
        if user is None or user.is_bot:
            return None

        chat = (
            event.chat
            if isinstance(event, Message)
            else (
                event.message.chat if isinstance(event, CallbackQuery) and event.message else None
            )
        )
        if chat is not None and chat.type != "private":
            return None

        if is_admin(user.id):
            _schedule_touch(user.id)
            return await handler(event, data)

        if await _is_banned(user.id):
            await _notify(event, BANNED_TEXT)
            return None

        if await is_maintenance():
            await _notify(event, MAINTENANCE_TEXT)
            return None

        _schedule_touch(user.id)
        return await handler(event, data)


async def _notify(event: TelegramObject, text: str) -> None:
    try:
        if isinstance(event, CallbackQuery):
            plain = text.replace("<b>", "").replace("</b>", "")
            await event.answer(plain[:200], show_alert=True)
        elif isinstance(event, Message):
            await event.answer(text)
    except Exception as exc:
        logger.info("access_notice_failed", error=str(exc))
