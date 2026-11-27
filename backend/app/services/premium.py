"""
Paid plans: Free, UniSpeak Premium and VIP.

- Free: DAILY_SESSION_LIMIT UniSpeak sessions a day.
- Premium (PREMIUM_PACKAGE): unlimited sessions and priority scoring.
- VIP (VIP_PACKAGE): everything in Premium plus the VIP features (Personal
  Mentor, exclusive materials, 1-on-1 support, early access).

Bought through the normal receipt flow; approving the payment calls
`extend_plan`. Each payment adds PLAN_DAYS. Days left on an active plan are
never lost: on an upgrade or downgrade they convert at the price ratio, so a
VIP bought with 20 Premium days left gets 30 + 20 x 40/75 = 40 VIP days.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    LEGACY_PREMIUM_PACKAGE,
    PLAN_DAYS,
    PREMIUM_PACKAGE,
    PREMIUM_PRICE_SOM,
    VIP_PACKAGE,
    VIP_PRICE_SOM,
)
from app.models.user import User

PLAN_FREE = "free"
PLAN_PREMIUM = "premium"
PLAN_VIP = "vip"
PAID_PLANS = (PLAN_PREMIUM, PLAN_VIP)
PLANS = (PLAN_FREE, *PAID_PLANS)

PLAN_PRICES = {PLAN_PREMIUM: PREMIUM_PRICE_SOM, PLAN_VIP: VIP_PRICE_SOM}
PLAN_LABELS = {PLAN_FREE: "Free", PLAN_PREMIUM: "⭐ Premium", PLAN_VIP: "👑 VIP"}
# Receipt package -> plan it buys.
PLAN_PACKAGES = {
    PREMIUM_PACKAGE: PLAN_PREMIUM,
    VIP_PACKAGE: PLAN_VIP,
    LEGACY_PREMIUM_PACKAGE: PLAN_PREMIUM,
}
PACKAGE_FOR_PLAN = {PLAN_PREMIUM: PREMIUM_PACKAGE, PLAN_VIP: VIP_PACKAGE}


def _now(now: datetime | None) -> datetime:
    return now or datetime.now(UTC)


def active_plan(plan: str | None, expires_at: datetime | None, now: datetime | None = None) -> str:
    """The plan in force right now: "premium"/"vip" while paid up, else "free"."""
    if plan in PAID_PLANS and expires_at is not None and expires_at > _now(now):
        return plan
    return PLAN_FREE


def is_active(plan: str | None, expires_at: datetime | None, now: datetime | None = None) -> bool:
    """Any paid plan (Premium or VIP) is active: unlimited sessions, priority AI."""
    return active_plan(plan, expires_at, now) != PLAN_FREE


def user_plan(user: User, now: datetime | None = None) -> str:
    return active_plan(user.subscription_plan, user.subscription_expires_at, now)


def is_premium(user: User, now: datetime | None = None) -> bool:
    """Premium benefits (VIP includes them)."""
    return user_plan(user, now) != PLAN_FREE


def is_vip(user: User, now: datetime | None = None) -> bool:
    return user_plan(user, now) == PLAN_VIP


def extend_plan(user: User, plan: str, now: datetime | None = None) -> datetime:
    """Apply one paid period of `plan`. Returns the new expiry.

    Same plan: PLAN_DAYS are added to what is left. Different plan: the user
    ends up on the higher tier, and days left of the old plan (or the bought
    period, on a downgrade) convert at the price ratio.
    """
    if plan not in PAID_PLANS:
        raise ValueError(f"not a paid plan: {plan!r}")
    now = _now(now)
    current = user_plan(user, now)
    left = (user.subscription_expires_at - now) if current != PLAN_FREE else timedelta(0)
    bought = timedelta(days=PLAN_DAYS)
    if current in (PLAN_FREE, plan):
        new_plan, length = plan, left + bought
    elif plan == PLAN_VIP:  # upgrade: Premium days left become VIP days
        new_plan, length = PLAN_VIP, bought + left * PLAN_PRICES[current] / PLAN_PRICES[plan]
    else:  # Premium bought while VIP is active: stays VIP, gets the value in VIP days
        new_plan, length = current, left + bought * PLAN_PRICES[plan] / PLAN_PRICES[current]
    user.subscription_plan = new_plan
    user.subscription_expires_at = now + length
    return user.subscription_expires_at


def extend_premium(user: User, now: datetime | None = None) -> datetime:
    return extend_plan(user, PLAN_PREMIUM, now)


async def plan_of(db: AsyncSession, telegram_id: int, now: datetime | None = None) -> str:
    row = (
        await db.execute(
            select(User.subscription_plan, User.subscription_expires_at).where(
                User.telegram_id == telegram_id
            )
        )
    ).first()
    return PLAN_FREE if row is None else active_plan(row[0], row[1], now)


async def user_is_premium(db: AsyncSession, telegram_id: int, now: datetime | None = None) -> bool:
    """Premium benefits: any active paid plan."""
    return await plan_of(db, telegram_id, now) != PLAN_FREE


def plan_for_package(package_id: str | None) -> str | None:
    """The plan a receipt package buys, or None for coin packages."""
    return PLAN_PACKAGES.get(package_id or "")


def is_premium_package(package_id: str | None) -> bool:
    """A plan package (Premium or VIP), as opposed to coins."""
    return plan_for_package(package_id) is not None


def package_label(package_id: str | None, coins: int) -> str:
    """What a payment buys, for admin and user messages."""
    plan = plan_for_package(package_id)
    if plan == PLAN_VIP:
        return f"👑 UniSpeak VIP · {PLAN_DAYS} days"
    if plan == PLAN_PREMIUM:
        return f"⭐ UniSpeak Premium · {PLAN_DAYS} days"
    return f"{coins} coins"
