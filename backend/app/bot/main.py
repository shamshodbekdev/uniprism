"""Bot entrypoint — build Bot + Dispatcher and run long polling."""

import asyncio

import structlog
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.base import BaseStorage
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.types import BotCommand, BotCommandScopeChat, BotCommandScopeDefault

from app.bot.handlers import admin, commands, membership, start
from app.bot.middlewares import AccessMiddleware
from app.bot.version import BOT_VERSION
from app.core.config import settings

logger = structlog.get_logger(__name__)

FSM_TTL_SECONDS = 24 * 3600

USER_COMMANDS = [
    BotCommand(command="start", description="Main menu"),
    BotCommand(command="profile", description="My profile"),
    BotCommand(command="wallet", description="Coins & top-ups"),
    BotCommand(command="premium", description="UniSpeak Premium"),
    BotCommand(command="invite", description="Invite friends, earn coins"),
    BotCommand(command="live_chat", description="Study Together on video"),
    BotCommand(command="redeem", description="Redeem a promo code"),
    BotCommand(command="help", description="Help"),
]
ADMIN_COMMANDS = [BotCommand(command="panel", description="Admin panel"), *USER_COMMANDS]


def create_bot() -> Bot:
    if not settings.telegram_bot_token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set")
    return Bot(
        token=settings.telegram_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_storage() -> BaseStorage:
    """Redis keeps half-finished admin flows alive across bot restarts."""
    try:
        return RedisStorage.from_url(
            settings.redis_dsn, state_ttl=FSM_TTL_SECONDS, data_ttl=FSM_TTL_SECONDS
        )
    except Exception as exc:  # pragma: no cover - misconfigured Redis URL
        logger.warning("fsm_redis_unavailable_using_memory", error=str(exc))
        return MemoryStorage()


def create_dispatcher(storage: BaseStorage | None = None) -> Dispatcher:
    dp = Dispatcher(storage=storage or MemoryStorage())
    access = AccessMiddleware()
    dp.message.outer_middleware(access)
    dp.callback_query.outer_middleware(access)
    # Order matters: admin (filtered to ADMIN_IDS, owns FSM steps) → /start →
    # user commands, whose last handlers are the catch-all fallbacks.
    dp.include_router(membership.router)  # my_chat_member only
    dp.include_router(admin.router)
    dp.include_router(start.router)
    dp.include_router(commands.router)
    return dp


async def set_commands(bot: Bot) -> None:
    await bot.set_my_commands(USER_COMMANDS, scope=BotCommandScopeDefault())
    for admin_id in settings.admin_ids_list:
        try:
            await bot.set_my_commands(ADMIN_COMMANDS, scope=BotCommandScopeChat(chat_id=admin_id))
        except Exception as exc:  # admin hasn't opened the bot yet
            logger.warning("admin_commands_not_set", admin_id=admin_id, error=str(exc))


async def run_bot() -> None:
    from app.db.redis import close_redis, init_redis

    try:
        await init_redis()  # maintenance flag (shared with the API)
    except Exception as exc:
        logger.warning("redis_unavailable", error=str(exc))

    bot = create_bot()
    storage = create_storage()
    dp = create_dispatcher(storage)
    logger.info(
        "bot_starting",
        username=settings.telegram_bot_username,
        version=BOT_VERSION,
        admins=settings.admin_ids_list,
    )
    try:
        await set_commands(bot)
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await storage.close()
        await bot.session.close()
        await close_redis()
        logger.info("bot_stopped")


def main() -> None:
    from app.core.logging import setup_logging

    setup_logging()
    asyncio.run(run_bot())


if __name__ == "__main__":
    main()
