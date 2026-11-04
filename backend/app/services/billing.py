"""
Charging coins for paid features.

`ensure_affordable` is a fast pre-check before calling the AI; `charge`
debits atomically afterwards (UPDATE ... WHERE coin_balance >= cost), so two
concurrent requests can never overspend a balance. A cost of 0 means the
feature is free: nothing is checked, debited or written to the ledger.
"""

from fastapi import HTTPException, status
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import set_committed_value

from app.models.transaction import CoinTransaction
from app.models.user import User


def _insufficient(cost: int, balance: int) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_402_PAYMENT_REQUIRED,
        detail=f"Insufficient coins. Need {cost}, have {balance}.",
    )


def ensure_affordable(user: User, cost: int) -> None:
    if cost > 0 and user.coin_balance < cost:
        raise _insufficient(cost, user.coin_balance)


async def charge(
    db: AsyncSession,
    user: User,
    cost: int,
    *,
    reason: str,
    external_id: str | None = None,
) -> None:
    """Debit `cost` coins and record the transaction. No-op when free."""
    if cost <= 0:
        return
    result = await db.execute(
        update(User)
        .where(User.telegram_id == user.telegram_id, User.coin_balance >= cost)
        .values(coin_balance=User.coin_balance - cost)
        .returning(User.coin_balance)
        .execution_options(synchronize_session=False)
    )
    new_balance = result.scalar_one_or_none()
    if new_balance is None:  # spent elsewhere since the pre-check
        raise _insufficient(cost, user.coin_balance)
    # Reflect the DB value without marking the instance dirty (no second UPDATE).
    set_committed_value(user, "coin_balance", new_balance)
    db.add(
        CoinTransaction(
            telegram_id=user.telegram_id,
            amount=-cost,
            reason=reason,
            external_id=external_id,
        )
    )
    await db.flush()
