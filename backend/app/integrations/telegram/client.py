"""
Minimal async Telegram Bot API client (httpx).

Used by the API process, which has the bot token but no aiogram Bot instance.
Every call fails closed: network/API errors are logged and reported as
"not a member" / "not sent" so callers never crash on Telegram outages.
"""

import asyncio
import json
from pathlib import Path
from typing import Any

import httpx
import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)

_TIMEOUT = httpx.Timeout(5.0, connect=3.0)
_UPLOAD_TIMEOUT = httpx.Timeout(20.0, connect=3.0)
_MEMBER_STATUSES = {"member", "administrator", "creator"}


def _on_forbidden(chat_id: Any) -> None:
    """403 on a private chat = the user blocked the bot (or deleted Telegram)."""
    if isinstance(chat_id, int) and chat_id > 0:
        from app.services.user_alerts import schedule_mark_bot_blocked  # avoid import cycle

        schedule_mark_bot_blocked(chat_id)


async def _call(
    method: str,
    payload: dict[str, Any],
    files: dict[str, tuple[str, bytes]] | None = None,
    *,
    track_blocked: bool = False,
) -> dict[str, Any] | None:
    if not settings.telegram_bot_token:
        logger.warning("telegram_api_skipped_no_token", method=method)
        return None
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/{method}"
    try:
        async with httpx.AsyncClient(timeout=_UPLOAD_TIMEOUT if files else _TIMEOUT) as client:
            if files:
                # multipart: nested objects (reply_markup) must be JSON strings
                form = {
                    k: json.dumps(v) if isinstance(v, dict) else str(v) for k, v in payload.items()
                }
                resp = await client.post(url, data=form, files=files)
            else:
                resp = await client.post(url, json=payload)
        data = resp.json()
    except (httpx.HTTPError, ValueError) as exc:
        # Some httpx errors embed the request URL, which contains the bot token.
        error = str(exc).replace(settings.telegram_bot_token, "<redacted>")
        logger.warning("telegram_api_error", method=method, error=error)
        return None
    if not data.get("ok"):
        logger.info(
            "telegram_api_not_ok",
            method=method,
            code=data.get("error_code"),
            description=data.get("description"),
        )
        if track_blocked and data.get("error_code") == 403:
            _on_forbidden(payload.get("chat_id"))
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
    *,
    track_blocked: bool = True,
) -> bool:
    """
    Send an HTML message. Returns False if the user blocked the bot, etc.

    A 403 marks the user as having blocked the bot (and alerts admins once);
    pass track_blocked=False for messages that are themselves admin alerts.
    """
    payload: dict[str, Any] = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return await _call("sendMessage", payload, track_blocked=track_blocked) is not None


async def send_file(
    chat_id: int,
    path: Path,
    caption: str,
    reply_markup: dict[str, Any] | None = None,
    *,
    as_photo: bool = True,
) -> bool:
    """Upload a local file as a photo (or document) with an HTML caption."""
    try:
        content = await asyncio.to_thread(path.read_bytes)
    except OSError as exc:
        logger.warning("telegram_send_file_unreadable", path=str(path), error=str(exc))
        return False
    field, method = ("photo", "sendPhoto") if as_photo else ("document", "sendDocument")
    payload: dict[str, Any] = {"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    return (
        await _call(method, payload, files={field: (path.name, content)}, track_blocked=True)
        is not None
    )
