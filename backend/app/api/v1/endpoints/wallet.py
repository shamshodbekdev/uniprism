"""
Wallet endpoints — balance, transactions, summary.
"""

from typing import Annotated

from fastapi import APIRouter, Query, status

from app.api.v1.deps import CurrentUser, DBSession
from app.repositories.transaction import TransactionRepository
from app.schemas.wallet import (
    TransactionListResponse,
    TransactionPublic,
    WalletSummary,
)

router = APIRouter()


@router.get(
    "",
    response_model=WalletSummary,
    status_code=status.HTTP_200_OK,
    summary="Get wallet summary",
)
async def get_wallet_summary(
    user: CurrentUser,
    db: DBSession,
) -> WalletSummary:
    """Return the current user's wallet summary."""
    repo = TransactionRepository(db)
    earned = await repo.total_earned(user.telegram_id)
    spent = await repo.total_spent(user.telegram_id)
    count = await repo.count_by_user(user.telegram_id)

    return WalletSummary(
        coin_balance=user.coin_balance,
        total_earned=earned,
        total_spent=spent,
        transaction_count=count,
    )


@router.get(
    "/transactions",
    response_model=TransactionListResponse,
    status_code=status.HTTP_200_OK,
    summary="List transactions",
)
async def list_transactions(
    user: CurrentUser,
    db: DBSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TransactionListResponse:
    """List the current user's coin transactions, newest first."""
    repo = TransactionRepository(db)
    items = await repo.list_by_user(user.telegram_id, limit=limit, offset=offset)
    total = await repo.count_by_user(user.telegram_id)

    return TransactionListResponse(
        items=[TransactionPublic.model_validate(tx) for tx in items],
        total=total,
        limit=limit,
        offset=offset,
    )
