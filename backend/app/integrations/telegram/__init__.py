"""Thin Telegram Bot API client used outside the aiogram bot process."""

from app.integrations.telegram.client import is_channel_member, send_file, send_message

__all__ = ["is_channel_member", "send_file", "send_message"]
