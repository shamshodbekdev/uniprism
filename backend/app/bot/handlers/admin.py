"""
Admin panel — /panel.

Navigation is 100% inline: every screen edits the panel message in place.
Steps that need typed input (search, custom amounts, rejection reasons,
broadcast content, promo codes) use FSM states; every such step has a
Cancel button, and /panel always resets to the home screen.

Only IDs in ADMIN_IDS reach this router (router-level filter). Non-admins
who type /panel are answered politely by the commands router.
"""

import contextlib
import html
import platform
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import aiogram
import structlog
from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import BaseFilter, Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    FSInputFile,
    InlineKeyboardMarkup,
    InputMediaDocument,
    InputMediaPhoto,
    Message,
    TelegramObject,
)

from app.bot import broadcast
from app.bot.callbacks import Adm, Bc, Pay, Prm, Usr
from app.bot.keyboards import admin as akb
from app.bot.keyboards.main import REFERRAL_SOURCE_BUTTONS, btn, kb
from app.bot.middlewares import forget_ban_status
from app.bot.version import BOT_VERSION
from app.core.app_state import is_admin, is_maintenance, set_maintenance
from app.core.config import settings
from app.models.payment import PaymentRequest
from app.models.promo import PromoCode
from app.models.user import User
from app.services import admin_service as svc, premium, promo_service
from app.services.payment_bot_service import (
    AlreadyReviewedError,
    approve_payment,
    count_pending,
    get_payment,
    get_pending_page,
    reject_payment,
)

logger = structlog.get_logger(__name__)

STARTED_AT = time.monotonic()
RECEIPTS_DIR = Path("uploads/receipts")
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}
MAX_CUSTOM_COINS = 100_000


class AdminFilter(BaseFilter):
    async def __call__(self, event: TelegramObject) -> bool:
        user = getattr(event, "from_user", None)
        return user is not None and is_admin(user.id)


router = Router(name="admin")
router.message.filter(AdminFilter())
router.callback_query.filter(AdminFilter())

# Typed text that isn't a command (commands keep working inside any step).
TEXT = F.text & ~F.text.startswith("/")


class UserSearch(StatesGroup):
    query = State()


class UserCoins(StatesGroup):
    amount = State()


class UserMessage(StatesGroup):
    content = State()


class PayReject(StatesGroup):
    reason = State()


class BroadcastFlow(StatesGroup):
    content = State()
    confirm = State()


class PromoWizard(StatesGroup):
    coins = State()
    uses = State()
    code = State()
    review = State()


# ================================================================ rendering


@dataclass(frozen=True)
class Media:
    kind: str  # "photo" | "document"
    file: FSInputFile


def load_receipt(receipt_url: str) -> Media | None:
    """Receipt file from the shared uploads volume. Only files inside uploads/receipts."""
    if not receipt_url.startswith("/uploads/receipts/"):
        return None
    path = RECEIPTS_DIR / Path(receipt_url).name
    if path.resolve().parent != RECEIPTS_DIR.resolve() or not path.is_file():
        return None
    ext = path.suffix.lower()
    if ext in IMAGE_EXT:
        return Media("photo", FSInputFile(path))
    if ext == ".pdf":
        return Media("document", FSInputFile(path))
    return None


async def _send(
    bot: Bot, chat_id: int, text: str, markup: InlineKeyboardMarkup | None, media: Media | None
) -> None:
    if media is None:
        await bot.send_message(chat_id, text, reply_markup=markup, disable_web_page_preview=True)
    elif media.kind == "photo":
        await bot.send_photo(chat_id, media.file, caption=text, reply_markup=markup)
    else:
        await bot.send_document(chat_id, media.file, caption=text, reply_markup=markup)


async def show(
    event: CallbackQuery | Message,
    text: str,
    markup: InlineKeyboardMarkup | None,
    media: Media | None = None,
) -> None:
    """
    Render a panel screen. From a button: edit the panel message in place
    (falling back to delete + resend when switching between text and media).
    From a typed message: send a fresh panel message.
    """
    bot = event.bot
    if isinstance(event, Message):
        await _send(bot, event.chat.id, text, markup, media)
        return

    msg = event.message
    if not isinstance(msg, Message):  # too old / inaccessible
        await _send(bot, event.from_user.id, text, markup, media)
        return

    current_is_media = bool(msg.photo or msg.document)
    try:
        if media is None and not current_is_media:
            await msg.edit_text(text, reply_markup=markup, disable_web_page_preview=True)
            return
        if media is not None and current_is_media:
            input_media = (
                InputMediaPhoto(media=media.file, caption=text)
                if media.kind == "photo"
                else InputMediaDocument(media=media.file, caption=text)
            )
            await msg.edit_media(input_media, reply_markup=markup)
            return
    except TelegramBadRequest as exc:
        if "message is not modified" in str(exc):
            return
        logger.info("panel_edit_fallback", error=str(exc))

    with contextlib.suppress(TelegramBadRequest):
        await msg.delete()
    await _send(bot, event.from_user.id, text, markup, media)


def esc(value: object) -> str:
    return html.escape(str(value))


def user_label(user: User | None, telegram_id: int | None = None) -> str:
    if user is None:
        return f"<code>{telegram_id}</code> <i>(no profile)</i>"
    name = esc(user.full_name or "No name")
    handle = f" · @{esc(user.username)}" if user.username else ""
    return f"<b>{name}</b>{handle} · <code>{user.telegram_id}</code>"


def fmt_dt(value: datetime | None) -> str:
    if value is None:
        return "—"
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(svc.LOCAL_TZ).strftime("%d %b %Y, %H:%M")


def ago(value: datetime | None) -> str:
    if value is None:
        return "never"
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    secs = int((datetime.now(UTC) - value).total_seconds())
    if secs < 60:
        return "just now"
    if secs < 3600:
        return f"{secs // 60} min ago"
    if secs < 86400:
        return f"{secs // 3600} h ago"
    return f"{secs // 86400} d ago"


async def notify(
    bot: Bot, chat_id: int, text: str, markup: InlineKeyboardMarkup | None = None
) -> bool:
    try:
        await bot.send_message(chat_id, text, reply_markup=markup, disable_web_page_preview=True)
        return True
    except (TelegramForbiddenError, TelegramBadRequest) as exc:
        logger.info("user_notify_failed", user_id=chat_id, error=str(exc))
        return False


def parse_amount(text: str | None, upper: int = MAX_CUSTOM_COINS) -> int | None:
    raw = (text or "").strip().replace(" ", "").replace(",", "").lstrip("+")
    if not raw.isdigit():
        return None
    value = int(raw)
    return value if 0 < value <= upper else None


# ================================================================ home


async def home_screen() -> tuple[str, InlineKeyboardMarkup]:
    pending = await count_pending()
    maintenance = await is_maintenance()
    status = "🛠 Maintenance mode is <b>ON</b>" if maintenance else "🟢 All systems normal"
    text = (
        "🛠 <b>UniPrism Admin Panel</b>\n\n"
        f"💳 Pending payments: <b>{pending}</b>\n"
        f"{status}\n\n"
        "Choose a section:"
    )
    return text, akb.panel_home(pending, maintenance)


@router.message(Command("panel"))
async def cmd_panel(message: Message, state: FSMContext) -> None:
    await state.clear()
    text, markup = await home_screen()
    await message.answer(text, reply_markup=markup)


@router.callback_query(Adm.filter(F.s == "home"))
async def cb_home(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    text, markup = await home_screen()
    await show(callback, text, markup)
    await callback.answer()


@router.callback_query(Adm.filter(F.s == "close"))
async def cb_close(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    with contextlib.suppress(TelegramBadRequest, AttributeError):
        await callback.message.delete()
    await callback.answer("Panel closed")


@router.callback_query(Adm.filter(F.s == "noop"))
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()


# ================================================================ statistics


def sources_block(st: svc.Stats) -> str:
    """ "Where users come from" lines for the stats screen."""
    labels = dict(REFERRAL_SOURCE_BUTTONS)
    answered = sum(n for _, n, _ in st.referral_sources)
    lines = ["<b>How users found us</b>"]
    if not answered:
        lines.append("<i>No survey answers yet.</i>")
    for source, n, week in st.referral_sources:
        pct = round(100 * n / answered)
        fresh = f" · +{week:,} this week" if week else ""
        lines.append(f"{labels.get(source, source)}: <b>{n:,}</b> ({pct}%){fresh}")
    lines.append(f"❔ Not answered yet: <b>{st.source_unanswered:,}</b>")
    return "\n".join(lines)


@router.callback_query(Adm.filter(F.s == "stats"))
async def cb_stats(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    st = await svc.get_stats()
    now = datetime.now(UTC).astimezone(svc.LOCAL_TZ)
    text = (
        "📊 <b>Statistics</b>\n\n"
        "<b>Users</b>\n"
        f"👥 Total users: <b>{st.total_users:,}</b>\n"
        f"🆕 New today: <b>{st.new_today:,}</b>\n"
        f"⚡️ Active today: <b>{st.active_today:,}</b>\n"
        f"📅 Active this week: <b>{st.active_week:,}</b>\n"
        f"🚫 Banned: <b>{st.banned_users:,}</b>\n"
        f"⭐️ Premium subscribers: <b>{st.premium_active:,}</b>\n"
        f"👑 VIP subscribers: <b>{st.vip_active:,}</b>\n\n"
        "<b>Coins & payments</b>\n"
        f"🪙 Total coins issued: <b>{st.coins_issued:,}</b>\n"
        f"👛 Coins in wallets: <b>{st.coins_in_wallets:,}</b>\n"
        f"⏳ Pending payments: <b>{st.pending_payments:,}</b>\n"
        f"✅ Approved payments: <b>{st.approved_payments:,}</b>\n"
        f"💵 Revenue: <b>{st.revenue_som:,} so'm</b>\n\n"
        "<b>Growth & content</b>\n"
        f"🎁 Completed referrals: <b>{st.referrals_completed:,}</b>\n"
        f"🎟 Active promo codes: <b>{st.active_promos:,}</b>\n"
        f"🏛 Universities: <b>{st.universities:,}</b>\n\n"
        f"{sources_block(st)}\n\n"
        f"<i>Updated {now:%d %b, %H:%M} (Tashkent)</i>"
    )
    await show(callback, text, akb.refresh_back("stats"))
    await callback.answer()


# ================================================================ payments


def payment_text(payment: PaymentRequest, user: User | None, header: str) -> str:
    return (
        f"{header}\n\n"
        f"🧾 Request <b>#{payment.id}</b>\n"
        f"👤 {user_label(user, payment.telegram_id)}\n"
        f"📦 Package: <b>{premium.package_label(payment.package_id, payment.coins)}</b> — "
        f"<b>{payment.amount_som:,} so'm</b>\n"
        + (
            f"{plan_line(user) if user else '📦 Plan: Free'}\n"
            if premium.is_premium_package(payment.package_id)
            else f"👛 Current balance: <b>{user.coin_balance if user else 0:,}</b>\n"
        )
        + f"🕒 Submitted: {fmt_dt(payment.created_at)}"
    )


async def render_pending(event: CallbackQuery | Message, index: int) -> None:
    page = await get_pending_page(index)
    if page.payment is None:
        await show(
            event,
            "💳 <b>Payments</b>\n\n✅ No pending payments — you're all caught up.",
            akb.payments_empty(),
        )
        return
    p = page.payment
    text = payment_text(p, page.user, f"💳 <b>Pending payment {page.index + 1} of {page.total}</b>")
    media = load_receipt(p.receipt_url)
    if media is None:
        text += f"\n\n⚠️ Receipt file not found: <code>{esc(p.receipt_url)}</code>"
    await show(event, text, akb.payment_review(p.id, page.index, page.total), media)


def reviewed_markup(label: str) -> InlineKeyboardMarkup:
    return kb([btn(label, cb=Adm(s="noop").pack())])


async def close_alert(bot: Bot, chat_id: int, message_id: int, label: str) -> None:
    """Replace the buttons of a new-payment alert with a status label."""
    with contextlib.suppress(TelegramBadRequest):
        await bot.edit_message_reply_markup(
            chat_id=chat_id, message_id=message_id, reply_markup=reviewed_markup(label)
        )


@router.callback_query(Adm.filter(F.s == "pay"))
async def cb_payments(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await render_pending(callback, 0)
    await callback.answer()


@router.callback_query(Pay.filter(F.a == "view"))
async def cb_payment_view(callback: CallbackQuery, callback_data: Pay, state: FSMContext) -> None:
    await state.clear()
    await render_pending(callback, callback_data.i)
    await callback.answer()


async def _already(callback: CallbackQuery, exc: AlreadyReviewedError, data: Pay) -> None:
    status = exc.payment.status.lower()
    await callback.answer(f"Request #{exc.payment.id} was already {status}.", show_alert=True)
    if data.src == "p":
        await render_pending(callback, data.i)
    elif callback.message:
        icon = "✅" if exc.payment.status == "APPROVED" else "❌"
        await close_alert(
            callback.bot,
            callback.message.chat.id,
            callback.message.message_id,
            f"{icon} {exc.payment.status.title()}",
        )


@router.callback_query(Pay.filter(F.a == "ok"))
async def cb_payment_approve(callback: CallbackQuery, callback_data: Pay, bot: Bot) -> None:
    try:
        payment = await approve_payment(callback_data.id, callback.from_user.id)
    except AlreadyReviewedError as exc:
        await _already(callback, exc, callback_data)
        return
    if payment is None:
        await callback.answer("Payment request not found.", show_alert=True)
        return

    user = await svc.get_user(payment.telegram_id)
    bought = premium.plan_for_package(payment.package_id)
    if bought is not None:
        await notify(bot, payment.telegram_id, *plan_approved_message(user))
        credited = f"{premium.PLAN_LABELS[bought]} activated"
    else:
        balance = f"\nYour balance is now <b>{user.coin_balance:,} coins</b>." if user else ""
        await notify(
            bot,
            payment.telegram_id,
            f"✅ <b>Payment approved!</b>\n\n<b>+{payment.coins} coins</b> have been added to your wallet.{balance}\n\nThank you for supporting UniPrism 💛",
            kb([btn("👛 Open wallet", web="/wallet", style="success")]),
        )
        credited = f"+{payment.coins} coins credited"
    logger.info("payment_approved", payment_id=payment.id, admin_id=callback.from_user.id)
    await callback.answer(f"✅ Approved #{payment.id} — {credited}")
    if callback_data.src == "p":
        await render_pending(callback, callback_data.i)
    else:
        name = esc(callback.from_user.first_name or "admin")
        await close_alert(
            bot,
            callback.message.chat.id,
            callback.message.message_id,
            f"✅ Approved by {name} · "
            + (premium.PLAN_LABELS[bought] if bought else f"+{payment.coins}"),
        )


@router.callback_query(Pay.filter(F.a == "no"))
async def cb_payment_reject(callback: CallbackQuery, callback_data: Pay) -> None:
    payment = await get_payment(callback_data.id)
    if payment is None or payment.status != "PENDING":
        await callback.answer("This request has already been reviewed.", show_alert=True)
        return
    with contextlib.suppress(TelegramBadRequest):
        await callback.message.edit_reply_markup(
            reply_markup=akb.reject_reasons(callback_data.id, callback_data.i, callback_data.src)
        )
    await callback.answer("Choose a reason for the rejection")


async def restore_review_markup(
    bot: Bot, chat_id: int, message_id: int, payment_id: int, index: int, src: str
) -> None:
    """Put Approve / Reject (and paging) back on a payment message."""
    total = max(await count_pending(), index + 1) if src == "p" else 1
    with contextlib.suppress(TelegramBadRequest):
        await bot.edit_message_reply_markup(
            chat_id=chat_id,
            message_id=message_id,
            reply_markup=akb.payment_review(payment_id, index if src == "p" else 0, total, src),
        )


@router.callback_query(Pay.filter(F.a == "back"))
async def cb_payment_reasons_cancel(
    callback: CallbackQuery, callback_data: Pay, state: FSMContext
) -> None:
    """Cancel on the reasons keyboard: restore Approve / Reject."""
    await state.clear()
    await restore_review_markup(
        callback.bot,
        callback.message.chat.id,
        callback.message.message_id,
        callback_data.id,
        callback_data.i,
        callback_data.src,
    )
    await callback.answer()


@router.callback_query(Pay.filter(F.a == "xc"))
async def cb_payment_custom_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    """Cancel on the "type a reason" prompt."""
    data = await state.get_data()
    await state.clear()
    with contextlib.suppress(TelegramBadRequest):
        await callback.message.delete()
    if "pay_id" in data:
        await restore_review_markup(
            callback.bot,
            data["alert_chat"],
            data["alert_msg"],
            data["pay_id"],
            data.get("pay_i", 0),
            data.get("pay_src", "p"),
        )
    await callback.answer("Cancelled")


async def do_reject(bot: Bot, admin_id: int, payment_id: int, reason: str) -> PaymentRequest:
    """Reject + notify. Raises AlreadyReviewedError / LookupError."""
    payment = await reject_payment(payment_id, admin_id, reason)
    if payment is None:
        raise LookupError(payment_id)
    await notify(
        bot,
        payment.telegram_id,
        f"❌ <b>Payment request #{payment.id} was declined</b>\n\n"
        f"📦 {premium.package_label(payment.package_id, payment.coins)} — {payment.amount_som:,} so'm\n"
        f"📝 Reason: <i>{esc(reason)}</i>\n\n"
        "If you believe this is a mistake, contact @uniprism_support with your receipt.",
        kb([btn("👛 Open wallet", web="/wallet", style="primary")]),
    )
    logger.info("payment_rejected", payment_id=payment.id, admin_id=admin_id)
    return payment


@router.callback_query(Pay.filter(F.a == "rsn"))
async def cb_payment_reason(callback: CallbackQuery, callback_data: Pay, bot: Bot) -> None:
    reasons = akb.REJECT_REASONS
    reason = reasons[callback_data.r] if 0 <= callback_data.r < len(reasons) else reasons[0]
    try:
        payment = await do_reject(bot, callback.from_user.id, callback_data.id, reason)
    except AlreadyReviewedError as exc:
        await _already(callback, exc, callback_data)
        return
    except LookupError:
        await callback.answer("Payment request not found.", show_alert=True)
        return
    await callback.answer(f"❌ Rejected #{payment.id} — user notified")
    if callback_data.src == "p":
        await render_pending(callback, callback_data.i)
    else:
        name = esc(callback.from_user.first_name or "admin")
        await close_alert(
            bot, callback.message.chat.id, callback.message.message_id, f"❌ Rejected by {name}"
        )


@router.callback_query(Pay.filter(F.a == "custom"))
async def cb_payment_custom_reason(
    callback: CallbackQuery, callback_data: Pay, state: FSMContext
) -> None:
    await state.set_state(PayReject.reason)
    await state.update_data(
        pay_id=callback_data.id,
        pay_i=callback_data.i,
        pay_src=callback_data.src,
        alert_chat=callback.message.chat.id,
        alert_msg=callback.message.message_id,
    )
    prompt = await callback.message.answer(
        f"✍️ Type the rejection reason for request <b>#{callback_data.id}</b>.\n"
        "<i>It will be sent to the user as-is.</i>",
        reply_markup=kb([btn("✖️ Cancel", cb=Pay(a="xc", id=callback_data.id).pack())]),
    )
    await state.update_data(prompt_msg=prompt.message_id)
    await callback.answer()


@router.message(PayReject.reason, TEXT)
async def msg_payment_reason(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    await state.clear()
    reason = message.text.strip()[:500]
    try:
        payment = await do_reject(bot, message.from_user.id, data["pay_id"], reason)
    except AlreadyReviewedError as exc:
        await message.answer(
            f"ℹ️ Request #{exc.payment.id} was already {exc.payment.status.lower()}."
        )
        return
    except LookupError:
        await message.answer("Payment request not found.")
        return
    for msg_id in (data.get("prompt_msg"), message.message_id):
        if msg_id:
            with contextlib.suppress(TelegramBadRequest):
                await bot.delete_message(message.chat.id, msg_id)
    await message.answer(f"❌ Request <b>#{payment.id}</b> rejected — the user has been notified.")
    if data.get("pay_src") == "p":
        # Replace the old panel message with the next pending payment
        with contextlib.suppress(TelegramBadRequest):
            await bot.delete_message(data["alert_chat"], data["alert_msg"])
        await render_pending(message, data.get("pay_i", 0))
    else:
        name = esc(message.from_user.first_name or "admin")
        await close_alert(bot, data["alert_chat"], data["alert_msg"], f"❌ Rejected by {name}")


# ================================================================ users


def plan_line(u: User) -> str:
    """Plan + expiry for the admin user card."""
    plan = premium.user_plan(u)
    if plan == premium.PLAN_VIP:
        return f"👑 Plan: <b>VIP</b> · until {fmt_dt(u.subscription_expires_at)}"
    if plan == premium.PLAN_PREMIUM:
        return f"⭐️ Plan: <b>Premium</b> · until {fmt_dt(u.subscription_expires_at)}"
    if u.subscription_plan in premium.PAID_PLANS and u.subscription_expires_at:
        label = "VIP" if u.subscription_plan == premium.PLAN_VIP else "Premium"
        return f"📦 Plan: Free · {label} expired {fmt_dt(u.subscription_expires_at)}"
    return "📦 Plan: Free"


def plan_approved_message(user: User | None) -> tuple[str, InlineKeyboardMarkup]:
    """The user's "payment approved" note for a Premium / VIP payment."""
    plan = premium.user_plan(user) if user else premium.PLAN_PREMIUM
    until = (
        f" until <b>{fmt_dt(user.subscription_expires_at)}</b>"
        if user and user.subscription_expires_at
        else ""
    )
    if plan == premium.PLAN_VIP:
        text = (
            f"✅ <b>Payment approved!</b>\n\n👑 <b>UniSpeak VIP</b> is active{until}.\n"
            "Unlimited sessions, priority AI, your Personal Mentor, exclusive "
            "materials and 1-on-1 support are all unlocked.\n\n"
            "Thank you for supporting UniPrism 💛"
        )
        markup = kb(
            [btn("👑 Open VIP Club", web="/vip", style="success")],
            [btn("🎤 Open UniSpeak", web="/unispeak")],
        )
    else:
        text = (
            f"✅ <b>Payment approved!</b>\n\n⭐️ <b>UniSpeak Premium</b> is active{until}.\n"
            "Enjoy unlimited UniSpeak sessions every day.\n\nThank you for supporting UniPrism 💛"
        )
        markup = kb([btn("🎤 Open UniSpeak", web="/unispeak", style="success")])
    return text, markup


def card_text(card: svc.UserCard) -> str:
    u = card.user
    badges = []
    if is_admin(u.telegram_id):
        badges.append("🛡 Admin")
    if u.is_banned:
        badges.append("🚫 <b>BANNED</b>")
    badge_line = f"{' · '.join(badges)}\n" if badges else ""
    handle = f"@{esc(u.username)}" if u.username else "no username"
    rating = f"{u.rating_average:.1f} ({u.rating_count})" if u.rating_count else "—"
    return (
        f"👤 <b>{esc(u.full_name or 'No name')}</b>\n"
        f"{badge_line}"
        f"🆔 <code>{u.telegram_id}</code> · {handle}\n\n"
        f"👛 Balance: <b>{u.coin_balance:,} coins</b>\n"
        f"📈 Earned / spent: {card.coins_earned:,} / {card.coins_spent:,}\n"
        f"🔥 Streak: {u.streak_count} days\n"
        f"🎁 Referrals: {card.referrals_invited} invited · {card.referrals_completed} completed\n"
        f"💳 Payments: {card.payments_approved} approved of {card.payments_total}\n"
        f"{plan_line(u)}\n"
        f"⭐️ Rating: {rating}\n\n"
        f"🗓 Joined: {fmt_dt(u.created_at)}\n"
        f"🕒 Last active: {ago(u.last_active_at)}"
    )


async def render_card(event: CallbackQuery | Message, telegram_id: int) -> None:
    card = await svc.get_user_card(telegram_id)
    if card is None:
        await show(event, "User not found.", akb.users_home())
        return
    await show(event, card_text(card), akb.user_card(card.user, is_admin(telegram_id)))


USERS_PROMPT = (
    "👥 <b>Users</b>\n\nSend a <b>Telegram ID</b>, <b>@username</b> or <b>name</b> to find a user."
)


@router.callback_query(Adm.filter(F.s == "users"))
async def cb_users(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UserSearch.query)
    await show(callback, USERS_PROMPT, akb.users_home())
    await callback.answer()


@router.message(UserSearch.query, TEXT)
async def msg_user_search(message: Message) -> None:
    query = message.text.strip()
    users = await svc.search_users(query)
    if not users:
        await message.answer(
            f"🔎 No users match <b>{esc(query[:64])}</b>. Try another ID, @username or name.",
            reply_markup=akb.users_home(),
        )
    elif len(users) == 1:
        await render_card(message, users[0].telegram_id)
    else:
        await message.answer(
            f"🔎 <b>{len(users)} users</b> match <b>{esc(query[:64])}</b>:",
            reply_markup=akb.user_list(users),
        )


@router.callback_query(Usr.filter(F.a == "recent"))
async def cb_users_recent(callback: CallbackQuery) -> None:
    users = await svc.recent_users()
    await show(callback, "🆕 <b>Recent sign-ups</b>", akb.user_list(users))
    await callback.answer()


@router.callback_query(Usr.filter(F.a == "card"))
async def cb_user_card(callback: CallbackQuery, callback_data: Usr, state: FSMContext) -> None:
    if await state.get_state() != UserSearch.query.state:
        await state.clear()
    await render_card(callback, callback_data.id)
    await callback.answer()


@router.callback_query(Usr.filter(F.a.in_({"add", "sub"})))
async def cb_user_coins(callback: CallbackQuery, callback_data: Usr) -> None:
    user = await svc.get_user(callback_data.id)
    if user is None:
        await callback.answer("User not found.", show_alert=True)
        return
    sign = 1 if callback_data.a == "add" else -1
    verb = "➕ <b>Add coins</b> to" if sign > 0 else "➖ <b>Remove coins</b> from"
    await show(
        callback,
        f"{verb} {user_label(user)}\n\nCurrent balance: <b>{user.coin_balance:,} coins</b>",
        akb.coin_amounts(user.telegram_id, sign),
    )
    await callback.answer()


async def apply_coins(bot: Bot, admin_id: int, telegram_id: int, amount: int) -> str:
    """Adjust balance; returns a short result line for the admin."""
    try:
        balance = await svc.adjust_coins(telegram_id, amount, admin_id)
    except svc.CoinAdjustError as exc:
        return f"⚠️ {exc}"
    if amount > 0:
        await notify(
            bot,
            telegram_id,
            f"🎁 <b>+{amount} coins</b> from the UniPrism team!\n\nYour balance is now <b>{balance:,} coins</b>.",
            kb([btn("👛 Open wallet", web="/wallet", style="success")]),
        )
    logger.info("admin_coin_adjust", admin_id=admin_id, user_id=telegram_id, amount=amount)
    return f"{'+' if amount > 0 else '−'}{abs(amount)} coins · new balance {balance:,}"


@router.callback_query(Usr.filter(F.a == "amt"))
async def cb_user_amount(callback: CallbackQuery, callback_data: Usr, bot: Bot) -> None:
    result = await apply_coins(bot, callback.from_user.id, callback_data.id, callback_data.v)
    await callback.answer(result, show_alert=result.startswith("⚠️"))
    await render_card(callback, callback_data.id)


@router.callback_query(Usr.filter(F.a == "custom"))
async def cb_user_custom_amount(
    callback: CallbackQuery, callback_data: Usr, state: FSMContext
) -> None:
    await state.set_state(UserCoins.amount)
    await state.update_data(uid=callback_data.id, sign=1 if callback_data.v >= 0 else -1)
    action = "add" if callback_data.v >= 0 else "remove"
    await show(
        callback,
        f"✍️ How many coins should I <b>{action}</b>?\n<i>Send a whole number from 1 to {MAX_CUSTOM_COINS:,}.</i>",
        akb.back_to_user(callback_data.id),
    )
    await callback.answer()


@router.message(UserCoins.amount, TEXT)
async def msg_user_amount(message: Message, state: FSMContext, bot: Bot) -> None:
    amount = parse_amount(message.text)
    data = await state.get_data()
    if amount is None:
        await message.answer(
            f"Please send a whole number from 1 to {MAX_CUSTOM_COINS:,}.",
            reply_markup=akb.back_to_user(data["uid"]),
        )
        return
    await state.set_state(UserSearch.query)  # back in Users: typing searches again
    result = await apply_coins(bot, message.from_user.id, data["uid"], amount * data["sign"])
    await message.answer(result)
    await render_card(message, data["uid"])


@router.callback_query(Usr.filter(F.a == "ban"))
async def cb_user_ban(callback: CallbackQuery, callback_data: Usr) -> None:
    if is_admin(callback_data.id):
        await callback.answer("Admins can't be banned.", show_alert=True)
        return
    user = await svc.get_user(callback_data.id)
    if user is None:
        await callback.answer("User not found.", show_alert=True)
        return
    await show(
        callback,
        f"🚫 <b>Ban {user_label(user)}?</b>\n\n"
        "They will lose access to the bot and the UniPrism app until unbanned.",
        akb.ban_confirm(user.telegram_id),
    )
    await callback.answer()


@router.callback_query(Usr.filter(F.a.in_({"ban_ok", "unban"})))
async def cb_user_set_ban(callback: CallbackQuery, callback_data: Usr, bot: Bot) -> None:
    banned = callback_data.a == "ban_ok"
    if banned and is_admin(callback_data.id):
        await callback.answer("Admins can't be banned.", show_alert=True)
        return
    if not await svc.set_banned(callback_data.id, banned):
        await callback.answer("User not found.", show_alert=True)
        return
    forget_ban_status(callback_data.id)
    logger.info(
        "admin_ban_change", admin_id=callback.from_user.id, user_id=callback_data.id, banned=banned
    )
    if not banned:
        await notify(
            bot, callback_data.id, "✅ Your UniPrism account has been restored. Welcome back!"
        )
    await callback.answer("🚫 User banned" if banned else "✅ User unbanned")
    await render_card(callback, callback_data.id)


@router.callback_query(Usr.filter(F.a == "msg"))
async def cb_user_message(callback: CallbackQuery, callback_data: Usr, state: FSMContext) -> None:
    user = await svc.get_user(callback_data.id)
    if user is None:
        await callback.answer("User not found.", show_alert=True)
        return
    await state.set_state(UserMessage.content)
    await state.update_data(uid=user.telegram_id)
    await show(
        callback,
        f"✉️ Send the message for {user_label(user)}.\n\n"
        "<i>Text, photo, video, voice or a file — it's delivered exactly as you send it.</i>",
        akb.back_to_user(user.telegram_id),
    )
    await callback.answer()


@router.message(UserMessage.content, ~F.text.startswith("/"))
async def msg_user_message(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    await state.set_state(UserSearch.query)  # back in Users: typing searches again
    try:
        await bot.copy_message(data["uid"], message.chat.id, message.message_id)
        await message.answer("✅ Message delivered.")
    except (TelegramForbiddenError, TelegramBadRequest) as exc:
        await message.answer(f"⚠️ Couldn't deliver: {esc(exc.message)}")
    await render_card(message, data["uid"])


# ================================================================ broadcast


@router.callback_query(Adm.filter(F.s == "bc"))
async def cb_broadcast(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    job = broadcast.current_job()
    if job is not None:
        await show(
            callback,
            job.summary("📢 <b>A broadcast is already running</b>"),
            akb.broadcast_running(),
        )
        await callback.answer()
        return
    recipients = await broadcast.count_recipients()
    await state.set_state(BroadcastFlow.content)
    await show(
        callback,
        "📢 <b>Broadcast</b>\n\n"
        f"Send the message you want to deliver to <b>{recipients:,}</b> users.\n\n"
        "<i>Text, photo, video, document — formatting and media are kept. "
        "You'll see a confirmation before anything is sent.</i>",
        akb.broadcast_prompt(),
    )
    await callback.answer()


@router.message(BroadcastFlow.content, ~F.text.startswith("/"))
async def msg_broadcast_content(message: Message, state: FSMContext) -> None:
    recipients = await broadcast.count_recipients()
    await state.set_state(BroadcastFlow.confirm)
    await state.update_data(src_chat=message.chat.id, src_msg=message.message_id, with_button=False)
    await message.reply(
        f"📢 <b>Ready to send the message above to {recipients:,} users.</b>\n\n"
        "Optionally attach an <b>Open UniPrism</b> button, then confirm.",
        reply_markup=akb.broadcast_confirm(False),
    )


@router.callback_query(Bc.filter(F.a == "btn"), BroadcastFlow.confirm)
async def cb_broadcast_toggle_button(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    with_button = not data.get("with_button", False)
    await state.update_data(with_button=with_button)
    await callback.message.edit_reply_markup(reply_markup=akb.broadcast_confirm(with_button))
    await callback.answer("Button attached" if with_button else "Button removed")


@router.callback_query(Bc.filter(F.a == "send"), BroadcastFlow.confirm)
async def cb_broadcast_send(callback: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    await state.clear()
    status = await callback.message.edit_text(
        "📢 <b>Broadcast starting…</b>", reply_markup=akb.broadcast_running()
    )
    started = broadcast.start_broadcast(
        bot,
        admin_id=callback.from_user.id,
        from_chat_id=data["src_chat"],
        message_id=data["src_msg"],
        with_button=data.get("with_button", False),
        status_chat_id=status.chat.id,
        status_message_id=status.message_id,
    )
    if not started:
        await callback.message.edit_text(
            "⚠️ Another broadcast is already running.", reply_markup=akb.back_only()
        )
    logger.info("broadcast_started", admin_id=callback.from_user.id)
    await callback.answer("Broadcast started" if started else "Already running")


@router.callback_query(Bc.filter(F.a.in_({"btn", "send"})))
async def cb_broadcast_expired(callback: CallbackQuery) -> None:
    await callback.answer("This draft has expired — open Broadcast again.", show_alert=True)


@router.callback_query(Bc.filter(F.a == "cancel"))
async def cb_broadcast_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await show(callback, "📢 Broadcast cancelled — nothing was sent.", akb.back_only())
    await callback.answer()


@router.callback_query(Bc.filter(F.a == "stop"))
async def cb_broadcast_stop(callback: CallbackQuery) -> None:
    stopped = broadcast.stop_current()
    await callback.answer("Stopping…" if stopped else "No broadcast is running.")


# ================================================================ promo codes


def promo_text(p: PromoCode) -> str:
    uses = f"{p.used_count} / {p.max_uses}" if p.max_uses else f"{p.used_count} / unlimited"
    if not p.is_active:
        status = "⏸ Inactive"
    elif p.is_exhausted:
        status = "⚪️ Used up"
    else:
        status = "🟢 Active"
    return (
        f"🎟 <b>{esc(p.code)}</b>\n\n"
        f"🪙 Reward: <b>{p.coins} coins</b>\n"
        f"👥 Redemptions: <b>{uses}</b>\n"
        f"📍 Status: {status}\n"
        f"🗓 Created: {fmt_dt(p.created_at)}\n\n"
        f"Users redeem it with <code>/redeem {esc(p.code)}</code>"
    )


async def render_promos(event: CallbackQuery | Message) -> None:
    promos = await promo_service.list_promos()
    if promos:
        text = (
            "🎁 <b>Promo codes</b>\n\nTap a code to manage it. 🟢 active · ⚪️ inactive or used up"
        )
    else:
        text = "🎁 <b>Promo codes</b>\n\nNo promo codes yet. Create one to reward your community!"
    await show(event, text, akb.promo_list(promos))


@router.callback_query(Prm.filter(F.a == "list"))
async def cb_promos(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await render_promos(callback)
    await callback.answer()


@router.callback_query(Prm.filter(F.a == "view"))
async def cb_promo_view(callback: CallbackQuery, callback_data: Prm) -> None:
    promo = await promo_service.get_promo(callback_data.id)
    if promo is None:
        await callback.answer("Promo code not found.", show_alert=True)
        return
    await show(callback, promo_text(promo), akb.promo_detail(promo))
    await callback.answer()


@router.callback_query(Prm.filter(F.a == "toggle"))
async def cb_promo_toggle(callback: CallbackQuery, callback_data: Prm) -> None:
    promo = await promo_service.toggle_promo(callback_data.id)
    if promo is None:
        await callback.answer("Promo code not found.", show_alert=True)
        return
    await callback.answer("Activated" if promo.is_active else "Deactivated")
    await show(callback, promo_text(promo), akb.promo_detail(promo))


@router.callback_query(Prm.filter(F.a == "del"))
async def cb_promo_delete(callback: CallbackQuery, callback_data: Prm) -> None:
    promo = await promo_service.get_promo(callback_data.id)
    if promo is None:
        await callback.answer("Promo code not found.", show_alert=True)
        return
    await show(
        callback,
        f"🗑 <b>Delete {esc(promo.code)}?</b>\n\nIt can't be redeemed anymore. Coins already given stay with users.",
        akb.promo_delete_confirm(promo.id),
    )
    await callback.answer()


@router.callback_query(Prm.filter(F.a == "del_ok"))
async def cb_promo_delete_ok(
    callback: CallbackQuery, callback_data: Prm, state: FSMContext
) -> None:
    await state.clear()
    await promo_service.delete_promo(callback_data.id)
    await callback.answer("Deleted")
    await render_promos(callback)


@router.callback_query(Prm.filter(F.a == "new"))
async def cb_promo_new(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await state.set_state(PromoWizard.coins)
    await show(
        callback,
        "🎁 <b>New promo code</b> · step 1 of 3\n\nHow many <b>coins</b> should it give?\n<i>Pick one or type a number.</i>",
        akb.promo_coins(),
    )
    await callback.answer()


async def _ask_uses(event: CallbackQuery | Message, state: FSMContext, coins: int) -> None:
    await state.update_data(coins=coins)
    await state.set_state(PromoWizard.uses)
    await show(
        event,
        f"🎁 <b>New promo code</b> · step 2 of 3\n\nReward: <b>{coins} coins</b>\n\n"
        "How many people can redeem it?\n<i>Pick one or type a number.</i>",
        akb.promo_uses(),
    )


async def _review(
    event: CallbackQuery | Message, state: FSMContext, code: str | None = None
) -> None:
    data = await state.get_data()
    code = code or data.get("code") or promo_service.generate_code()
    await state.update_data(code=code)
    await state.set_state(PromoWizard.review)
    uses = data.get("uses")
    await show(
        event,
        "🎁 <b>New promo code</b> · step 3 of 3\n\n"
        f"🎟 Code: <code>{esc(code)}</code>\n"
        f"🪙 Reward: <b>{data['coins']} coins</b>\n"
        f"👥 Limit: <b>{uses if uses else 'unlimited'}</b>\n\n"
        "Create it, roll a new random code or type your own.",
        akb.promo_review(),
    )


@router.callback_query(Prm.filter(F.a == "coins"), PromoWizard.coins)
async def cb_promo_coins(callback: CallbackQuery, callback_data: Prm, state: FSMContext) -> None:
    await _ask_uses(callback, state, callback_data.v)
    await callback.answer()


@router.message(PromoWizard.coins, TEXT)
async def msg_promo_coins(message: Message, state: FSMContext) -> None:
    coins = parse_amount(message.text)
    if coins is None:
        await message.answer(
            f"Please send a whole number from 1 to {MAX_CUSTOM_COINS:,}.",
            reply_markup=akb.wizard_cancel(),
        )
        return
    await _ask_uses(message, state, coins)


@router.callback_query(Prm.filter(F.a == "uses"), PromoWizard.uses)
async def cb_promo_uses(callback: CallbackQuery, callback_data: Prm, state: FSMContext) -> None:
    await state.update_data(uses=callback_data.v or None)
    await _review(callback, state)
    await callback.answer()


@router.message(PromoWizard.uses, TEXT)
async def msg_promo_uses(message: Message, state: FSMContext) -> None:
    uses = parse_amount(message.text, upper=1_000_000)
    if uses is None:
        await message.answer(
            "Please send a whole number (1 or more).", reply_markup=akb.wizard_cancel()
        )
        return
    await state.update_data(uses=uses)
    await _review(message, state)


@router.callback_query(Prm.filter(F.a == "regen"), PromoWizard.review)
async def cb_promo_regen(callback: CallbackQuery, state: FSMContext) -> None:
    await _review(callback, state, promo_service.generate_code())
    await callback.answer("New code generated")


@router.callback_query(Prm.filter(F.a == "code"), PromoWizard.review)
async def cb_promo_custom_code(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(PromoWizard.code)
    await show(
        callback,
        "✍️ Type the promo code.\n<i>3–32 characters: letters, digits, '-' or '_'. It's saved in UPPERCASE.</i>",
        akb.wizard_cancel(),
    )
    await callback.answer()


@router.message(PromoWizard.code, TEXT)
async def msg_promo_code(message: Message, state: FSMContext) -> None:
    code = promo_service.normalize_code(message.text)
    if not promo_service.CODE_RE.match(code):
        await message.answer(
            "That code isn't valid. Use 3–32 letters, digits, '-' or '_'.",
            reply_markup=akb.wizard_cancel(),
        )
        return
    await _review(message, state, code)


@router.callback_query(Prm.filter(F.a == "create"), PromoWizard.review)
async def cb_promo_create(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    try:
        promo = await promo_service.create_promo(
            data["code"], data["coins"], data.get("uses"), callback.from_user.id
        )
    except promo_service.PromoError as exc:
        await callback.answer(str(exc), show_alert=True)
        return
    await state.clear()
    logger.info("promo_created", admin_id=callback.from_user.id, code=promo.code)
    await callback.answer("✅ Promo code created")
    await show(
        callback, "✅ <b>Promo code created</b>\n\n" + promo_text(promo), akb.promo_detail(promo)
    )


@router.callback_query(Prm.filter(F.a.in_({"coins", "uses", "regen", "code", "create"})))
async def cb_promo_expired(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer("This draft has expired — start a new promo code.", show_alert=True)
    await render_promos(callback)


# ================================================================ settings


def _uptime() -> str:
    secs = int(time.monotonic() - STARTED_AT)
    days, rem = divmod(secs, 86400)
    hours, rem = divmod(rem, 3600)
    return f"{days}d {hours}h {rem // 60}m" if days else f"{hours}h {rem // 60}m"


async def settings_screen() -> tuple[str, InlineKeyboardMarkup]:
    maintenance = await is_maintenance()
    admins = ", ".join(f"<code>{a}</code>" for a in settings.admin_ids_list)
    text = (
        "⚙️ <b>Settings</b>\n\n"
        f"🛠 Maintenance mode: <b>{'ON' if maintenance else 'OFF'}</b>\n"
        "<i>When ON, everyone except admins sees a maintenance notice in the bot "
        "and the app's API returns 503.</i>\n\n"
        f"🤖 Bot version: <b>{BOT_VERSION}</b>\n"
        f"📦 aiogram {aiogram.__version__} · Python {platform.python_version()}\n"
        f"🌍 Environment: {esc(settings.app_env)}\n"
        f"⏱ Uptime: {_uptime()}\n"
        f"🛡 Admins: {admins}"
    )
    return text, akb.settings_kb(maintenance)


@router.callback_query(Adm.filter(F.s == "set"))
async def cb_settings(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    text, markup = await settings_screen()
    await show(callback, text, markup)
    await callback.answer()


@router.callback_query(Adm.filter(F.s == "maint"))
async def cb_toggle_maintenance(callback: CallbackQuery) -> None:
    enabled = not await is_maintenance()
    try:
        await set_maintenance(enabled)
    except Exception as exc:
        logger.exception("maintenance_toggle_failed", error=str(exc))
        await callback.answer(
            "Couldn't change maintenance mode (Redis unavailable).", show_alert=True
        )
        return
    logger.info("maintenance_toggled", admin_id=callback.from_user.id, enabled=enabled)
    await callback.answer(
        "🛠 Maintenance mode ON" if enabled else "🟢 Maintenance mode OFF", show_alert=True
    )
    text, markup = await settings_screen()
    await show(callback, text, markup)


# ================================================================ fallbacks


@router.message(StateFilter(UserCoins, PayReject, PromoWizard, UserSearch), ~F.text.startswith("/"))
async def msg_expected_text(message: Message) -> None:
    await message.answer("✍️ Please send a text message — or tap Cancel above.")
