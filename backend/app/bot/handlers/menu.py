"""Menu callback handler."""

from aiogram import F, Router
from aiogram.types import CallbackQuery

from app.bot.keyboards.main import main_menu_keyboard

router = Router(name="menu")


@router.callback_query(F.data == "menu")
async def cb_menu(callback: CallbackQuery) -> None:
    """Return to main menu."""
    name = callback.from_user.first_name or "there"
    text = f"👋 <b>Welcome back, {name}!</b>\n\nWhat would you like to do today?"
    await callback.message.edit_text(text, reply_markup=main_menu_keyboard())
    await callback.answer()
