"""
Broadcast runner: copies one admin message to every non-banned user.

Runs as a background task so the panel stays responsive. Throttled to stay
well under Telegram's ~30 msg/s limit, honours RetryAfter, and reports
progress by editing a single status message. One broadcast at a time.
"""

import asyncio
import contextlib
import time
from dataclasses import dataclass, field

import structlog
from aiogram import Bot
from aiogram.exceptions import (
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)
from aiogram.types import InlineKeyboardMarkup

from app.bot.keyboards.admin import back_only, broadcast_running
from app.bot.keyboards.main import btn, kb
from app.services import user_alerts
from app.services.admin_service import broadcast_recipients

logger = structlog.get_logger(__name__)

SEND_INTERVAL = 0.05  # ~20 messages / second
PROGRESS_EVERY = 3.0  # seconds between progress edits


@dataclass
class BroadcastJob:
    admin_id: int
    total: int = 0
    sent: int = 0
    blocked: int = 0
    failed: int = 0
    stopped: bool = False
    started: float = field(default_factory=time.monotonic)

    @property
    def done(self) -> int:
        return self.sent + self.blocked + self.failed

    def summary(self, title: str) -> str:
        elapsed = int(time.monotonic() - self.started)
        return (
            f"{title}\n\n"
            f"👥 Recipients: <b>{self.total:,}</b>\n"
            f"✅ Delivered: <b>{self.sent:,}</b>\n"
            f"🚫 Blocked the bot: <b>{self.blocked:,}</b>\n"
            f"⚠️ Failed: <b>{self.failed:,}</b>\n"
            f"⏱ {elapsed // 60}m {elapsed % 60}s"
        )


_job: BroadcastJob | None = None
_task: asyncio.Task | None = None


def current_job() -> BroadcastJob | None:
    return _job if _task is not None and not _task.done() else None


def stop_current() -> bool:
    job = current_job()
    if job is None:
        return False
    job.stopped = True
    return True


async def count_recipients() -> int:
    return len(await broadcast_recipients())


def start_broadcast(
    bot: Bot,
    *,
    admin_id: int,
    from_chat_id: int,
    message_id: int,
    with_button: bool,
    status_chat_id: int,
    status_message_id: int,
) -> bool:
    """Start the job. False if another broadcast is already running."""
    global _job, _task
    if current_job() is not None:
        return False
    _job = BroadcastJob(admin_id=admin_id)
    markup = kb([btn("🚀 Open UniPrism", web="/", style="primary")]) if with_button else None
    _task = asyncio.create_task(
        _run(bot, _job, from_chat_id, message_id, markup, status_chat_id, status_message_id)
    )
    return True


async def _copy(bot: Bot, user_id: int, from_chat_id: int, message_id: int, markup) -> str:
    for _ in range(3):
        try:
            await bot.copy_message(user_id, from_chat_id, message_id, reply_markup=markup)
            return "sent"
        except TelegramRetryAfter as exc:
            await asyncio.sleep(exc.retry_after + 0.5)
        except TelegramForbiddenError:
            return "blocked"
        except TelegramBadRequest as exc:
            # "chat not found" = user never opened the bot (created via the Mini App)
            logger.info("broadcast_bad_request", user_id=user_id, error=str(exc))
            return "failed"
        except Exception as exc:
            logger.warning("broadcast_send_error", user_id=user_id, error=str(exc))
            return "failed"
    return "failed"


async def _status(
    bot: Bot, chat_id: int, message_id: int, text: str, markup: InlineKeyboardMarkup
) -> None:
    with contextlib.suppress(TelegramBadRequest):
        await bot.edit_message_text(
            text, chat_id=chat_id, message_id=message_id, reply_markup=markup
        )


async def _run(
    bot: Bot,
    job: BroadcastJob,
    from_chat_id: int,
    message_id: int,
    markup: InlineKeyboardMarkup | None,
    status_chat_id: int,
    status_message_id: int,
) -> None:
    try:
        recipients = await broadcast_recipients()
        job.total = len(recipients)
        last_edit = 0.0
        # Users first found blocked by this broadcast get ONE combined "left"
        # alert at the end instead of one admin message each.
        newly_blocked: list[tuple[int, str | None]] = []
        for user_id in recipients:
            if job.stopped:
                break
            result = await _copy(bot, user_id, from_chat_id, message_id, markup)
            setattr(job, result, getattr(job, result) + 1)
            if result == "blocked":
                marked = await user_alerts.mark_bot_blocked(user_id, notify=False)
                if marked:
                    newly_blocked.append(marked)
            now = time.monotonic()
            if now - last_edit >= PROGRESS_EVERY:
                last_edit = now
                pct = int(job.done * 100 / job.total) if job.total else 100
                await _status(
                    bot,
                    status_chat_id,
                    status_message_id,
                    job.summary(f"📢 <b>Broadcasting… {pct}%</b>"),
                    broadcast_running(),
                )
            await asyncio.sleep(SEND_INTERVAL)
        title = "⏹ <b>Broadcast stopped</b>" if job.stopped else "✅ <b>Broadcast finished</b>"
        await _status(bot, status_chat_id, status_message_id, job.summary(title), back_only())
        await user_alerts.notify_blocked_batch(newly_blocked)
        logger.info(
            "broadcast_done", sent=job.sent, blocked=job.blocked, failed=job.failed, total=job.total
        )
    except Exception as exc:
        logger.exception("broadcast_crashed", error=str(exc))
        await _status(
            bot,
            status_chat_id,
            status_message_id,
            job.summary("❌ <b>Broadcast crashed</b> — see logs"),
            back_only(),
        )
