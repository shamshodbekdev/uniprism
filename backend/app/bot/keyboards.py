"""Inline keyboards for the bot."""

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    WebAppInfo,
)

from app.core.config import settings


def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Main inline menu with WebApp + quick links."""
    webapp_url = settings.twa_url

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🚀 Open UniPrism",
                    web_app=WebAppInfo(url=webapp_url),
                )
            ],
            [
                InlineKeyboardButton(
                    text="📝 Essay Audit",
                    web_app=WebAppInfo(url=f"{webapp_url}/essay-audit"),
                ),
                InlineKeyboardButton(
                    text="🎯 Match Rate",
                    web_app=WebAppInfo(url=f"{webapp_url}/match-rate"),
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🎓 Scholarships",
                    web_app=WebAppInfo(url=f"{webapp_url}/scholarships"),
                ),
                InlineKeyboardButton(
                    text="🧪 Faculty Connect",
                    web_app=WebAppInfo(url=f"{webapp_url}/faculty-connect"),
                ),
            ],
            [
                InlineKeyboardButton(
                    text="💬 Ask AI",
                    web_app=WebAppInfo(url=f"{webapp_url}/ai-chat"),
                ),
                InlineKeyboardButton(
                    text="💰 Wallet",
                    web_app=WebAppInfo(url=f"{webapp_url}/wallet"),
                ),
            ],
            [
                InlineKeyboardButton(
                    text="❓ Help",
                    callback_data="help",
                ),
            ],
        ]
    )
    return keyboard


def back_keyboard() -> InlineKeyboardMarkup:
    """Simple back-to-menu keyboard."""
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="◀️ Back to menu", callback_data="menu")]]
    )
