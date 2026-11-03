"""
Referral system tests.

DB tests run inside the per-test transaction from conftest (rolled back after
each test). The Telegram channel check is monkeypatched — no network calls.
"""

import random
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select, update

from app.core.constants import REFERRAL_DAILY_REWARD_CAP, REWARD_REFERRAL
from app.core.security import create_access_token
from app.integrations import telegram as telegram_api
from app.models.referral import Referral, ReferralStatus
from app.models.transaction import CoinTransaction
from app.models.user import User
from app.services import referral_service
from app.services.referral_service import (
    ReferralError,
    ReferralService,
    parse_referral_code,
)

# ---------------------------------------------------------------- helpers


def _tg_id() -> int:
    # Far outside real Telegram ID ranges used by existing rows
    return random.randint(9_100_000_000, 9_199_999_999)


async def _make_user(db, *, age: timedelta | None = None, **fields) -> User:
    user = User(
        telegram_id=fields.pop("telegram_id", _tg_id()),
        full_name=fields.pop("full_name", "Test User"),
        coin_balance=fields.pop("coin_balance", 0),
        streak_count=0,
        rating_average=0.0,
        rating_count=0,
        **fields,
    )
    db.add(user)
    await db.flush()
    if age is not None:
        await db.execute(
            update(User)
            .where(User.telegram_id == user.telegram_id)
            .values(created_at=datetime.now(UTC) - age)
        )
        await db.refresh(user)
    return user


def _auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=user.telegram_id)}"}


@pytest.fixture
def channel(monkeypatch):
    """Control the channel-membership answer: channel.subscribed = True/False."""

    class _Channel:
        subscribed = False
        calls = 0

    state = _Channel()

    async def fake_is_member(user_id: int, channel: str | None = None) -> bool:
        state.calls += 1
        return state.subscribed

    monkeypatch.setattr(telegram_api, "is_channel_member", fake_is_member)
    monkeypatch.setattr(referral_service.settings, "referral_require_channel_subscription", True)
    return state


@pytest.fixture(autouse=True)
def no_notifications(monkeypatch):
    sent: list = []

    async def fake_send(chat_id, text, reply_markup=None):
        sent.append((chat_id, text))
        return True

    monkeypatch.setattr(telegram_api, "send_message", fake_send)
    return sent


async def _balance(db, telegram_id: int) -> int:
    res = await db.execute(select(User.coin_balance).where(User.telegram_id == telegram_id))
    return int(res.scalar_one())


async def _referral_tx_count(db, inviter_id: int) -> int:
    res = await db.execute(
        select(func.count())
        .select_from(CoinTransaction)
        .where(CoinTransaction.telegram_id == inviter_id, CoinTransaction.reason == "REFERRAL")
    )
    return int(res.scalar_one())


# ---------------------------------------------------------------- auth


async def test_referral_stats_requires_auth(client):
    response = await client.get("/api/v1/referral")
    assert response.status_code == 401


async def test_apply_referral_requires_auth(client):
    response = await client.post("/api/v1/referral/apply", json={"referral_code": "ref_123456789"})
    assert response.status_code == 401


# ---------------------------------------------------------------- code parsing


@pytest.mark.parametrize("code", ["ref_1", "ref_123456789", "  ref_42  "])
def test_parse_valid_codes(code):
    assert parse_referral_code(code) == int(code.strip().removeprefix("ref_"))


@pytest.mark.parametrize(
    "code", ["", "invalid", "ref_", "ref_abc", "ref_-5", "ref_0", "REF_12", "ref_1 OR 1=1"]
)
def test_parse_invalid_codes(code):
    with pytest.raises(ReferralError) as exc:
        parse_referral_code(code)
    assert exc.value.code == "invalid_code"


# ---------------------------------------------------------------- apply rules


async def test_apply_invalid_format(client, db_session, channel):
    invitee = await _make_user(db_session)
    r = await client.post(
        "/api/v1/referral/apply", json={"referral_code": "invalid"}, headers=_auth(invitee)
    )
    assert r.status_code == 400


async def test_cannot_refer_yourself(client, db_session, channel):
    user = await _make_user(db_session)
    r = await client.post(
        "/api/v1/referral/apply",
        json={"referral_code": f"ref_{user.telegram_id}"},
        headers=_auth(user),
    )
    assert r.status_code == 400
    assert "own" in r.json()["detail"]


async def test_unknown_inviter(client, db_session, channel):
    invitee = await _make_user(db_session)
    r = await client.post(
        "/api/v1/referral/apply",
        json={"referral_code": f"ref_{_tg_id()}"},
        headers=_auth(invitee),
    )
    assert r.status_code == 404


async def test_existing_account_cannot_be_referred(client, db_session, channel):
    inviter = await _make_user(db_session)
    old_user = await _make_user(db_session, age=timedelta(days=10))
    r = await client.post(
        "/api/v1/referral/apply",
        json={"referral_code": f"ref_{inviter.telegram_id}"},
        headers=_auth(old_user),
    )
    assert r.status_code == 403
    count = await db_session.scalar(
        select(func.count())
        .select_from(Referral)
        .where(Referral.invitee_id == old_user.telegram_id)
    )
    assert count == 0


async def test_pending_until_channel_joined(client, db_session, channel):
    channel.subscribed = False
    inviter = await _make_user(db_session, full_name="Alice Inviter", coin_balance=10)
    invitee = await _make_user(db_session)

    r = await client.post(
        "/api/v1/referral/apply",
        json={"referral_code": f"ref_{inviter.telegram_id}"},
        headers=_auth(invitee),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "pending"
    assert body["reward_granted"] == 0
    assert body["already_applied"] is False
    assert body["inviter_name"] == "Alice Inviter"

    await db_session.refresh(invitee)
    assert invitee.referred_by == inviter.telegram_id
    assert await _balance(db_session, inviter.telegram_id) == 10
    assert await _referral_tx_count(db_session, inviter.telegram_id) == 0


async def test_completed_when_subscribed(client, db_session, channel, no_notifications):
    channel.subscribed = True
    inviter = await _make_user(db_session, coin_balance=10)
    invitee = await _make_user(db_session)

    r = await client.post(
        "/api/v1/referral/apply",
        json={"referral_code": f"ref_{inviter.telegram_id}"},
        headers=_auth(invitee),
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["status"] == "completed"
    assert body["reward_granted"] == REWARD_REFERRAL

    assert await _balance(db_session, inviter.telegram_id) == 10 + REWARD_REFERRAL
    assert await _referral_tx_count(db_session, inviter.telegram_id) == 1
    # Inviter was notified in the bot
    assert [chat for chat, _ in no_notifications] == [inviter.telegram_id]


async def test_reapplying_same_code_is_idempotent_and_pays_once(client, db_session, channel):
    channel.subscribed = True
    inviter = await _make_user(db_session)
    invitee = await _make_user(db_session)
    payload = {"referral_code": f"ref_{inviter.telegram_id}"}

    first = await client.post("/api/v1/referral/apply", json=payload, headers=_auth(invitee))
    second = await client.post("/api/v1/referral/apply", json=payload, headers=_auth(invitee))

    assert first.status_code == second.status_code == 200
    assert second.json()["already_applied"] is True
    assert second.json()["status"] == "completed"
    assert second.json()["reward_granted"] == 0
    assert await _balance(db_session, inviter.telegram_id) == REWARD_REFERRAL
    assert await _referral_tx_count(db_session, inviter.telegram_id) == 1


async def test_user_can_only_be_referred_once(client, db_session, channel):
    inviter_a = await _make_user(db_session)
    inviter_b = await _make_user(db_session)
    invitee = await _make_user(db_session)

    ok = await client.post(
        "/api/v1/referral/apply",
        json={"referral_code": f"ref_{inviter_a.telegram_id}"},
        headers=_auth(invitee),
    )
    dup = await client.post(
        "/api/v1/referral/apply",
        json={"referral_code": f"ref_{inviter_b.telegram_id}"},
        headers=_auth(invitee),
    )
    assert ok.status_code == 200
    assert dup.status_code == 409
    await db_session.refresh(invitee)
    assert invitee.referred_by == inviter_a.telegram_id


async def test_circular_referral_rejected(client, db_session, channel):
    a = await _make_user(db_session)
    b = await _make_user(db_session, referred_by=a.telegram_id)
    # b was invited by a; a (also a new account) must not be able to use b's link
    r = await client.post(
        "/api/v1/referral/apply",
        json={"referral_code": f"ref_{b.telegram_id}"},
        headers=_auth(a),
    )
    assert r.status_code == 400


async def test_legacy_referred_by_counts_as_referred(client, db_session, channel):
    old_inviter = await _make_user(db_session)
    new_inviter = await _make_user(db_session)
    invitee = await _make_user(db_session, referred_by=old_inviter.telegram_id)
    r = await client.post(
        "/api/v1/referral/apply",
        json={"referral_code": f"ref_{new_inviter.telegram_id}"},
        headers=_auth(invitee),
    )
    assert r.status_code == 409


# ---------------------------------------------------------------- completion


async def test_try_complete_pays_exactly_once(db_session, channel):
    inviter = await _make_user(db_session)
    invitee = await _make_user(db_session)
    service = ReferralService(db_session)
    await service.apply(invitee, f"ref_{inviter.telegram_id}")

    first = await service.try_complete(invitee.telegram_id, subscribed=True)
    second = await service.try_complete(invitee.telegram_id, subscribed=True)

    assert first is not None and first.reward == REWARD_REFERRAL
    assert second is None
    assert await _balance(db_session, inviter.telegram_id) == REWARD_REFERRAL
    assert await _referral_tx_count(db_session, inviter.telegram_id) == 1


async def test_daily_cap_keeps_referral_pending(db_session, channel):
    inviter = await _make_user(db_session)
    now = datetime.now(UTC)
    for _ in range(REFERRAL_DAILY_REWARD_CAP):
        friend = await _make_user(db_session)
        db_session.add(
            Referral(
                inviter_id=inviter.telegram_id,
                invitee_id=friend.telegram_id,
                status=ReferralStatus.COMPLETED,
                reward_amount=REWARD_REFERRAL,
                source="webapp",
                completed_at=now - timedelta(hours=1),
            )
        )
    await db_session.flush()

    invitee = await _make_user(db_session)
    service = ReferralService(db_session)
    await service.apply(invitee, f"ref_{inviter.telegram_id}")
    assert await service.try_complete(invitee.telegram_id, subscribed=True) is None

    ref = await service.repo.get_by_invitee(invitee.telegram_id)
    assert ref is not None and ref.status == ReferralStatus.PENDING


# ---------------------------------------------------------------- stats


async def test_stats_lists_invited_friends(client, db_session, channel):
    inviter = await _make_user(db_session, coin_balance=7)
    done = await _make_user(db_session, full_name="Done Friend", photo_url="https://t.me/i/a.jpg")
    waiting = await _make_user(db_session, full_name=None, username="waiting_friend")

    service = ReferralService(db_session)
    await service.apply(done, f"ref_{inviter.telegram_id}")
    await service.try_complete(done.telegram_id, subscribed=True)
    await service.apply(waiting, f"ref_{inviter.telegram_id}")

    r = await client.get("/api/v1/referral", headers=_auth(inviter))
    assert r.status_code == 200, r.text
    body = r.json()

    assert body["referral_code"] == f"ref_{inviter.telegram_id}"
    assert body["referral_link"].endswith(f"?start=ref_{inviter.telegram_id}")
    assert body["coins_per_referral"] == REWARD_REFERRAL
    assert body["coin_balance"] == 7 + REWARD_REFERRAL
    assert body["invited_count"] == 2
    assert body["completed_count"] == 1
    assert body["pending_count"] == 1
    assert body["total_earned"] == REWARD_REFERRAL

    by_id = {f["telegram_id"]: f for f in body["referrals"]}
    assert by_id[done.telegram_id]["status"] == "completed"
    assert by_id[done.telegram_id]["reward_amount"] == REWARD_REFERRAL
    assert by_id[done.telegram_id]["photo_url"] == "https://t.me/i/a.jpg"
    assert by_id[done.telegram_id]["completed_at"] is not None
    assert by_id[waiting.telegram_id]["status"] == "pending"
    assert by_id[waiting.telegram_id]["display_name"] == "@waiting_friend"
    assert by_id[waiting.telegram_id]["reward_amount"] == 0


async def test_stats_empty_for_new_user(client, db_session, channel):
    user = await _make_user(db_session)
    r = await client.get("/api/v1/referral", headers=_auth(user))
    assert r.status_code == 200
    body = r.json()
    assert body["referrals"] == []
    assert body["invited_count"] == body["total_earned"] == 0
