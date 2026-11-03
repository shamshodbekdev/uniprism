"""Main menu and back keyboards with color styling."""

from urllib.parse import urlencode

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    WebAppInfo,
)

from app.core.config import settings


def main_menu_keyboard(ref_code: str | None = None) -> InlineKeyboardMarkup:
    """
    Main menu with all WebApp buttons + help.

    `ref_code` (e.g. "ref_123") is forwarded to the Mini App as `?ref=` so it
    can confirm the applied invite to the new user.
    """
    webapp_url = settings.twa_url.rstrip("/")
    open_url = f"{webapp_url}/?{urlencode({'ref': ref_code})}" if ref_code else webapp_url
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🚀 Open UniPrism",
                    web_app=WebAppInfo(url=open_url),
                    style="primary",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📝 Essay Audit",
                    web_app=WebAppInfo(url=f"{webapp_url}/essay-audit"),
                    style="success",
                ),
                InlineKeyboardButton(
                    text="🎯 Match Rate",
                    web_app=WebAppInfo(url=f"{webapp_url}/match-rate"),
                    style="primary",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="🎓 Scholarships",
                    web_app=WebAppInfo(url=f"{webapp_url}/scholarships"),
                    style="success",
                ),
                InlineKeyboardButton(
                    text="🧪 Faculty Connect",
                    web_app=WebAppInfo(url=f"{webapp_url}/faculty-connect"),
                    style="primary",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="💬 Ask AI",
                    web_app=WebAppInfo(url=f"{webapp_url}/ai-chat"),
                    style="primary",
                ),
                InlineKeyboardButton(
                    text="💰 Wallet",
                    web_app=WebAppInfo(url=f"{webapp_url}/wallet"),
                    style="success",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="❓ Help",
                    callback_data="help",
                    style="primary",
                ),
            ],
        ]
    )


def back_keyboard(callback: str = "menu") -> InlineKeyboardMarkup:
    """Simple back button."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="⬅️ Back",
                    callback_data=callback,
                    style="primary",
                ),
            ],
        ]
    )
