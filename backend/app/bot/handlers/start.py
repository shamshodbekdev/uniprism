"""/start — mandatory channel subscription, referral deep links, main menu.

Referral links look like https://t.me/<bot>?start=ref_<inviter_id>. Telegram
delivers them here as "/start ref_<inviter_id>", so the bot is the first (and
most reliable) place to bind the invitee to the inviter. The inviter is paid
once the invitee has joined the channel — checked right here, and again on
every "check" tap and Mini App login while the referral is pending.
"""

import html

import structlog
from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, User as TgUser

from app.bot.callbacks import Nav
from app.bot.keyboards.main import main_menu_keyboard, subscription_required_keyboard
from app.bot.subscription import is_subscribed
from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.models.referral import ReferralSource
from app.repositories.referral import ReferralRepository
from app.repositories.user import UserRepository
from app.services.admin_service import register_bot_user
from app.services.referral_service import (
    REFERRAL_CODE_PREFIX,
    ReferralError,
    ReferralService,
    complete_pending_referral,
    referral_code_for,
)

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


# ---------------------------------------------------------------- handlers


@router.message(CommandStart())
async def cmd_start(message: Message, bot: Bot, command: CommandObject, state: FSMContext) -> None:
    tg_user = message.from_user
    await state.clear()  # /start always gets you out of a half-finished admin step

    try:
        await register_bot_user(
            tg_user.id, tg_user.username, _full_name(tg_user), tg_user.language_code
        )
    except Exception as exc:
        logger.exception("bot_user_register_failed", user_id=tg_user.id, error=str(exc))

    payload = (command.args or "").strip()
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

    await message.answer(
        welcome_text(tg_user.first_name), reply_markup=main_menu_keyboard(ref_code)
    )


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

    text = welcome_text(callback.from_user.first_name)
    markup = main_menu_keyboard(ref_code)
    try:
        await callback.message.edit_text(text, reply_markup=markup)
    except (TelegramBadRequest, AttributeError):
        await bot.send_message(user_id, text, reply_markup=markup)


@router.callback_query(Nav.filter(F.to == "menu"))
@router.callback_query(F.data == "menu")  # buttons sent by bot v1
async def cb_menu(callback: CallbackQuery, bot: Bot) -> None:
    text = welcome_text(callback.from_user.first_name)
    try:
        await callback.message.edit_text(text, reply_markup=main_menu_keyboard())
    except (TelegramBadRequest, AttributeError):
        await bot.send_message(callback.from_user.id, text, reply_markup=main_menu_keyboard())
    await callback.answer()
