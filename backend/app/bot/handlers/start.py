"""/start handler — mandatory channel subscription + referral deep links.

Referral links look like https://t.me/<bot>?start=ref_<inviter_id>. Telegram
delivers them here as "/start ref_<inviter_id>", so the bot is the first (and
most reliable) place to bind the invitee to the inviter. The inviter is paid
once the invitee has joined the channel — checked right here, and again on
every "Check" tap and Mini App login while the referral is pending.
"""

import structlog
from aiogram import Bot, F, Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import CallbackQuery, Message, User as TgUser

from app.bot.keyboards.main import main_menu_keyboard
from app.bot.keyboards.subscription import (
    CHANNEL_USERNAME,
    subscription_required_keyboard,
)
from app.db.session import AsyncSessionLocal
from app.models.referral import ReferralSource
from app.repositories.referral import ReferralRepository
from app.repositories.user import UserRepository
from app.services.referral_service import (
    REFERRAL_CODE_PREFIX,
    ReferralError,
    ReferralService,
    complete_pending_referral,
    referral_code_for,
)

logger = structlog.get_logger(__name__)

router = Router(name="start")

SUBSCRIBE_MESSAGE = (
    "❌ <b>Sorry!</b>\n\n"
    "Before using our bot fully, you need to subscribe to our official channel.\n\n"
    "After subscribing, tap the <b>Check</b> button below."
)

REFERRAL_SUBSCRIBE_MESSAGE = (
    "👋 <b>You were invited to UniPrism!</b>\n\n"
    "Subscribe to our official channel to unlock the bot — your friend will "
    "get a bonus as soon as you join.\n\n"
    "After subscribing, tap the <b>Check</b> button below."
)

WELCOME_BODY = (
    "I'm <b>UniPrism</b> — your AI-powered admissions assistant.\n\n"
    "🎯 <b>What I can do:</b>\n"
    "• 📝 Audit your essays with AI\n"
    "• 🎯 Assess profile strength for MIT, Harvard, Oxford\n"
    "• 🎓 Match you with 50+ scholarships\n"
    "• 🧪 Connect you with real professors (Cold Email)\n"
    "• 💬 Answer admissions questions 24/7\n"
    "• 🎤 Practice interview answers\n"
    "• 🚀 Design extracurricular projects\n\n"
    "Tap <b>Open UniPrism</b> to start 👇"
)


def welcome_text(name: str) -> str:
    return f"👋 <b>Welcome, {name}!</b>\n\n{WELCOME_BODY}"


async def is_subscribed(bot: Bot, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(
            chat_id=CHANNEL_USERNAME,
            user_id=user_id,
        )
        return member.status in ("member", "administrator", "creator")
    except Exception:
        return False


# ---------------------------------------------------------------- referral helpers


async def bind_referral(tg_user: TgUser, code: str) -> str | None:
    """
    Create the user (if new) and bind them to the inviter.

    Returns the referral code when the user is (now or already) bound to this
    inviter, else None. Rule violations are logged, never shown as errors —
    a returning user tapping a friend's link should just see the normal menu.
    """
    full_name = " ".join(p for p in (tg_user.first_name, tg_user.last_name) if p).strip() or None
    try:
        async with AsyncSessionLocal() as session:
            user, _ = await UserRepository(session).get_or_create(
                telegram_id=tg_user.id,
                username=tg_user.username,
                full_name=full_name,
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
async def cmd_start(message: Message, bot: Bot, command: CommandObject) -> None:
    tg_user = message.from_user
    user_id = tg_user.id

    payload = (command.args or "").strip()
    ref_code: str | None = None
    if payload.startswith(REFERRAL_CODE_PREFIX):
        ref_code = await bind_referral(tg_user, payload)

    if not await is_subscribed(bot, user_id):
        await message.answer(
            REFERRAL_SUBSCRIBE_MESSAGE if ref_code else SUBSCRIBE_MESSAGE,
            reply_markup=subscription_required_keyboard(),
            disable_web_page_preview=True,
        )
        return

    if ref_code:
        await complete_pending_referral(user_id, subscribed=True)

    name = tg_user.first_name or "there"
    await message.answer(welcome_text(name), reply_markup=main_menu_keyboard(ref_code))


@router.callback_query(F.data == "check_subscription")
async def cb_check_subscription(callback: CallbackQuery, bot: Bot) -> None:
    user_id = callback.from_user.id

    if not await is_subscribed(bot, user_id):
        await callback.answer(
            "❌ You haven't subscribed to the channel yet.\n\n"
            f"Please subscribe to {CHANNEL_USERNAME} and try again.",
            show_alert=True,
        )
        return

    await callback.message.delete()
    await callback.answer("✅ Subscription confirmed!")

    ref_code = await pending_referral_code(user_id)
    if ref_code:
        await complete_pending_referral(user_id, subscribed=True)

    name = callback.from_user.first_name or "there"
    await callback.message.answer(welcome_text(name), reply_markup=main_menu_keyboard(ref_code))
