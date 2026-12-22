"""
Admin-side queries and mutations used by the bot's /panel.

Each public coroutine is a self-contained unit of work (own session + commit),
because the bot has no request-scoped session. Balance changes lock the user
row (SELECT ... FOR UPDATE) so concurrent admin actions and app spending can't
lose updates.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta, timezone

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import raiseload

from app.core.constants import TransactionReason
from app.db.session import AsyncSessionLocal
from app.models.payment import PaymentRequest
from app.models.promo import PromoCode
from app.models.referral import Referral, ReferralStatus
from app.models.transaction import CoinTransaction
from app.models.university import University
from app.models.user import User
from app.services.premium import PLAN_PREMIUM, PLAN_VIP

# Uzbekistan time (UTC+5, no DST) — "today" in stats means the local day.
LOCAL_TZ = timezone(timedelta(hours=5))

# Don't write last_active_at more often than this per user.
ACTIVITY_WRITE_INTERVAL = timedelta(minutes=5)


# The bot never reads these collections; skip User's eager "selectin" loads.
# Touching one raises instead of silently returning an empty list.
NO_RELATIONS = (raiseload(User.transactions), raiseload(User.leads))


def local_day_start(now: datetime | None = None) -> datetime:
    now = (now or datetime.now(UTC)).astimezone(LOCAL_TZ)
    return datetime.combine(now.date(), time.min, tzinfo=LOCAL_TZ)


# ---------------------------------------------------------------- statistics


@dataclass(frozen=True)
class Stats:
    total_users: int
    new_today: int
    active_today: int
    active_week: int
    banned_users: int
    coins_issued: int
    coins_in_wallets: int
    pending_payments: int
    approved_payments: int
    revenue_som: int
    referrals_completed: int
    active_promos: int
    universities: int
    # "How did you find us?": (source, all-time users, joined in the last 7 days),
    # largest first; plus users who haven't answered.
    referral_sources: tuple[tuple[str, int, int], ...] = ()
    source_unanswered: int = 0
    premium_active: int = 0  # UniSpeak Premium, not yet expired
    vip_active: int = 0  # VIP, not yet expired


async def get_stats() -> Stats:
    today = local_day_start()
    week_ago = datetime.now(UTC) - timedelta(days=7)

    async with AsyncSessionLocal() as s:

        async def scalar(stmt) -> int:
            return int((await s.execute(stmt)).scalar_one() or 0)

        user_counts = (
            await s.execute(
                select(
                    func.count(),
                    func.count().filter(User.created_at >= today),
                    func.count().filter(User.last_active_at >= today),
                    func.count().filter(User.last_active_at >= week_ago),
                    func.count().filter(User.is_banned.is_(True)),
                    func.coalesce(func.sum(User.coin_balance), 0),
                    func.count().filter(
                        User.subscription_plan == PLAN_PREMIUM,
                        User.subscription_expires_at > func.now(),
                    ),
                    func.count().filter(
                        User.subscription_plan == PLAN_VIP,
                        User.subscription_expires_at > func.now(),
                    ),
                ).select_from(User)
            )
        ).one()
        pay_counts = (
            await s.execute(
                select(
                    func.count().filter(PaymentRequest.status == "PENDING"),
                    func.count().filter(PaymentRequest.status == "APPROVED"),
                    func.coalesce(
                        func.sum(PaymentRequest.amount_som).filter(
                            PaymentRequest.status == "APPROVED"
                        ),
                        0,
                    ),
                ).select_from(PaymentRequest)
            )
        ).one()

        source_rows = (
            await s.execute(
                select(
                    User.referral_source,
                    func.count(),
                    func.count().filter(User.created_at >= week_ago),
                ).group_by(User.referral_source)
            )
        ).all()
        sources = sorted(
            ((src, int(n), int(week)) for src, n, week in source_rows if src is not None),
            key=lambda r: (-r[1], r[0]),
        )
        unanswered = sum(int(n) for src, n, _ in source_rows if src is None)

        return Stats(
            total_users=int(user_counts[0]),
            new_today=int(user_counts[1]),
            active_today=int(user_counts[2]),
            active_week=int(user_counts[3]),
            banned_users=int(user_counts[4]),
            coins_in_wallets=int(user_counts[5]),
            pending_payments=int(pay_counts[0]),
            approved_payments=int(pay_counts[1]),
            revenue_som=int(pay_counts[2]),
            coins_issued=await scalar(
                select(func.coalesce(func.sum(CoinTransaction.amount), 0)).where(
                    CoinTransaction.amount > 0
                )
            ),
            referrals_completed=await scalar(
                select(func.count())
                .select_from(Referral)
                .where(Referral.status == ReferralStatus.COMPLETED)
            ),
            active_promos=await scalar(
                select(func.count()).select_from(PromoCode).where(PromoCode.is_active.is_(True))
            ),
            universities=await scalar(select(func.count()).select_from(University)),
            referral_sources=tuple(sources),
            source_unanswered=unanswered,
            premium_active=int(user_counts[6]),
            vip_active=int(user_counts[7]),
        )


# ---------------------------------------------------------------- users


@dataclass(frozen=True)
class UserCard:
    user: User
    referrals_invited: int
    referrals_completed: int
    payments_total: int
    payments_approved: int
    coins_earned: int
    coins_spent: int


async def get_user(telegram_id: int) -> User | None:
    async with AsyncSessionLocal() as s:
        return await s.get(User, telegram_id, options=NO_RELATIONS)


async def search_users(query: str, limit: int = 8) -> list[User]:
    """Find users by Telegram ID, @username (exact first) or name fragment."""
    q = query.strip().lstrip("@")
    if not q:
        return []
    async with AsyncSessionLocal() as s:
        if q.isdigit():
            user = await s.get(User, int(q), options=NO_RELATIONS)
            return [user] if user else []
        exact = (
            await s.execute(
                select(User).options(*NO_RELATIONS).where(func.lower(User.username) == q.lower())
            )
        ).scalar_one_or_none()
        if exact:
            return [exact]
        pattern = f"%{q.replace('%', '').replace('_', '')}%"
        rows = await s.execute(
            select(User)
            .options(*NO_RELATIONS)
            .where(or_(User.username.ilike(pattern), User.full_name.ilike(pattern)))
            .order_by(User.created_at.desc())
            .limit(limit)
        )
        return list(rows.scalars().all())


async def recent_users(limit: int = 8) -> list[User]:
    async with AsyncSessionLocal() as s:
        rows = await s.execute(
            select(User).options(*NO_RELATIONS).order_by(User.created_at.desc()).limit(limit)
        )
        return list(rows.scalars().all())


async def get_user_card(telegram_id: int) -> UserCard | None:
    async with AsyncSessionLocal() as s:
        user = await s.get(User, telegram_id, options=NO_RELATIONS)
        if user is None:
            return None
        ref = (
            await s.execute(
                select(
                    func.count(),
                    func.count().filter(Referral.status == ReferralStatus.COMPLETED),
                ).where(Referral.inviter_id == telegram_id)
            )
        ).one()
        pay = (
            await s.execute(
                select(
                    func.count(),
                    func.count().filter(PaymentRequest.status == "APPROVED"),
                ).where(PaymentRequest.telegram_id == telegram_id)
            )
        ).one()
        tx = (
            await s.execute(
                select(
                    func.coalesce(
                        func.sum(CoinTransaction.amount).filter(CoinTransaction.amount > 0), 0
                    ),
                    func.coalesce(
                        func.sum(CoinTransaction.amount).filter(CoinTransaction.amount < 0), 0
                    ),
                ).where(CoinTransaction.telegram_id == telegram_id)
            )
        ).one()
        return UserCard(
            user=user,
            referrals_invited=int(ref[0]),
            referrals_completed=int(ref[1]),
            payments_total=int(pay[0]),
            payments_approved=int(pay[1]),
            coins_earned=int(tx[0]),
            coins_spent=abs(int(tx[1])),
        )


class CoinAdjustError(Exception):
    pass


async def adjust_coins(telegram_id: int, amount: int, admin_id: int) -> int:
    """Add (amount > 0) or remove (amount < 0) coins. Returns the new balance."""
    if amount == 0:
        raise CoinAdjustError("Amount must not be zero.")
    async with AsyncSessionLocal() as s:
        user = (
            await s.execute(
                select(User)
                .options(*NO_RELATIONS)
                .where(User.telegram_id == telegram_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if user is None:
            raise CoinAdjustError("User not found.")
        if user.coin_balance + amount < 0:
            raise CoinAdjustError(f"Balance is only {user.coin_balance} coins.")
        user.coin_balance += amount
        s.add(
            CoinTransaction(
                telegram_id=telegram_id,
                amount=amount,
                reason=(
                    TransactionReason.ADMIN_GRANT if amount > 0 else TransactionReason.ADMIN_DEDUCT
                ).value,
                external_id=f"admin_{admin_id}",
            )
        )
        await s.commit()
        return user.coin_balance


async def set_banned(telegram_id: int, banned: bool) -> bool:
    """Returns False if the user doesn't exist."""
    async with AsyncSessionLocal() as s:
        result = await s.execute(
            update(User).where(User.telegram_id == telegram_id).values(is_banned=banned)
        )
        await s.commit()
        return result.rowcount > 0


# ---------------------------------------------------------------- bot-side tracking


async def register_bot_user(
    telegram_id: int,
    username: str | None,
    full_name: str | None,
    language_code: str | None,
) -> tuple[User, bool]:
    """
    Create the user on first contact with the bot; refresh their username.

    Returns (user, created). Talking to the bot also means it isn't blocked.
    """
    async with AsyncSessionLocal() as s:
        user = await s.get(User, telegram_id, options=NO_RELATIONS)
        now = datetime.now(UTC)
        created = user is None
        if user is None:
            user = User(
                telegram_id=telegram_id,
                username=username,
                full_name=full_name,
                language_code=language_code,
                coin_balance=0,
                streak_count=0,
                rating_average=0.0,
                rating_count=0,
                last_active_at=now,
            )
            s.add(user)
        else:
            if username != user.username:
                user.username = username
            user.last_active_at = now
            user.bot_blocked_at = None
        await s.commit()
        return user, created


async def touch_activity(telegram_id: int) -> None:
    """Record activity, at most once per ACTIVITY_WRITE_INTERVAL (no-op for unknown users)."""
    now = datetime.now(UTC)
    async with AsyncSessionLocal() as s:
        await s.execute(
            update(User)
            .where(
                User.telegram_id == telegram_id,
                or_(
                    User.last_active_at.is_(None),
                    User.last_active_at < now - ACTIVITY_WRITE_INTERVAL,
                ),
            )
            .values(last_active_at=now)
        )
        await s.commit()


async def broadcast_recipients() -> list[int]:
    async with AsyncSessionLocal() as s:
        rows = await s.execute(
            select(User.telegram_id).where(User.is_banned.is_(False)).order_by(User.created_at)
        )
        return list(rows.scalars().all())
