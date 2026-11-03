"""
Lead repository — data access for B2B leads.
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.lead import Lead


class LeadRepository:
    """B2B lead operations."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        telegram_id: int,
        interest_type: str,
        full_name: str | None = None,
        phone: str | None = None,
        source: str | None = None,
    ) -> Lead:
        lead = Lead(
            telegram_id=telegram_id,
            full_name=full_name,
            phone=phone,
            interest_type=interest_type,
            status="NEW",
            source=source,
        )
        self.db.add(lead)
        await self.db.flush()
        return lead

    async def list_by_user(self, telegram_id: int) -> list[Lead]:
        stmt = select(Lead).where(Lead.telegram_id == telegram_id).order_by(Lead.created_at.desc())
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def count_by_user(self, telegram_id: int) -> int:
        stmt = select(func.count()).select_from(Lead).where(Lead.telegram_id == telegram_id)
        result = await self.db.execute(stmt)
        return int(result.scalar_one())
