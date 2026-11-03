"""/help handler + help callback."""

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from app.bot.keyboards.main import back_keyboard

router = Router(name="help")

HELP_TEXT = (
    "❓ <b>Help & Commands</b>\n\n"
    "<b>Commands:</b>\n"
    "/start — Open main menu\n"
    "/help — This message\n"
    "/panel — Admin panel (admins only)\n\n"
    "<b>How to use:</b>\n"
    "1. Tap any button below to open the WebApp feature.\n"
    "2. Earn coins by winning Flash Quiz or inviting friends.\n"
    "3. Use coins for Essay Audit, Match Rate, and more.\n\n"
    "Need help? Contact @uniprism_support"
)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT, reply_markup=back_keyboard("menu"))


@router.callback_query(F.data == "help")
async def cb_help(callback: CallbackQuery) -> None:
    await callback.message.edit_text(HELP_TEXT, reply_markup=back_keyboard("menu"))
    await callback.answer()
