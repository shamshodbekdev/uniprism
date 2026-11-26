"""Repository for PaymentRequest."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payment import PaymentRequest


class PaymentRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self, telegram_id: int, package_id: str, amount_som: int, coins: int, receipt_url: str
    ) -> PaymentRequest:
        pr = PaymentRequest(
            telegram_id=telegram_id,
            package_id=package_id,
            amount_som=amount_som,
            coins=coins,
            receipt_url=receipt_url,
            status="PENDING",
        )
        self.db.add(pr)
        await self.db.flush()
        return pr

    async def get_by_id(self, request_id: int) -> PaymentRequest | None:
        stmt = select(PaymentRequest).where(PaymentRequest.id == request_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def list_by_user(
        self, telegram_id: int, limit: int = 20, offset: int = 0
    ) -> tuple[list[PaymentRequest], int]:
        stmt = (
            select(PaymentRequest)
            .where(PaymentRequest.telegram_id == telegram_id)
            .order_by(PaymentRequest.created_at.desc())
        )
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one()
        items = list((await self.db.execute(stmt.limit(limit).offset(offset))).scalars().all())
        return items, total

    async def list_all(
        self, status: str | None = None, limit: int = 50, offset: int = 0
    ) -> tuple[list[PaymentRequest], int]:
        stmt = select(PaymentRequest).order_by(PaymentRequest.created_at.desc())
        if status:
            stmt = stmt.where(PaymentRequest.status == status)
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one()
        items = list((await self.db.execute(stmt.limit(limit).offset(offset))).scalars().all())
        return items, total

    async def update_status(
        self, pr: PaymentRequest, status: str, admin_note: str | None, reviewed_by: int | None
    ) -> PaymentRequest:
        from datetime import UTC, datetime

        pr.status = status
        pr.admin_note = admin_note
        pr.reviewed_by = reviewed_by
        # reviewed_at is TIMESTAMP WITHOUT TIME ZONE (UTC); asyncpg rejects aware values.
        pr.reviewed_at = datetime.now(UTC).replace(tzinfo=None)
        await self.db.flush()
        await self.db.refresh(pr)  # onupdate updated_at would lazy-load later (async error)
        return pr
