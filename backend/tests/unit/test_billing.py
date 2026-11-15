"""
Feature pricing + the shared charge helper (app/services/billing.py).

Runs inside the rolled-back per-test session — nothing is committed.
"""

import random

import pytest
from fastapi import HTTPException
from sqlalchemy import func, select

from app.core import constants as c
from app.models.transaction import CoinTransaction
from app.models.user import User
from app.services.billing import charge, ensure_affordable


async def _make_user(db, balance: int) -> User:
    user = User(
        telegram_id=random.randint(9_200_000_000, 9_299_999_999),
        full_name="Billing Test",
        coin_balance=balance,
        streak_count=0,
        rating_average=0.0,
        rating_count=0,
    )
    db.add(user)
    await db.flush()
    return user


async def _tx_count(db, user: User) -> int:
    stmt = (
        select(func.count())
        .select_from(CoinTransaction)
        .where(CoinTransaction.telegram_id == user.telegram_id)
    )
    return (await db.execute(stmt)).scalar_one()


def test_prices() -> None:
    assert c.COST_ESSAY_AUDIT == 25
    assert c.COST_MATCH_RATE == c.COST_MATCH_ASSESSMENT == 15
    for free in (
        c.COST_FACULTY_CONNECT,
        c.COST_SCHOLARSHIP_MATCH,
        c.COST_GRANT_LIST,
        c.COST_INTERVIEW_EVAL,
        c.COST_EXTRACURRICULAR,
    ):
        assert free == 0


async def test_free_feature_charges_nothing(db_session) -> None:
    user = await _make_user(db_session, balance=0)
    ensure_affordable(user, 0)  # no 402 with an empty wallet
    await charge(db_session, user, 0, reason="FACULTY_CONNECT")
    assert user.coin_balance == 0
    assert await _tx_count(db_session, user) == 0  # no "−0 coins" ledger rows


async def test_paid_feature_debits_and_records(db_session) -> None:
    user = await _make_user(db_session, balance=40)
    await charge(db_session, user, 25, reason="ESSAY_AUDIT", external_id="essay_1")
    await db_session.refresh(user)
    assert user.coin_balance == 15
    tx = (
        await db_session.execute(
            select(CoinTransaction).where(CoinTransaction.telegram_id == user.telegram_id)
        )
    ).scalar_one()
    assert (tx.amount, tx.reason, tx.external_id) == (-25, "ESSAY_AUDIT", "essay_1")


async def test_insufficient_balance(db_session) -> None:
    user = await _make_user(db_session, balance=10)
    with pytest.raises(HTTPException) as exc:
        ensure_affordable(user, 15)
    assert exc.value.status_code == 402
    # Even if the pre-check is bypassed (balance spent concurrently), charge refuses.
    with pytest.raises(HTTPException):
        await charge(db_session, user, 15, reason="MATCH_RATE")
    await db_session.refresh(user)
    assert user.coin_balance == 10
    assert await _tx_count(db_session, user) == 0
