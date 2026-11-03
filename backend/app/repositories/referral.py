"""
Referral repository — data access for the referral system.
"""

from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import TransactionReason
from app.models.referral import Referral, ReferralStatus
from app.models.transaction import CoinTransaction
from app.models.user import User


class ReferralRepository:
    """All DB operations for the referral system."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ---------- Users ----------

    async def get_user(self, telegram_id: int) -> User | None:
        stmt = select(User).where(User.telegram_id == telegram_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    # ---------- Reads ----------

    async def get_by_invitee(self, invitee_id: int) -> Referral | None:
        stmt = select(Referral).where(Referral.invitee_id == invitee_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def has_pending_as_invitee(self, invitee_id: int) -> bool:
        stmt = select(
            select(Referral.id)
            .where(Referral.invitee_id == invitee_id)
            .where(Referral.status == ReferralStatus.PENDING)
            .exists()
        )
        result = await self.db.execute(stmt)
        return bool(result.scalar_one())

    async def list_for_inviter(self, inviter_id: int) -> list[tuple[Referral, User]]:
        """Every referral by `inviter_id`, newest first, with the invitee's profile."""
        stmt = (
            select(Referral, User)
            .join(User, User.telegram_id == Referral.invitee_id)
            .where(Referral.inviter_id == inviter_id)
            .order_by(Referral.created_at.desc(), Referral.id.desc())
        )
        result = await self.db.execute(stmt)
        return [(ref, user) for ref, user in result.all()]

    async def count_rewarded_since(self, inviter_id: int, since: datetime) -> int:
        stmt = (
            select(func.count())
            .select_from(Referral)
            .where(Referral.inviter_id == inviter_id)
            .where(Referral.status == ReferralStatus.COMPLETED)
            .where(Referral.reward_amount > 0)
            .where(Referral.completed_at >= since)
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one())

    async def count_rewarded_last_24h(self, inviter_id: int) -> int:
        return await self.count_rewarded_since(inviter_id, datetime.now(UTC) - timedelta(hours=24))

    # ---------- Writes ----------

    async def create_pending(
        self, inviter_id: int, invitee_id: int, source: str
    ) -> Referral | None:
        """
        Insert a pending referral. Returns None if the invitee was already
        referred (unique violation), which makes concurrent applies safe.
        """
        stmt = (
            pg_insert(Referral)
            .values(
                inviter_id=inviter_id,
                invitee_id=invitee_id,
                status=ReferralStatus.PENDING,
                reward_amount=0,
                source=source,
            )
            .on_conflict_do_nothing(index_elements=[Referral.invitee_id])
            .returning(Referral.id)
        )
        result = await self.db.execute(stmt)
        new_id = result.scalar_one_or_none()
        if new_id is None:
            return None
        return await self.db.get(Referral, new_id)

    async def claim_completion(self, referral_id: int, reward: int) -> bool:
        """
        Atomically flip pending → completed. Only one caller can win, so the
        reward is never paid twice even if several triggers race.
        """
        stmt = (
            update(Referral)
            .where(Referral.id == referral_id)
            .where(Referral.status == ReferralStatus.PENDING)
            .values(
                status=ReferralStatus.COMPLETED,
                reward_amount=reward,
                completed_at=func.now(),
            )
            .returning(Referral.id)
            .execution_options(synchronize_session="fetch")
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def was_rewarded_before(self, invitee_id: int) -> bool:
        """True if any inviter was ever paid for this invitee (survives account deletion)."""
        stmt = (
            select(CoinTransaction.id)
            .where(
                CoinTransaction.reason == TransactionReason.REFERRAL.value,
                CoinTransaction.external_id == f"ref_{invitee_id}",
            )
            .limit(1)
        )
        return (await self.db.execute(stmt)).first() is not None

    async def credit_inviter(self, inviter_id: int, invitee_id: int, reward: int) -> None:
        """Atomic balance increment + audit-trail transaction."""
        await self.db.execute(
            update(User)
            .where(User.telegram_id == inviter_id)
            .values(coin_balance=User.coin_balance + reward)
            .execution_options(synchronize_session="fetch")
        )
        self.db.add(
            CoinTransaction(
                telegram_id=inviter_id,
                amount=reward,
                reason=TransactionReason.REFERRAL.value,
                external_id=f"ref_{invitee_id}",
            )
        )
        await self.db.flush()
