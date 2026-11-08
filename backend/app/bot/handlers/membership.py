"""
my_chat_member — Telegram tells the bot right away when a user blocks it
(status "kicked") or unblocks / restarts it (status "member").
"""

import structlog
from aiogram import Router
from aiogram.enums import ChatMemberStatus, ChatType
from aiogram.types import ChatMemberUpdated

from app.services import user_alerts

logger = structlog.get_logger(__name__)

router = Router(name="membership")


@router.my_chat_member()
async def on_my_chat_member(event: ChatMemberUpdated) -> None:
    if event.chat.type != ChatType.PRIVATE or event.from_user.is_bot:
        return
    status = event.new_chat_member.status
    if status == ChatMemberStatus.KICKED:
        await user_alerts.mark_bot_blocked(event.from_user.id)
    elif status == ChatMemberStatus.MEMBER:
        await user_alerts.mark_bot_unblocked(event.from_user.id)
