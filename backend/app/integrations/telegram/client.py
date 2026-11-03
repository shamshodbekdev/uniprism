"""
Minimal async Telegram Bot API client (httpx).

Used by the API process, which has the bot token but no aiogram Bot instance.
Every call fails closed: network/API errors are logged and reported as
"not a member" / "not sent" so callers never crash on Telegram outages.
"""

from typing import Any

import httpx
import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)

_TIMEOUT = httpx.Timeout(5.0, connect=3.0)
_MEMBER_STATUSES = {"member", "administrator", "creator"}


async def _call(method: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    if not settings.telegram_bot_token:
        logger.warning("telegram_api_skipped_no_token", method=method)
        return None
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/{method}"
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            resp = await client.post(url, json=payload)
        data = resp.json()
    except (httpx.HTTPError, ValueError) as exc:
        logger.warning("telegram_api_error", method=method, error=str(exc))
        return None
    if not data.get("ok"):
        logger.info(
            "telegram_api_not_ok",
            method=method,
            code=data.get("error_code"),
            description=data.get("description"),
        )
        return None
    return data.get("result")


async def is_channel_member(user_id: int, channel: str | None = None) -> bool:
    """True if `user_id` is currently subscribed to the channel."""
    result = await _call(
        "getChatMember",
        {"chat_id": channel or settings.telegram_channel_username, "user_id": user_id},
    )
    if not result:
        return False
    status = result.get("status")
    if status == "restricted":
        # Restricted users can still be members of the chat
        return bool(result.get("is_member"))
    return status in _MEMBER_STATUSES


async def send_message(
    chat_id: int,
    text: str,
    reply_markup: dict[str, Any] | None = None,
) -> bool:
    """Send an HTML message. Returns False if the user blocked the bot, etc."""
    payload: dict[str, Any] = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return await _call("sendMessage", payload) is not None
