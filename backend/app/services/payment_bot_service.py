"""Bot-side helpers for manual payment approval."""

from datetime import UTC, datetime

from sqlalchemy import func, select

from app.db.session import AsyncSessionLocal
from app.models.payment import PaymentRequest
from app.models.user import User
from app.repositories.transaction import TransactionRepository


async def get_pending_payments(limit: int = 5) -> list[PaymentRequest]:
    """Get pending payments, oldest first."""
    async with AsyncSessionLocal() as session:
        stmt = (
            select(PaymentRequest)
            .where(PaymentRequest.status == "PENDING")
            .order_by(PaymentRequest.created_at.asc())
            .limit(limit)
        )
        result = await session.execute(stmt)
        return list(result.scalars().all())


async def get_payment_by_id(request_id: int) -> PaymentRequest | None:
    async with AsyncSessionLocal() as session:
        stmt = select(PaymentRequest).where(PaymentRequest.id == request_id)
        return (await session.execute(stmt)).scalar_one_or_none()


async def approve_payment(request_id: int, admin_id: int) -> PaymentRequest | None:
    """Approve payment and credit user's coins."""
    async with AsyncSessionLocal() as session:
        stmt = select(PaymentRequest).where(PaymentRequest.id == request_id)
        pr = (await session.execute(stmt)).scalar_one_or_none()
        if pr is None or pr.status != "PENDING":
            return None

        pr.status = "APPROVED"
        pr.reviewed_by = admin_id
        pr.reviewed_at = datetime.now(UTC).replace(tzinfo=None)

        user_stmt = select(User).where(User.telegram_id == pr.telegram_id)
        user = (await session.execute(user_stmt)).scalar_one_or_none()
        if user:
            user.coin_balance += pr.coins
            tx_repo = TransactionRepository(session)
            await tx_repo.create(
                telegram_id=pr.telegram_id,
                amount=pr.coins,
                reason=f"PURCHASE_{pr.coins}",
                external_id=f"payment_{pr.id}",
            )

        await session.commit()
        await session.refresh(pr)
        return pr


async def reject_payment(request_id: int, admin_id: int, note: str) -> PaymentRequest | None:
    async with AsyncSessionLocal() as session:
        stmt = select(PaymentRequest).where(PaymentRequest.id == request_id)
        pr = (await session.execute(stmt)).scalar_one_or_none()
        if pr is None or pr.status != "PENDING":
            return None

        pr.status = "REJECTED"
        pr.admin_note = note
        pr.reviewed_by = admin_id
        pr.reviewed_at = datetime.now(UTC).replace(tzinfo=None)
        await session.commit()
        await session.refresh(pr)
        return pr


async def get_all_payments_stats() -> dict:
    """Get admin dashboard stats."""
    async with AsyncSessionLocal() as session:
        total_users = (await session.execute(select(func.count()).select_from(User))).scalar_one()

        pending = (
            await session.execute(
                select(func.count())
                .select_from(PaymentRequest)
                .where(PaymentRequest.status == "PENDING")
            )
        ).scalar_one()

        approved = (
            await session.execute(
                select(func.count())
                .select_from(PaymentRequest)
                .where(PaymentRequest.status == "APPROVED")
            )
        ).scalar_one()

        rejected = (
            await session.execute(
                select(func.count())
                .select_from(PaymentRequest)
                .where(PaymentRequest.status == "REJECTED")
            )
        ).scalar_one()

        total_coins = (
            await session.execute(
                select(func.coalesce(func.sum(PaymentRequest.coins), 0)).where(
                    PaymentRequest.status == "APPROVED"
                )
            )
        ).scalar_one()

        return {
            "total_users": total_users,
            "pending_payments": pending,
            "approved_payments": approved,
            "rejected_payments": rejected,
            "total_coins_issued": int(total_coins),
        }
