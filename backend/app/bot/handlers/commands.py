"""
User commands. Every feature lives in the Mini App, so commands are thin
shortcuts that open the right screen: /help /profile /wallet /invite
/live_chat /premium, plus /redeem for promo codes and a friendly fallback.
"""

import html
from datetime import timedelta, timezone

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject, StateFilter
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select

from app.bot.callbacks import Nav
from app.bot.keyboards.main import (
    back_to_menu_keyboard,
    invite_keyboard,
    main_menu_keyboard,
    open_page_keyboard,
    premium_keyboard,
    subscription_required_keyboard,
)
from app.bot.subscription import is_subscribed
from app.core.app_state import is_admin
from app.core.constants import PLAN_DAYS, PREMIUM_PRICE_SOM, REWARD_REFERRAL, VIP_PRICE_SOM
from app.db.session import AsyncSessionLocal
from app.models.user import User
from app.services import premium
from app.services.promo_service import PromoError, redeem
from app.services.referral_service import referral_link_for

router = Router(name="commands")

HELP_TEXT = (
    "❓ <b>UniPrism — Help</b>\n\n"
    "<b>Commands</b>\n"
    "/start — main menu\n"
    "/profile — your profile\n"
    "/wallet — coins and purchases\n"
    "/invite — invite friends and earn coins\n"
    "/live_chat — study together on video (2-4 people)\n"
    "/premium — Premium and VIP plans: unlimited speaking sessions and more\n"
    "/redeem <code>CODE</code> — redeem a promo code\n"
    "/help — this message\n\n"
    "<b>Coins</b>\n"
    "Earn coins by winning Flash Quiz, inviting friends and redeeming promo codes. "
    "Only Essay Audit and Match Rate cost coins — everything else is free. "
    "Top up any time in the Wallet.\n\n"
    "Questions? Write to @uniprism_support"
)

NOT_ADMIN_TEXT = "🔒 The admin panel is available to UniPrism administrators only."


async def _gate(message: Message, bot: Bot) -> bool:
    """Commands require the channel subscription, same as /start."""
    if is_admin(message.from_user.id) or await is_subscribed(bot, message.from_user.id):
        return True
    await message.answer(
        "🔒 Please join our channel first, then try again.",
        reply_markup=subscription_required_keyboard(),
    )
    return False


@router.message(Command("help"))
async def cmd_help(message: Message, bot: Bot) -> None:
    if await _gate(message, bot):
        await message.answer(HELP_TEXT, reply_markup=main_menu_keyboard())


@router.callback_query(Nav.filter(F.to == "help"))
@router.callback_query(F.data == "help")  # buttons sent by bot v1
async def cb_help(callback: CallbackQuery, bot: Bot) -> None:
    try:
        await callback.message.edit_text(HELP_TEXT, reply_markup=back_to_menu_keyboard())
    except (TelegramBadRequest, AttributeError):
        await bot.send_message(
            callback.from_user.id, HELP_TEXT, reply_markup=back_to_menu_keyboard()
        )
    await callback.answer()


_TASHKENT = timezone(timedelta(hours=5))


def premium_text(user: User | None) -> str:
    text = (
        "💎 <b>UniSpeak plans</b>\n\n"
        "🆓 <b>Free</b> — 5 sessions a day, all sections.\n\n"
        f"⭐ <b>Premium</b> — <b>{PREMIUM_PRICE_SOM:,} UZS/month</b>\n"
        "Unlimited sessions, priority AI.\n\n"
        f"👑 <b>VIP</b> — <b>{VIP_PRICE_SOM:,} UZS/month</b>\n"
        "Everything in Premium + personal mentor, exclusive materials, "
        "1-on-1 support.\n\n"
        "💳 Pay via <b>Uzcard / Humo</b> and upload the receipt — "
        "we activate it within 1–2 hours."
    )
    plan = premium.user_plan(user) if user is not None else premium.PLAN_FREE
    if plan != premium.PLAN_FREE and user is not None and user.subscription_expires_at:
        until = user.subscription_expires_at.astimezone(_TASHKENT).strftime("%d %b %Y")
        name = "VIP" if plan == premium.PLAN_VIP else "Premium"
        text += (
            f"\n\n✅ Your {name} is active until <b>{until}</b>. "
            f"Paying again adds {PLAN_DAYS} more days."
        )
    return text


async def premium_reply(user_id: int) -> dict:
    """Message kwargs for /premium and the ⭐ Premium menu button."""
    async with AsyncSessionLocal() as db:
        row = (
            await db.execute(
                select(User.subscription_plan, User.subscription_expires_at).where(
                    User.telegram_id == user_id
                )
            )
        ).first()
    user = (
        User(telegram_id=user_id, subscription_plan=row[0], subscription_expires_at=row[1])
        if row
        else None
    )
    plan = premium.user_plan(user) if user is not None else premium.PLAN_FREE
    return {"text": premium_text(user), "reply_markup": premium_keyboard(plan)}


@router.message(Command("premium"))
async def cmd_premium(message: Message, bot: Bot) -> None:
    if await _gate(message, bot):
        await message.answer(**await premium_reply(message.from_user.id))


@router.callback_query(Nav.filter(F.to == "premium"))
async def cb_premium(callback: CallbackQuery, bot: Bot) -> None:
    reply = await premium_reply(callback.from_user.id)
    try:
        await callback.message.edit_text(**reply)
    except (TelegramBadRequest, AttributeError):
        await bot.send_message(callback.from_user.id, **reply)
    await callback.answer()


@router.message(Command("profile"))
async def cmd_profile(message: Message, bot: Bot) -> None:
    if await _gate(message, bot):
        await message.answer(
            "👤 <b>Your profile</b>\n\nYour stats, streak, portfolio and settings are in the app.",
            reply_markup=open_page_keyboard("👤 Open my profile", "/profile"),
        )


@router.message(Command("wallet"))
async def cmd_wallet(message: Message, bot: Bot) -> None:
    if await _gate(message, bot):
        await message.answer(
            "👛 <b>Your wallet</b>\n\nCheck your balance, top up coins and see your history.",
            reply_markup=open_page_keyboard("👛 Open wallet", "/wallet"),
        )


@router.message(Command("invite"))
async def cmd_invite(message: Message, bot: Bot) -> None:
    if not await _gate(message, bot):
        return
    link = referral_link_for(message.from_user.id)
    await message.answer(
        "🎁 <b>Invite friends — earn coins</b>\n\n"
        f"You get <b>+{REWARD_REFERRAL} coins</b> for every friend who joins UniPrism "
        "with your link and subscribes to our channel.\n\n"
        f"Your link:\n<code>{html.escape(link)}</code>",
        reply_markup=invite_keyboard(link),
        disable_web_page_preview=True,
    )


@router.message(Command("live_chat", "livechat"))
async def cmd_live_chat(message: Message, bot: Bot) -> None:
    if await _gate(message, bot):
        await message.answer(
            "📚 <b>Study Together</b>\n\nStudy on video with up to 3 other students — invite your friends or join an open room.",
            reply_markup=open_page_keyboard("🎥 Open Study Together", "/live-chat"),
        )


@router.message(Command("redeem", "promo"))
async def cmd_redeem(message: Message, bot: Bot, command: CommandObject) -> None:
    if not await _gate(message, bot):
        return
    code = (command.args or "").strip()
    if not code:
        await message.answer(
            "🎟 <b>Redeem a promo code</b>\n\nSend it like this:\n<code>/redeem UNI-CODE</code>"
        )
        return
    try:
        promo, balance = await redeem(message.from_user.id, code)
    except PromoError as exc:
        await message.answer(f"❌ {html.escape(str(exc))}")
        return
    await message.answer(
        f"🎉 <b>+{promo.coins} coins!</b>\n\nPromo code <code>{html.escape(promo.code)}</code> "
        f"redeemed. Your balance is now <b>{balance:,} coins</b>.",
        reply_markup=open_page_keyboard("👛 Open wallet", "/wallet"),
    )


@router.message(Command("panel"))
async def cmd_panel_denied(message: Message) -> None:
    """Reached only by non-admins — the admin router handles /panel for admins."""
    await message.answer(NOT_ADMIN_TEXT)


@router.message(StateFilter(None))
async def fallback(message: Message, bot: Bot) -> None:
    if await _gate(message, bot):
        await message.answer(
            "🤖 I work best through the app. Pick something below or use /help.",
            reply_markup=main_menu_keyboard(),
        )


@router.callback_query()
async def stale_callback(callback: CallbackQuery) -> None:
    """Buttons from old messages or a previous bot version."""
    await callback.answer("This button has expired. Send /start to refresh.", show_alert=True)
