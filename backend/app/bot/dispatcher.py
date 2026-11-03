"""
Aiogram bot dispatcher setup.
"""

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.core.config import settings


def create_bot() -> Bot:
    """Create and configure the Telegram bot instance."""
    return Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher() -> Dispatcher:
    """
    Create and configure the Aiogram dispatcher.

    Handlers will be registered in subsequent steps.
    """
    return Dispatcher()
