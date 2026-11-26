"""
Alert admins in Telegram when a user submits a payment receipt.

The alert carries the receipt and Approve / Reject buttons whose callback
data is handled by the bot's admin router.

Not a FastAPI BackgroundTask on purpose: since FastAPI 0.106 background tasks
run *before* yield-dependencies exit, i.e. before get_db() commits, so they
can't see the new row. `schedule_payment_alert` starts a detached task that
waits until the committed payment is visible (and gives up if it never is,
e.g. the request rolled back).
"""

import asyncio
import html
from pathlib import Path

import structlog

from app.bot.callbacks import Adm, Pay
from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.integrations import telegram as telegram_api
from app.models.payment import PaymentRequest
from app.models.user import User
from app.services.premium import package_label

logger = structlog.get_logger(__name__)

RECEIPTS_DIR = Path("uploads/receipts")
VISIBILITY_POLLS = 20
VISIBILITY_INTERVAL = 0.25  # seconds → wait up to 5 s for the commit

_tasks: set[asyncio.Task] = set()
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def _markup(payment_id: int) -> dict:
    return {
        "inline_keyboard": [
            [
                {
                    "text": "✅ Approve",
                    "callback_data": Pay(a="ok", id=payment_id, src="n").pack(),
                    "style": "success",
                },
                {
                    "text": "❌ Reject",
                    "callback_data": Pay(a="no", id=payment_id, src="n").pack(),
                    "style": "danger",
                },
            ],
            [{"text": "💳 Open payments queue", "callback_data": Adm(s="pay").pack()}],
        ]
    }


def schedule_payment_alert(payment_id: int) -> None:
    """Fire-and-forget: alert admins once the payment row is committed."""
    task = asyncio.create_task(notify_admins_new_payment(payment_id, wait=True))
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)


async def _load(payment_id: int) -> tuple[PaymentRequest | None, User | None]:
    async with AsyncSessionLocal() as s:
        payment = await s.get(PaymentRequest, payment_id)
        user = await s.get(User, payment.telegram_id) if payment else None
        return payment, user


async def notify_admins_new_payment(payment_id: int, *, wait: bool = False) -> None:
    payment = user = None
    try:
        for _ in range(VISIBILITY_POLLS if wait else 1):
            payment, user = await _load(payment_id)
            if payment is not None:
                break
            await asyncio.sleep(VISIBILITY_INTERVAL)
    except Exception as exc:
        logger.warning("payment_alert_load_failed", payment_id=payment_id, error=str(exc))
        return
    if payment is None:
        logger.info("payment_alert_skipped_not_committed", payment_id=payment_id)
        return

    name = html.escape(user.full_name or "No name") if user else "Unknown"
    handle = f" · @{html.escape(user.username)}" if user and user.username else ""
    caption = (
        "🆕 <b>New payment request</b>\n\n"
        f"🧾 Request <b>#{payment.id}</b>\n"
        f"👤 <b>{name}</b>{handle} · <code>{payment.telegram_id}</code>\n"
        f"📦 <b>{package_label(payment.package_id, payment.coins)}</b> — "
        f"<b>{payment.amount_som:,} so'm</b>"
    )
    markup = _markup(payment.id)
    path = RECEIPTS_DIR / Path(payment.receipt_url).name
    ext = path.suffix.lower()

    has_file = await asyncio.to_thread(path.is_file)
    for admin_id in settings.admin_ids_list:
        if has_file and (ext in IMAGE_EXT or ext == ".pdf"):
            sent = await telegram_api.send_file(
                admin_id, path, caption, markup, as_photo=ext in IMAGE_EXT
            )
        else:
            sent = False
        if not sent:  # no/unsupported file, or upload failed — still alert in text
            sent = await telegram_api.send_message(
                admin_id, caption + "\n\n⚠️ <i>Receipt file unavailable.</i>", reply_markup=markup
            )
        if not sent:
            logger.warning("payment_alert_failed", admin_id=admin_id, payment_id=payment.id)
