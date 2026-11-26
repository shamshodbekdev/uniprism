"""
UniSpeak Premium: unlimited UniSpeak sessions for PREMIUM_DAYS per payment.

Bought through the normal receipt flow (package PREMIUM_PACKAGE). Approving
the payment calls `extend_premium`, which adds PREMIUM_DAYS to whatever is
left of an active subscription, so paying early never loses days.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import PREMIUM_DAYS, PREMIUM_PACKAGE
from app.models.user import User

PLAN_FREE = "free"
PLAN_PREMIUM = "premium"


def _now(now: datetime | None) -> datetime:
    return now or datetime.now(UTC)


def is_active(plan: str | None, expires_at: datetime | None, now: datetime | None = None) -> bool:
    return plan == PLAN_PREMIUM and expires_at is not None and expires_at > _now(now)


def is_premium(user: User, now: datetime | None = None) -> bool:
    return is_active(user.subscription_plan, user.subscription_expires_at, now)


def extend_premium(user: User, now: datetime | None = None) -> datetime:
    """Activate or prolong Premium by PREMIUM_DAYS. Returns the new expiry."""
    now = _now(now)
    current = user.subscription_expires_at
    start = current if current is not None and is_premium(user, now) else now
    user.subscription_plan = PLAN_PREMIUM
    user.subscription_expires_at = start + timedelta(days=PREMIUM_DAYS)
    return user.subscription_expires_at


async def user_is_premium(db: AsyncSession, telegram_id: int, now: datetime | None = None) -> bool:
    row = (
        await db.execute(
            select(User.subscription_plan, User.subscription_expires_at).where(
                User.telegram_id == telegram_id
            )
        )
    ).first()
    return row is not None and is_active(row[0], row[1], now)


def is_premium_package(package_id: str | None) -> bool:
    return package_id == PREMIUM_PACKAGE


def package_label(package_id: str | None, coins: int) -> str:
    """What a payment buys, for admin and user messages."""
    if is_premium_package(package_id):
        return f"⭐ UniSpeak Premium · {PREMIUM_DAYS} days"
    return f"{coins} coins"
