"""Bot entrypoint — create bot, dispatcher, run polling."""

import asyncio

import structlog
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.bot.handlers import (
    admin as admin_handler,
    help as help_handler,
    menu as menu_handler,
    start as start_handler,
)
from app.core.config import settings

logger = structlog.get_logger(__name__)


def create_bot() -> Bot:
    if not settings.telegram_bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set")
    return Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher()
    dp.include_router(start_handler.router)
    dp.include_router(help_handler.router)
    dp.include_router(menu_handler.router)
    dp.include_router(admin_handler.router)
    return dp


async def run_bot() -> None:
    admin_handler.init_admin_ids()
    bot = create_bot()
    dp = create_dispatcher()
    logger.info("🤖 Starting Telegram bot", username=settings.telegram_bot_username)
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("👋 Bot stopped")


def main() -> None:
    from app.core.logging import setup_logging

    setup_logging()
    asyncio.run(run_bot())


if __name__ == "__main__":
    main()
