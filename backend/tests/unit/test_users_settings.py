"""
Settings endpoints: PATCH /users/me (name + notification prefs) and
DELETE /users/me (account deletion).

Runs inside the rolled-back per-test session — nothing is committed.
"""

import random

import pytest
from sqlalchemy import func, select

from app.core.constants import TransactionReason
from app.core.security import create_access_token
from app.models.referral import Referral
from app.models.social import Friendship
from app.models.transaction import CoinTransaction
from app.models.user import User
from app.repositories.user import UserRepository


def _tg_id() -> int:
    return random.randint(9_200_000_000, 9_299_999_999)


async def _make_user(db, **fields) -> User:
    user = User(
        telegram_id=fields.pop("telegram_id", _tg_id()),
        full_name=fields.pop("full_name", "Test User"),
        coin_balance=0,
        streak_count=0,
        rating_average=0.0,
        rating_count=0,
        **fields,
    )
    db.add(user)
    await db.flush()
    await db.refresh(user)
    return user


def _auth(user_or_id) -> dict[str, str]:
    tid = user_or_id if isinstance(user_or_id, int) else user_or_id.telegram_id
    return {"Authorization": f"Bearer {create_access_token(subject=tid)}"}


# ---------------------------------------------------------------- GET / PATCH


@pytest.mark.asyncio
async def test_me_exposes_notification_defaults(client, db_session):
    user = await _make_user(db_session)
    r = await client.get("/api/v1/users/me", headers=_auth(user))
    assert r.status_code == 200
    body = r.json()
    assert body["notify_push"] is True
    assert body["notify_deadlines"] is True
    assert body["notify_email"] is False


@pytest.mark.asyncio
async def test_patch_full_name_trims_and_marks_customized(client, db_session):
    user = await _make_user(db_session)
    r = await client.patch(
        "/api/v1/users/me", json={"full_name": "  Ali \n  Valiyev  "}, headers=_auth(user)
    )
    assert r.status_code == 200, r.text
    assert r.json()["full_name"] == "Ali Valiyev"
    await db_session.refresh(user)
    assert user.full_name == "Ali Valiyev"
    assert user.full_name_customized is True


@pytest.mark.asyncio
async def test_patch_partial_prefs_leave_others_untouched(client, db_session):
    user = await _make_user(db_session, full_name="Keep Me")
    r = await client.patch(
        "/api/v1/users/me",
        json={"notify_push": False, "notify_email": True},
        headers=_auth(user),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["notify_push"] is False
    assert body["notify_email"] is True
    assert body["notify_deadlines"] is True
    assert body["full_name"] == "Keep Me"
    await db_session.refresh(user)
    assert user.full_name_customized is False


@pytest.mark.asyncio
@pytest.mark.parametrize("bad", ["", " ", "A", "x" * 65, "​​"])
async def test_patch_rejects_invalid_names(client, db_session, bad):
    user = await _make_user(db_session)
    r = await client.patch("/api/v1/users/me", json={"full_name": bad}, headers=_auth(user))
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_patch_rejects_username_change(client, db_session):
    """username mirrors the Telegram handle and must not be spoofable."""
    user = await _make_user(db_session, username="real_handle")
    r = await client.patch(
        "/api/v1/users/me", json={"username": "someone_else"}, headers=_auth(user)
    )
    assert r.status_code == 422
    await db_session.refresh(user)
    assert user.username == "real_handle"


@pytest.mark.asyncio
async def test_patch_requires_auth(client):
    r = await client.patch("/api/v1/users/me", json={"notify_push": False})
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_telegram_login_keeps_customized_name(db_session):
    """Simulates the auth flow's update_profile call after a Settings rename."""
    user = await _make_user(db_session, full_name="Telegram Name")
    repo = UserRepository(db_session)
    await repo.update_settings(user, full_name="My Chosen Name")

    # auth.py passes None for full_name when the user customized it
    await repo.update_profile(
        user,
        username="h",
        full_name=None if user.full_name_customized else "Telegram Name",
    )
    assert user.full_name == "My Chosen Name"


# ---------------------------------------------------------------- DELETE


@pytest.mark.asyncio
async def test_delete_requires_confirmation(client, db_session):
    user = await _make_user(db_session)
    for body in (None, {}, {"confirm": "yes"}, {"confirm": "delete"}):
        r = await client.request("DELETE", "/api/v1/users/me", json=body, headers=_auth(user))
        assert r.status_code == 422, body
    assert await db_session.get(User, user.telegram_id) is not None


@pytest.mark.asyncio
async def test_delete_requires_auth(client):
    r = await client.request("DELETE", "/api/v1/users/me", json={"confirm": "DELETE"})
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_delete_removes_user_and_related_rows(client, db_session):
    user = await _make_user(db_session)
    other = await _make_user(db_session)
    invitee = await _make_user(db_session, referred_by=user.telegram_id)
    tid = user.telegram_id

    db_session.add(CoinTransaction(telegram_id=tid, amount=5, reason="FLASH_QUIZ"))
    db_session.add(Friendship(user_id=tid, friend_id=other.telegram_id))
    db_session.add(
        Referral(inviter_id=tid, invitee_id=invitee.telegram_id, status="pending")
    )
    await db_session.flush()

    r = await client.request(
        "DELETE", "/api/v1/users/me", json={"confirm": "DELETE"}, headers=_auth(user)
    )
    assert r.status_code == 204, r.text

    assert (await db_session.execute(select(User).where(User.telegram_id == tid))).first() is None
    for model, col in (
        (CoinTransaction, CoinTransaction.telegram_id),
        (Friendship, Friendship.user_id),
        (Referral, Referral.inviter_id),
    ):
        n = await db_session.scalar(select(func.count()).select_from(model).where(col == tid))
        assert n == 0, model.__name__

    # The other users survive; the invitee is detached from the deleted inviter.
    inv = await db_session.scalar(select(User).where(User.telegram_id == invitee.telegram_id))
    assert inv is not None and inv.referred_by is None
    assert await db_session.scalar(select(User).where(User.telegram_id == other.telegram_id))

    # Token of a deleted account no longer works.
    r = await client.get("/api/v1/users/me", headers=_auth(tid))
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_recreated_account_cannot_be_referred_again(client, db_session):
    """Delete-and-rejoin must not pay the inviter a second referral reward."""
    inviter = await _make_user(db_session)
    invitee_id = _tg_id()
    db_session.add(
        CoinTransaction(
            telegram_id=inviter.telegram_id,
            amount=25,
            reason=TransactionReason.REFERRAL.value,
            external_id=f"ref_{invitee_id}",
        )
    )
    # Fresh account with the same Telegram ID (the original was deleted).
    await _make_user(db_session, telegram_id=invitee_id)

    r = await client.post(
        "/api/v1/referral/apply",
        json={"referral_code": f"ref_{inviter.telegram_id}"},
        headers=_auth(invitee_id),
    )
    assert r.status_code == 409, r.text
