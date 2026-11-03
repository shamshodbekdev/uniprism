"""Admin panel inline keyboards with color styling."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def admin_main_keyboard() -> InlineKeyboardMarkup:
    """Admin panel main menu — color-coded."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="💰 Pending Payments",
                    callback_data="admin:pending",
                    style="primary",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="📊 Stats",
                    callback_data="admin:stats",
                    style="primary",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="✖️ Close Panel",
                    callback_data="admin:close",
                    style="danger",
                ),
            ],
        ]
    )


def payment_review_keyboard(request_id: int) -> InlineKeyboardMarkup:
    """Review a specific payment: approve or reject."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Approve",
                    callback_data=f"pay:approve:{request_id}",
                    style="success",
                ),
                InlineKeyboardButton(
                    text="❌ Reject",
                    callback_data=f"pay:reject:{request_id}",
                    style="danger",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Back to Panel",
                    callback_data="admin:back",
                    style="primary",
                ),
            ],
        ]
    )
