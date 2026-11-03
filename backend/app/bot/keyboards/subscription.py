"""Subscription required keyboard."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.core.config import settings

CHANNEL_URL = settings.telegram_channel_url
CHANNEL_USERNAME = settings.telegram_channel_username


def subscription_required_keyboard() -> InlineKeyboardMarkup:
    """Keyboard shown when user must subscribe to the channel."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="+ Subscribe to Channel",
                    url=CHANNEL_URL,
                    style="primary",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="Check",
                    callback_data="check_subscription",
                    style="success",
                ),
            ],
        ]
    )
