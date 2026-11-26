"""/start — mandatory channel subscription, referral deep links, main menu.

Referral links look like https://t.me/<bot>?start=ref_<inviter_id>. Telegram
delivers them here as "/start ref_<inviter_id>", so the bot is the first (and
most reliable) place to bind the invitee to the inviter. The inviter is paid
once the invitee has joined the channel — checked right here, and again on
every "check" tap and Mini App login while the referral is pending.

Once subscribed, a user who hasn't said yet is asked "How did you find us?"
(once; saved to users.referral_source). A new bot user's admin alert waits for
that answer so it can carry the source.
"""

import html

import structlog
from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message, User as TgUser
from sqlalchemy import select, update

from app.bot.callbacks import Nav, Src
from app.bot.keyboards.main import (
    add_friend_keyboard,
    main_menu_keyboard,
    referral_source_keyboard,
    subscription_required_keyboard,
)
from app.bot.subscription import is_subscribed
from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models.referral import ReferralSource
from app.models.user import User
from app.repositories.referral import ReferralRepository
from app.repositories.user import UserRepository
from app.services import user_alerts
from app.services.admin_service import register_bot_user
from app.services.referral_service import (
    REFERRAL_CODE_PREFIX,
    ReferralError,
    ReferralService,
    complete_pending_referral,
    parse_friend_code,
    referral_code_for,
)
from app.utils.users import display_name

logger = structlog.get_logger(__name__)

router = Router(name="start")


def subscribe_text(invited: bool = False) -> str:
    channel = html.escape(settings.telegram_channel_username)
    if invited:
        return (
            "👋 <b>You've been invited to UniPrism!</b>\n\n"
            f"Join our official channel {channel} to unlock the bot — your friend "
            "gets a bonus as soon as you do.\n\n"
            "Once you've joined, tap <b>I've joined — check</b>."
        )
    return (
        "🔒 <b>One quick step</b>\n\n"
        f"To use UniPrism, please join our official channel {channel} — "
        "that's where we post scholarships, deadlines and Flash Quiz drops.\n\n"
        "Once you've joined, tap <b>I've joined — check</b>."
    )


def welcome_text(first_name: str | None) -> str:
    name = html.escape(first_name or "there")
    return (
        f"👋 <b>Welcome, {name}!</b>\n\n"
        "I'm <b>UniPrism</b> — your AI-powered admissions assistant.\n\n"
        "📝 Audit your essays with AI\n"
        "🎯 Check your chances at top universities\n"
        "🎓 Discover 1,000+ universities and scholarships\n"
        "🧪 Reach real professors with Faculty Connect\n"
        "🎤 Practice admission interviews\n"
        "💬 Ask admissions questions 24/7\n\n"
        "Tap <b>Open UniPrism</b> to get started 👇"
    )


SURVEY_TEXT = (
    "🤔 <b>How did you find us?</b>\n\nPick one — it helps us reach more students like you."
)
SURVEY_THANKS = "✅ <b>Thank you!</b> Your answer has been saved."


def _full_name(tg_user: TgUser) -> str | None:
    return " ".join(p for p in (tg_user.first_name, tg_user.last_name) if p).strip() or None


# ---------------------------------------------------------------- referral helpers


async def bind_referral(tg_user: TgUser, code: str) -> str | None:
    """
    Bind the (new) user to the inviter.

    Returns the referral code when the user is (now or already) bound to this
    inviter, else None. Rule violations are logged, never shown as errors —
    a returning user tapping a friend's link should just see the normal menu.
    """
    try:
        async with AsyncSessionLocal() as session:
            user, _ = await UserRepository(session).get_or_create(
                telegram_id=tg_user.id,
                username=tg_user.username,
                full_name=_full_name(tg_user),
                language_code=tg_user.language_code,
            )
            result = await ReferralService(session).apply(user, code, source=ReferralSource.BOT)
            await session.commit()
            return referral_code_for(result.inviter.telegram_id)
    except ReferralError as exc:
        logger.info("bot_referral_rejected", user_id=tg_user.id, code=exc.code)
    except Exception as exc:
        logger.exception("bot_referral_failed", user_id=tg_user.id, error=str(exc))
    return None


async def pending_referral_code(user_id: int) -> str | None:
    """Referral code of the user's inviter, if the user was referred."""
    try:
        async with AsyncSessionLocal() as session:
            referral = await ReferralRepository(session).get_by_invitee(user_id)
            return referral_code_for(referral.inviter_id) if referral else None
    except Exception as exc:
        logger.warning("bot_referral_lookup_failed", user_id=user_id, error=str(exc))
        return None


# ---------------------------------------------------------------- survey helpers


async def needs_survey(user_id: int) -> bool:
    """True if the user hasn't answered "How did you find us?" yet."""
    try:
        async with AsyncSessionLocal() as session:
            row = await session.execute(
                select(User.referral_source).where(User.telegram_id == user_id)
            )
            found = row.first()
            return found is not None and found.referral_source is None
    except Exception as exc:  # never lock anyone out of the menu over the survey
        logger.warning("bot_survey_lookup_failed", user_id=user_id, error=str(exc))
        return False


async def save_referral_source(user_id: int, source: str) -> bool:
    """Store the first answer only. True if this call saved it."""
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            update(User)
            .where(User.telegram_id == user_id, User.referral_source.is_(None))
            .values(referral_source=source)
        )
        await session.commit()
        return result.rowcount > 0


async def subscribed_reply(
    user_id: int, first_name: str | None, ref_code: str | None
) -> tuple[str, InlineKeyboardMarkup]:
    """What a subscribed user sees next: the survey (once), then the main menu."""
    if await needs_survey(user_id):
        return SURVEY_TEXT, referral_source_keyboard()
    return welcome_text(first_name), main_menu_keyboard(ref_code)


# ---------------------------------------------------------------- handlers


@router.message(CommandStart())
async def cmd_start(message: Message, bot: Bot, command: CommandObject, state: FSMContext) -> None:
    tg_user = message.from_user
    await state.clear()  # /start always gets you out of a half-finished admin step

    payload = (command.args or "").strip()
    friend_id = parse_friend_code(payload)

    try:
        _, created = await register_bot_user(
            tg_user.id, tg_user.username, _full_name(tg_user), tg_user.language_code
        )
        # New users are reported after the subscription + survey, with their
        # answer. Friend-QR users skip both, so they (and everyone when the
        # alert can't be held back) are reported now. Already committed —
        # no need to wait for visibility.
        if created and (
            friend_id is not None or not await user_alerts.defer_new_user_alert(tg_user.id)
        ):
            user_alerts.schedule_new_user_alert(
                tg_user.id, _full_name(tg_user), tg_user.username, wait_for_commit=False
            )
    except Exception as exc:
        logger.exception("bot_user_register_failed", user_id=tg_user.id, error=str(exc))

    if friend_id is not None:
        # Scanned an add-friend QR with the phone camera. The Mini App doesn't
        # require the channel, so send them straight to the add-friend page.
        await message.answer(**await friend_link_reply(tg_user.id, friend_id))
        return

    ref_code = (
        await bind_referral(tg_user, payload) if payload.startswith(REFERRAL_CODE_PREFIX) else None
    )

    if not await is_subscribed(bot, tg_user.id, fresh=True):
        await message.answer(
            subscribe_text(invited=bool(ref_code)),
            reply_markup=subscription_required_keyboard(),
            disable_web_page_preview=True,
        )
        return

    if ref_code:
        await complete_pending_referral(tg_user.id, subscribed=True)

    text, markup = await subscribed_reply(tg_user.id, tg_user.first_name, ref_code)
    await message.answer(text, reply_markup=markup)


async def friend_link_reply(me: int, friend_id: int) -> dict:
    """Message kwargs for `/start friend_<id>`."""
    if friend_id == me:
        return {
            "text": "🙂 <b>That's your own QR code.</b>\n\nShow it to a friend so they can add you.",
            "reply_markup": main_menu_keyboard(),
        }
    async with AsyncSessionLocal() as db:
        other = await UserRepository(db).get_by_id(friend_id)
        name = display_name(other) if other else None
    if name is None:
        return {
            "text": "⚠️ <b>User not found.</b>\n\nThis QR code doesn't belong to a UniPrism student.",
            "reply_markup": main_menu_keyboard(),
        }
    safe = html.escape(name)
    return {
        "text": f"🤝 <b>Add {safe} as a friend?</b>\n\nTap the button to send your friend request.",
        "reply_markup": add_friend_keyboard(f"➕ Add {name}", friend_id),
    }


@router.callback_query(Nav.filter(F.to == "check_sub"))
@router.callback_query(F.data == "check_subscription")  # buttons sent by bot v1
async def cb_check_subscription(callback: CallbackQuery, bot: Bot) -> None:
    user_id = callback.from_user.id

    if not await is_subscribed(bot, user_id, fresh=True):
        await callback.answer(
            f"You haven't joined {settings.telegram_channel_username} yet. "
            "Join the channel, then tap the button again.",
            show_alert=True,
        )
        return

    await callback.answer("✅ Thanks for joining!")
    ref_code = await pending_referral_code(user_id)
    if ref_code:
        await complete_pending_referral(user_id, subscribed=True)

    text, markup = await subscribed_reply(user_id, callback.from_user.first_name, ref_code)
    try:
        await callback.message.edit_text(text, reply_markup=markup)
    except (TelegramBadRequest, AttributeError):
        await bot.send_message(user_id, text, reply_markup=markup)


@router.callback_query(Src.filter())
async def cb_referral_source(callback: CallbackQuery, callback_data: Src, bot: Bot) -> None:
    tg_user = callback.from_user
    source = callback_data.v
    if source not in user_alerts.REFERRAL_SOURCES:
        await callback.answer()
        return

    try:
        saved = await save_referral_source(tg_user.id, source)
    except Exception as exc:
        logger.exception("bot_survey_save_failed", user_id=tg_user.id, error=str(exc))
        await callback.answer("Something went wrong — please try again.", show_alert=True)
        return
    await callback.answer()

    if saved:
        logger.info("bot_survey_answered", user_id=tg_user.id, source=source)
        if await user_alerts.claim_deferred_join(tg_user.id):
            user_alerts.schedule_new_user_alert(
                tg_user.id,
                _full_name(tg_user),
                tg_user.username,
                wait_for_commit=False,
                source=source,
            )

    try:
        await callback.message.edit_text(SURVEY_THANKS)
    except (TelegramBadRequest, AttributeError):
        await bot.send_message(tg_user.id, SURVEY_THANKS)

    ref_code = await pending_referral_code(tg_user.id)
    await bot.send_message(
        tg_user.id, welcome_text(tg_user.first_name), reply_markup=main_menu_keyboard(ref_code)
    )


@router.callback_query(Nav.filter(F.to == "menu"))
@router.callback_query(F.data == "menu")  # buttons sent by bot v1
async def cb_menu(callback: CallbackQuery, bot: Bot) -> None:
    text = welcome_text(callback.from_user.first_name)
    try:
        await callback.message.edit_text(text, reply_markup=main_menu_keyboard())
    except (TelegramBadRequest, AttributeError):
        await bot.send_message(callback.from_user.id, text, reply_markup=main_menu_keyboard())
    await callback.answer()
