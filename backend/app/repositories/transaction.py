"""
Transaction repository — data access for CoinTransaction.
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.transaction import CoinTransaction


class TransactionRepository:
    """Coin transaction audit trail."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        telegram_id: int,
        amount: int,
        reason: str,
        external_id: str | None = None,
    ) -> CoinTransaction:
        tx = CoinTransaction(
            telegram_id=telegram_id,
            amount=amount,
            reason=reason,
            external_id=external_id,
        )
        self.db.add(tx)
        await self.db.flush()
        return tx

    async def list_by_user(
        self,
        telegram_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> list[CoinTransaction]:
        stmt = (
            select(CoinTransaction)
            .where(CoinTransaction.telegram_id == telegram_id)
            .order_by(CoinTransaction.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def count_by_user(self, telegram_id: int) -> int:
        stmt = (
            select(func.count())
            .select_from(CoinTransaction)
            .where(CoinTransaction.telegram_id == telegram_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one()

    async def total_earned(self, telegram_id: int) -> int:
        stmt = select(func.coalesce(func.sum(CoinTransaction.amount), 0)).where(
            CoinTransaction.telegram_id == telegram_id,
            CoinTransaction.amount > 0,
        )
        result = await self.db.execute(stmt)
        return int(result.scalar_one())

    async def total_spent(self, telegram_id: int) -> int:
        stmt = select(func.coalesce(func.sum(CoinTransaction.amount), 0)).where(
            CoinTransaction.telegram_id == telegram_id,
            CoinTransaction.amount < 0,
        )
        result = await self.db.execute(stmt)
        return abs(int(result.scalar_one()))
