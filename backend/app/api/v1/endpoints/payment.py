"""Manual payment endpoints — submit receipt, admin approve/reject, list."""

import re
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.v1.deps import CurrentUser, DBSession
from app.core.app_state import is_admin
from app.core.constants import (
    COIN_PACKAGE_PRICES,
    COIN_PACKAGE_SIZES,
    CoinPackage,
    TransactionReason,
)
from app.repositories.payment import PaymentRepository
from app.repositories.transaction import TransactionRepository
from app.repositories.user import UserRepository
from app.schemas.payment import (
    PaymentApproveRequest,
    PaymentRejectRequest,
    PaymentRequestAdminList,
    PaymentRequestCreate,
    PaymentRequestPublic,
)
from app.services.payment_alerts import schedule_payment_alert
from app.services.premium import (
    PACKAGE_FOR_PLAN,
    PLAN_PRICES,
    extend_plan,
    plan_for_package,
)

router = APIRouter()

# Receipts come from POST /upload/receipt, named "<telegram_id>_<hex>.<ext>".
RECEIPT_URL_RE = re.compile(r"^/uploads/receipts/(\d+)_[0-9a-f]{12}\.(jpg|jpeg|png|webp|pdf)$")
RECEIPTS_DIR = Path("uploads/receipts")


def _is_admin(telegram_id: int) -> bool:
    return is_admin(telegram_id)


def _validate_receipt(receipt_url: str, telegram_id: int) -> None:
    """Only the caller's own uploaded receipt is accepted."""
    match = RECEIPT_URL_RE.match(receipt_url)
    if (
        match is None
        or int(match.group(1)) != telegram_id
        or not (RECEIPTS_DIR / Path(receipt_url).name).is_file()
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid receipt. Please upload the receipt image again.",
        )


@router.post("", response_model=PaymentRequestPublic, status_code=status.HTTP_201_CREATED)
async def create_payment_request(
    payload: PaymentRequestCreate,
    user: CurrentUser,
    db: DBSession,
) -> PaymentRequestPublic:
    _validate_receipt(payload.receipt_url, user.telegram_id)
    plan = plan_for_package(payload.package_id)
    if plan is not None:  # Premium / VIP: no coins, approval activates the plan
        package_id, amount_som, coins = PACKAGE_FOR_PLAN[plan], PLAN_PRICES[plan], 0
    else:
        pkg = CoinPackage(payload.package_id)
        package_id, amount_som, coins = pkg.value, COIN_PACKAGE_PRICES[pkg], COIN_PACKAGE_SIZES[pkg]

    repo = PaymentRepository(db)
    pr = await repo.create(
        telegram_id=user.telegram_id,
        package_id=package_id,
        amount_som=amount_som,
        coins=coins,
        receipt_url=payload.receipt_url,
    )
    # Detached: waits for get_db() to commit, then alerts the admins.
    schedule_payment_alert(pr.id)
    return PaymentRequestPublic.model_validate(pr)


@router.get("/my", response_model=PaymentRequestAdminList)
async def list_my_requests(
    user: CurrentUser,
    db: DBSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PaymentRequestAdminList:
    repo = PaymentRepository(db)
    items, total = await repo.list_by_user(user.telegram_id, limit=limit, offset=offset)
    return PaymentRequestAdminList(
        items=[PaymentRequestPublic.model_validate(i) for i in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/admin", response_model=PaymentRequestAdminList)
async def list_all_requests(
    user: CurrentUser,
    db: DBSession,
    status_filter: Annotated[
        str | None, Query(alias="status", pattern="^(PENDING|APPROVED|REJECTED)$")
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> PaymentRequestAdminList:
    if not _is_admin(user.telegram_id):
        raise HTTPException(status_code=403, detail="Admin only")
    repo = PaymentRepository(db)
    items, total = await repo.list_all(status=status_filter, limit=limit, offset=offset)
    return PaymentRequestAdminList(
        items=[PaymentRequestPublic.model_validate(i) for i in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/{request_id}/approve", response_model=PaymentRequestPublic)
async def approve_request(
    request_id: int, payload: PaymentApproveRequest, user: CurrentUser, db: DBSession
) -> PaymentRequestPublic:
    if not _is_admin(user.telegram_id):
        raise HTTPException(status_code=403, detail="Admin only")
    repo = PaymentRepository(db)
    pr = await repo.get_by_id(request_id)
    if pr is None:
        raise HTTPException(status_code=404, detail="Payment request not found")
    if pr.status != "PENDING":
        raise HTTPException(status_code=409, detail="Already reviewed")

    await repo.update_status(pr, "APPROVED", payload.admin_note, user.telegram_id)

    # Credit coins + audit trail (or activate Premium / VIP)
    user_repo = UserRepository(db)
    tx_repo = TransactionRepository(db)
    target_user = await user_repo.get_by_id(pr.telegram_id)
    plan = plan_for_package(pr.package_id)
    if target_user and plan is not None:
        extend_plan(target_user, plan)
        await db.flush()
    elif target_user:
        await user_repo.add_coins(target_user, pr.coins)
        await tx_repo.create(
            telegram_id=pr.telegram_id,
            amount=pr.coins,
            reason=TransactionReason(f"PURCHASE_{pr.coins}").value,
            external_id=f"payment_{pr.id}",
        )
    return PaymentRequestPublic.model_validate(pr)


@router.post("/{request_id}/reject", response_model=PaymentRequestPublic)
async def reject_request(
    request_id: int, payload: PaymentRejectRequest, user: CurrentUser, db: DBSession
) -> PaymentRequestPublic:
    if not _is_admin(user.telegram_id):
        raise HTTPException(status_code=403, detail="Admin only")
    repo = PaymentRepository(db)
    pr = await repo.get_by_id(request_id)
    if pr is None:
        raise HTTPException(status_code=404, detail="Payment request not found")
    if pr.status != "PENDING":
        raise HTTPException(status_code=409, detail="Already reviewed")
    await repo.update_status(pr, "REJECTED", payload.admin_note, user.telegram_id)
    return PaymentRequestPublic.model_validate(pr)
