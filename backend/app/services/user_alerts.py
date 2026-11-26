"""
Admin alerts for audience changes: a new subscriber, or a user who left.

- New user  → "🟢 Yangi obunachi" with the "How did you find us?" answer.
  Bot sign-ups are reported once they've joined the channel and answered the
  survey (`defer_new_user_alert` → `claim_deferred_join`); a first Mini App
  login is reported right away, with no source.
- User left → "🔴 Chiqib ketdi" when the user blocks the bot (Telegram sends a
  `my_chat_member` "kicked" update, and any later sendMessage fails with 403)
  or deletes their UniPrism account.

`users.bot_blocked_at` records the block, so each departure is reported once
no matter how many 403s follow; it is cleared when the user comes back.

The API-side alerts are detached tasks that first wait until the request's
transaction is visible (see payment_alerts for why BackgroundTasks can't be
used): a request that rolls back — including every test request — sends
nothing.
"""

from __future__ import annotations

import asyncio
import html
from collections.abc import Awaitable, Callable, Coroutine
from datetime import UTC, datetime, timedelta, timezone
from typing import Any

import structlog
from sqlalchemy import select, update

from app.core.config import settings
from app.db import redis as _redis  # read .redis_client at call time
from app.db.session import AsyncSessionLocal
from app.integrations import telegram as telegram_api
from app.models.user import User

logger = structlog.get_logger(__name__)

LOCAL_TZ = timezone(timedelta(hours=5))  # Asia/Tashkent, no DST
VISIBILITY_POLLS = 20
VISIBILITY_INTERVAL = 0.25  # seconds → wait up to 5 s for the commit
JOIN_DEDUP_TTL_S = 10 * 60
PENDING_JOIN_TTL_S = 7 * 24 * 3600  # bot sign-up waiting for the survey answer
BATCH_NAMES_MAX = 20

REASON_BLOCKED = "blocked"
REASON_DELETED = "deleted"
_REASON_TEXT = {
    REASON_BLOCKED: "Botni bloklagan",
    REASON_DELETED: "Akkauntini o'chirgan",
}

# "How did you find us?" answers (users.referral_source) → admin-facing label.
REFERRAL_SOURCES: dict[str, str] = {
    "instagram": "Instagram",
    "friends": "Do'stlar / Oila",
    "telegram": "Telegram",
    "google": "Google",
    "youtube": "YouTube",
    "other": "Boshqa",
}

_tasks: set[asyncio.Task] = set()


def _spawn(coro: Coroutine[Any, Any, Any]) -> None:
    task = asyncio.create_task(coro)
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


def _now() -> datetime:
    return datetime.now(UTC)


def _stamp(when: datetime) -> str:
    return when.astimezone(LOCAL_TZ).strftime("%Y-%m-%d %H:%M:%S")


def _name(full_name: str | None, telegram_id: int) -> str:
    """Escaped name that opens the user's Telegram profile when tapped."""
    shown = (full_name or "").strip() or f"User #{telegram_id}"
    return f'<a href="tg://user?id={telegram_id}">{html.escape(shown[:64])}</a>'


# ------------------------------------------------------------------ texts


def joined_text(
    telegram_id: int,
    full_name: str | None,
    username: str | None,
    when: datetime,
    source: str | None = None,
) -> str:
    handle = f" (@{html.escape(username)})" if username else ""
    label = REFERRAL_SOURCES.get(source or "", "—")
    return (
        "🟢 <b>Yangi obunachi · UniPrism</b>\n"
        f"👤 {_name(full_name, telegram_id)}{handle}\n"
        f"🕐 {_stamp(when)}\n"
        f"🔗 Ochiq havola: @{html.escape(settings.telegram_bot_username)}\n"
        f"📊 <b>Manba: {html.escape(label, quote=False)}</b>"
    )


def left_text(
    telegram_id: int, full_name: str | None, when: datetime, reason: str = REASON_BLOCKED
) -> str:
    return (
        "🔴 <b>Chiqib ketdi · UniPrism</b>\n"
        f"👤 {_name(full_name, telegram_id)}\n"
        f"🕐 {_stamp(when)}\n"
        f"📌 {_REASON_TEXT.get(reason, reason)}"
    )


def left_batch_text(users: list[tuple[int, str | None]], when: datetime) -> str:
    """One alert for many users found blocked at once (e.g. during a broadcast)."""
    lines = [f"👤 {_name(name, tg_id)}" for tg_id, name in users[:BATCH_NAMES_MAX]]
    if len(users) > BATCH_NAMES_MAX:
        lines.append(f"… va yana {len(users) - BATCH_NAMES_MAX} ta")
    return (
        "🔴 <b>Chiqib ketdi · UniPrism</b>\n"
        f"👥 {len(users)} ta foydalanuvchi botni bloklagan\n"
        + "\n".join(lines)
        + f"\n🕐 {_stamp(when)}"
    )


# ------------------------------------------------------------------ sending


async def _send_to_admins(text: str) -> None:
    for chat_id in settings.user_alert_chat_ids_list:
        # track_blocked=False: an admin who blocked the bot must not trigger
        # another "left" alert from inside this one.
        if not await telegram_api.send_message(chat_id, text, track_blocked=False):
            logger.warning("user_alert_failed", chat_id=chat_id)


async def _wait_for(check: Callable[[], Awaitable[bool]]) -> bool:
    """Poll `check` until it is true (the request's commit is visible)."""
    for _ in range(VISIBILITY_POLLS):
        if await check():
            return True
        await asyncio.sleep(VISIBILITY_INTERVAL)
    return False


async def _user_exists(telegram_id: int) -> bool:
    async with AsyncSessionLocal() as s:
        row = await s.execute(select(User.telegram_id).where(User.telegram_id == telegram_id))
        return row.scalar_one_or_none() is not None


async def _claim_join_alert(telegram_id: int) -> bool:
    """False if this user's join was already reported (bot and Mini App racing)."""
    client = _redis.redis_client
    if client is None:
        return True
    try:
        return bool(
            await client.set(f"alert:joined:{telegram_id}", "1", nx=True, ex=JOIN_DEDUP_TTL_S)
        )
    except Exception as exc:  # Redis down: better a duplicate than a missed alert
        logger.warning("user_alert_dedup_failed", error=str(exc))
        return True


async def defer_new_user_alert(telegram_id: int) -> bool:
    """
    Hold a bot sign-up's alert until the survey is answered. False if it
    can't be held (no Redis) — the caller should then alert right away.
    """
    client = _redis.redis_client
    if client is None:
        return False
    try:
        await client.set(f"alert:pending_join:{telegram_id}", "1", ex=PENDING_JOIN_TTL_S)
        return True
    except Exception as exc:
        logger.warning("user_alert_defer_failed", error=str(exc))
        return False


async def claim_deferred_join(telegram_id: int) -> bool:
    """True once for a sign-up whose alert `defer_new_user_alert` held back."""
    client = _redis.redis_client
    if client is None:
        return False
    try:
        return bool(await client.getdel(f"alert:pending_join:{telegram_id}"))
    except Exception as exc:
        logger.warning("user_alert_claim_deferred_failed", error=str(exc))
        return False


# ------------------------------------------------------------------ new users


async def notify_new_user(
    telegram_id: int,
    full_name: str | None,
    username: str | None,
    *,
    wait_for_commit: bool = False,
    source: str | None = None,
) -> bool:
    """Send the "new subscriber" alert. Returns True if it was sent."""
    when = _now()
    try:
        if wait_for_commit and not await _wait_for(lambda: _user_exists(telegram_id)):
            logger.info("user_alert_skipped_not_committed", telegram_id=telegram_id)
            return False
        if not await _claim_join_alert(telegram_id):
            return False
        await _send_to_admins(joined_text(telegram_id, full_name, username, when, source))
        return True
    except Exception as exc:
        logger.warning("user_alert_join_failed", telegram_id=telegram_id, error=str(exc))
        return False


def schedule_new_user_alert(
    telegram_id: int,
    full_name: str | None,
    username: str | None,
    *,
    wait_for_commit: bool,
    source: str | None = None,
) -> None:
    """Fire-and-forget "new subscriber" alert."""
    _spawn(
        notify_new_user(
            telegram_id, full_name, username, wait_for_commit=wait_for_commit, source=source
        )
    )


# ------------------------------------------------------------- users who left


async def mark_bot_blocked(
    telegram_id: int, *, notify: bool = True
) -> tuple[int, str | None] | None:
    """
    Record that the user blocked the bot. Only the first call after a block
    changes anything (and alerts admins); returns (telegram_id, full_name) then,
    else None (unknown user, or already marked).
    """
    when = _now()
    try:
        async with AsyncSessionLocal() as s:
            row = (
                await s.execute(
                    update(User)
                    .where(User.telegram_id == telegram_id, User.bot_blocked_at.is_(None))
                    .values(bot_blocked_at=when)
                    .returning(User.full_name)
                )
            ).first()
            await s.commit()
    except Exception as exc:
        logger.warning("mark_bot_blocked_failed", telegram_id=telegram_id, error=str(exc))
        return None
    if row is None:
        return None
    logger.info("user_blocked_bot", telegram_id=telegram_id)
    if notify:
        await _send_to_admins(left_text(telegram_id, row.full_name, when, REASON_BLOCKED))
    return telegram_id, row.full_name


async def mark_bot_unblocked(telegram_id: int) -> None:
    """The user is talking to the bot again (unblocked it / pressed /start)."""
    try:
        async with AsyncSessionLocal() as s:
            await s.execute(
                update(User)
                .where(User.telegram_id == telegram_id, User.bot_blocked_at.is_not(None))
                .values(bot_blocked_at=None)
            )
            await s.commit()
    except Exception as exc:
        logger.warning("mark_bot_unblocked_failed", telegram_id=telegram_id, error=str(exc))


def schedule_mark_bot_blocked(telegram_id: int) -> None:
    """Called on a 403 from sendMessage; must not slow the caller down."""
    _spawn(mark_bot_blocked(telegram_id))


async def notify_blocked_batch(users: list[tuple[int, str | None]]) -> None:
    """Alert for users `mark_bot_blocked(..., notify=False)` just marked."""
    if len(users) == 1:
        tg_id, name = users[0]
        await _send_to_admins(left_text(tg_id, name, _now(), REASON_BLOCKED))
    elif users:
        await _send_to_admins(left_batch_text(users, _now()))


async def notify_account_deleted(telegram_id: int, full_name: str | None) -> bool:
    """Alert once the deletion is committed. Returns True if it was sent."""
    try:
        if not await _wait_for(lambda: _user_gone(telegram_id)):
            logger.info("user_alert_skipped_delete_not_committed", telegram_id=telegram_id)
            return False
        await _send_to_admins(left_text(telegram_id, full_name, _now(), REASON_DELETED))
        return True
    except Exception as exc:
        logger.warning("user_alert_delete_failed", telegram_id=telegram_id, error=str(exc))
        return False


async def _user_gone(telegram_id: int) -> bool:
    return not await _user_exists(telegram_id)


def schedule_account_deleted_alert(telegram_id: int, full_name: str | None) -> None:
    _spawn(notify_account_deleted(telegram_id, full_name))
