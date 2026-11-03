"""/panel command — admin payment approval."""

import asyncio
from pathlib import Path

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from app.bot.keyboards.admin_keyboard import (
    admin_main_keyboard,
    payment_review_keyboard,
)
from app.core.config import settings
from app.services.payment_bot_service import (
    approve_payment,
    get_all_payments_stats,
    get_pending_payments,
    reject_payment,
)

router = Router(name="admin")

ADMIN_IDS: set[int] = set()


def _is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def init_admin_ids() -> None:
    """Load admin IDs from settings."""
    ADMIN_IDS.clear()
    for admin_id in settings.admin_ids_list:
        ADMIN_IDS.add(admin_id)


# ============================================================
# /panel command
# ============================================================


@router.message(Command("panel"))
async def cmd_panel(message: Message) -> None:
    if message.from_user is None or not _is_admin(message.from_user.id):
        await message.answer("⛔ You are not authorized to access the admin panel.")
        return

    await message.answer(
        "🛠 <b>Admin Panel</b>\n\nChoose an action below:",
        reply_markup=admin_main_keyboard(),
    )


# ============================================================
# Back to panel
# ============================================================


@router.callback_query(F.data == "admin:back")
async def cb_back(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("Unauthorized", show_alert=True)
        return

    await callback.message.edit_text(
        "🛠 <b>Admin Panel</b>\n\nChoose an action below:",
        reply_markup=admin_main_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "admin:close")
async def cb_close(callback: CallbackQuery) -> None:
    await callback.message.delete()
    await callback.answer("Panel closed")


# ============================================================
# Pending payments
# ============================================================


@router.callback_query(F.data == "admin:pending")
async def cb_pending(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("Unauthorized", show_alert=True)
        return

    payments = await get_pending_payments(limit=5)

    if not payments:
        await callback.message.edit_text(
            "✅ <b>No pending payments right now.</b>\n\nAll payments have been reviewed.",
            reply_markup=admin_main_keyboard(),
        )
        await callback.answer()
        return

    # Update to a header message
    await callback.message.edit_text(
        f"💰 <b>Pending Payments ({len(payments)})</b>\n\nReview each payment below:",
        reply_markup=admin_main_keyboard(),
    )

    for p in payments:
        text = (
            f"💸 <b>Payment #{p.id}</b>\n\n"
            f"👤 User: <code>{p.telegram_id}</code>\n"
            f"📦 Package: <b>{p.package_id}</b>\n"
            f"💰 Amount: <b>{p.amount_som:,} so'm</b>\n"
            f"🪙 Coins: <b>{p.coins}</b>\n"
            f"⏰ Submitted: {p.created_at:%Y-%m-%d %H:%M}"
        )

        receipt_file = Path("." + p.receipt_url)
        is_image = p.receipt_url.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))

        exists = await asyncio.to_thread(receipt_file.exists)

        if exists and is_image:
            try:
                photo_bytes = await asyncio.to_thread(receipt_file.read_bytes)
                await callback.message.answer_photo(
                    photo=BufferedInputFile(photo_bytes, filename=receipt_file.name),
                    caption=text,
                    reply_markup=payment_review_keyboard(p.id),
                )
            except Exception:
                await callback.message.answer(
                    f"{text}\n\n⚠️ <i>Could not load receipt image.</i>",
                    reply_markup=payment_review_keyboard(p.id),
                )
        else:
            await callback.message.answer(
                f"{text}\n\n📎 Receipt: <code>{p.receipt_url}</code>",
                reply_markup=payment_review_keyboard(p.id),
            )

    await callback.answer()


# ============================================================
# Stats
# ============================================================


@router.callback_query(F.data == "admin:stats")
async def cb_stats(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("Unauthorized", show_alert=True)
        return

    stats = await get_all_payments_stats()

    text = (
        "📊 <b>Admin Stats</b>\n\n"
        f"👥 Total users: <b>{stats['total_users']:,}</b>\n"
        f"💰 Pending payments: <b>{stats['pending_payments']:,}</b>\n"
        f"✅ Approved payments: <b>{stats['approved_payments']:,}</b>\n"
        f"❌ Rejected payments: <b>{stats['rejected_payments']:,}</b>\n"
        f"🪙 Total coins issued: <b>{stats['total_coins_issued']:,}</b>\n"
    )

    await callback.message.edit_text(text, reply_markup=admin_main_keyboard())
    await callback.answer()


# ============================================================
# Approve / Reject payment
# ============================================================


@router.callback_query(F.data.startswith("pay:approve:"))
async def cb_approve(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("Unauthorized", show_alert=True)
        return

    request_id = int(callback.data.split(":")[2])
    pr = await approve_payment(request_id, callback.from_user.id)

    if pr is None:
        await callback.answer("Already reviewed or not found.", show_alert=True)
        return

    if callback.message.caption:
        await callback.message.edit_caption(
            caption=(
                f"✅ <b>Approved</b>\n\n"
                f"Payment #{pr.id}\n"
                f"User: <code>{pr.telegram_id}</code>\n"
                f"+{pr.coins} coins credited to balance."
            ),
        )
    else:
        await callback.message.edit_text(
            f"✅ <b>Approved</b>\n\n"
            f"Payment #{pr.id}\n"
            f"User: <code>{pr.telegram_id}</code>\n"
            f"+{pr.coins} coins credited to balance.",
        )

    await callback.answer("✅ Approved!")


@router.callback_query(F.data.startswith("pay:reject:"))
async def cb_reject(callback: CallbackQuery) -> None:
    if not _is_admin(callback.from_user.id):
        await callback.answer("Unauthorized", show_alert=True)
        return

    request_id = int(callback.data.split(":")[2])
    pr = await reject_payment(request_id, callback.from_user.id, "Rejected by admin")

    if pr is None:
        await callback.answer("Already reviewed or not found.", show_alert=True)
        return

    if callback.message.caption:
        await callback.message.edit_caption(
            caption=(
                f"❌ <b>Rejected</b>\n\nPayment #{pr.id}\nUser: <code>{pr.telegram_id}</code>"
            ),
        )
    else:
        await callback.message.edit_text(
            f"❌ <b>Rejected</b>\n\nPayment #{pr.id}\nUser: <code>{pr.telegram_id}</code>",
        )

    await callback.answer("❌ Rejected")
