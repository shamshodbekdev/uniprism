"""
Bot-side payment review: list pending requests, approve (credit coins, or
activate UniSpeak Premium for a Premium payment), reject.

Approve/reject lock the payment row (SELECT ... FOR UPDATE), so two admins
tapping at the same moment can never credit the same payment twice — the
second one sees a non-PENDING status and gets `AlreadyReviewedError`.
"""

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import func, select

from app.core.constants import TransactionReason
from app.db.session import AsyncSessionLocal
from app.models.payment import PaymentRequest
from app.models.transaction import CoinTransaction
from app.models.user import User
from app.services.premium import extend_plan, plan_for_package


class AlreadyReviewedError(Exception):
    def __init__(self, payment: PaymentRequest) -> None:
        super().__init__(f"Payment #{payment.id} is already {payment.status}")
        self.payment = payment


@dataclass(frozen=True)
class PendingPage:
    payment: PaymentRequest | None
    user: User | None
    index: int  # 0-based position of `payment` among pending requests
    total: int


async def count_pending() -> int:
    async with AsyncSessionLocal() as s:
        stmt = (
            select(func.count())
            .select_from(PaymentRequest)
            .where(PaymentRequest.status == "PENDING")
        )
        return int((await s.execute(stmt)).scalar_one())


async def get_pending_page(index: int) -> PendingPage:
    """The `index`-th pending payment, oldest first (index is clamped)."""
    from app.services.admin_service import NO_RELATIONS

    async with AsyncSessionLocal() as s:
        total = int(
            (
                await s.execute(
                    select(func.count())
                    .select_from(PaymentRequest)
                    .where(PaymentRequest.status == "PENDING")
                )
            ).scalar_one()
        )
        if total == 0:
            return PendingPage(None, None, 0, 0)
        index = max(0, min(index, total - 1))
        payment = (
            await s.execute(
                select(PaymentRequest)
                .where(PaymentRequest.status == "PENDING")
                .order_by(PaymentRequest.created_at.asc(), PaymentRequest.id.asc())
                .offset(index)
                .limit(1)
            )
        ).scalar_one()
        user = await s.get(User, payment.telegram_id, options=NO_RELATIONS)
        return PendingPage(payment, user, index, total)


async def get_payment(request_id: int) -> PaymentRequest | None:
    async with AsyncSessionLocal() as s:
        return await s.get(PaymentRequest, request_id)


async def _lock_pending(s, request_id: int) -> PaymentRequest | None:
    payment = (
        await s.execute(
            select(PaymentRequest).where(PaymentRequest.id == request_id).with_for_update()
        )
    ).scalar_one_or_none()
    if payment is not None and payment.status != "PENDING":
        raise AlreadyReviewedError(payment)
    return payment


async def approve_payment(request_id: int, admin_id: int) -> PaymentRequest | None:
    """Approve and credit coins / Premium. None if not found; raises AlreadyReviewedError."""
    from app.services.admin_service import NO_RELATIONS

    async with AsyncSessionLocal() as s:
        payment = await _lock_pending(s, request_id)
        if payment is None:
            return None
        user = (
            await s.execute(
                select(User)
                .options(*NO_RELATIONS)
                .where(User.telegram_id == payment.telegram_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        payment.status = "APPROVED"
        payment.reviewed_by = admin_id
        payment.reviewed_at = datetime.now(UTC).replace(tzinfo=None)
        plan = plan_for_package(payment.package_id)
        if user is not None and plan is not None:
            extend_plan(user, plan)
        elif user is not None:
            user.coin_balance += payment.coins
            reason = f"PURCHASE_{payment.coins}"
            if reason not in TransactionReason.__members__:
                reason = "PURCHASE"
            s.add(
                CoinTransaction(
                    telegram_id=payment.telegram_id,
                    amount=payment.coins,
                    reason=reason,
                    external_id=f"payment_{payment.id}",
                )
            )
        await s.commit()
        return payment


async def reject_payment(request_id: int, admin_id: int, reason: str) -> PaymentRequest | None:
    """Reject with a reason. None if not found; raises AlreadyReviewedError."""
    async with AsyncSessionLocal() as s:
        payment = await _lock_pending(s, request_id)
        if payment is None:
            return None
        payment.status = "REJECTED"
        payment.admin_note = reason[:1000]
        payment.reviewed_by = admin_id
        payment.reviewed_at = datetime.now(UTC).replace(tzinfo=None)
        await s.commit()
        return payment
