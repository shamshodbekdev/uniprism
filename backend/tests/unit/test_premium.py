"""UniSpeak Premium: buy via receipt → admin approves → unlimited UniSpeak sessions."""

import random
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.v1.endpoints import interview, payment as payment_api
from app.bot.handlers import admin, commands
from app.bot.keyboards.main import PREMIUM_CHECKOUT_PATH, main_menu_keyboard
from app.core.constants import PREMIUM_DAYS, PREMIUM_PACKAGE, PREMIUM_PRICE_SOM
from app.core.security import create_access_token
from app.models.payment import PaymentRequest
from app.models.speaking import SpeakingSession
from app.models.transaction import CoinTransaction
from app.models.user import User
from app.services import admin_service, live_interview_service as svc, payment_bot_service, premium
from tests.unit import test_interview_live as live_tests

NOW = datetime(2026, 11, 26, 12, 0, tzinfo=UTC)


class _SessionProxy:
    """AsyncSessionLocal() stand-in: the test's session, commit → flush (rolled back later)."""

    def __init__(self, session):
        self._s = session

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def commit(self):
        await self._s.flush()

    def __getattr__(self, name):
        return getattr(self._s, name)


async def _user(db, **extra) -> User:
    u = User(
        telegram_id=random.randint(9_400_000_000, 9_499_999_999),
        full_name="Premium Tester",
        coin_balance=7,
        streak_count=0,
        rating_average=0.0,
        rating_count=0,
        **extra,
    )
    db.add(u)
    await db.flush()
    return u


async def _use_sessions(db, user: User, n: int) -> None:
    for _ in range(n):
        db.add(
            SpeakingSession(
                telegram_id=user.telegram_id,
                persona="ielts_full",
                mode="ielts",
                voice="female",
                model="m",
                end_reason="user_ended",
                transcript=[{"role": "user", "text": "I am Ali"}],
                turn_count=1,
            )
        )
    await db.flush()


# ------------------------------------------------------------------ rules


def test_extend_premium_new_active_and_expired():
    u = User(telegram_id=1, subscription_plan="free")
    assert not premium.is_premium(u, NOW)
    assert premium.extend_premium(u, NOW) == NOW + timedelta(days=PREMIUM_DAYS)
    assert u.subscription_plan == "premium" and premium.is_premium(u, NOW)

    # Paying again while active adds 30 days on top of what's left.
    premium.extend_premium(u, NOW + timedelta(days=10))
    assert u.subscription_expires_at == NOW + timedelta(days=2 * PREMIUM_DAYS)

    # Expired → a fresh 30 days from now, not from the old expiry.
    later = NOW + timedelta(days=100)
    assert not premium.is_premium(u, later)
    assert premium.extend_premium(u, later) == later + timedelta(days=PREMIUM_DAYS)


def test_package_label_and_price():
    assert PREMIUM_PRICE_SOM == 40_000 and PREMIUM_PACKAGE == "premium_40k"
    assert premium.package_label(PREMIUM_PACKAGE, 0) == "⭐ UniSpeak Premium · 30 days"
    # Requests made by the first Premium release still read as Premium.
    assert premium.plan_for_package("premium_month") == "premium"
    assert premium.package_label("pack_50", 50) == "50 coins"


def test_quota_dict_for_premium_keeps_old_clients_working():
    q = svc.Quota(5, 12, NOW, unlimited=True)
    d = q.as_dict()
    assert d["unlimited"] is True and d["remaining"] > 0 and d["limit"] >= d["remaining"]
    free = svc.Quota(5, 5, NOW).as_dict()
    assert free == {**free, "unlimited": False, "remaining": 0, "limit": 5}


# ------------------------------------------------------------------ quota (real DB)


@pytest.mark.asyncio
async def test_quota_free_vs_premium_vs_expired(db_session):
    free = await _user(db_session)
    await _use_sessions(db_session, free, svc.DAILY_SESSION_LIMIT)
    q = await svc.get_quota(db_session, free.telegram_id)
    assert not q.unlimited and q.remaining == 0

    paid = await _user(
        db_session,
        subscription_plan="premium",
        subscription_expires_at=datetime.now(UTC) + timedelta(days=3),
    )
    await _use_sessions(db_session, paid, svc.DAILY_SESSION_LIMIT + 3)
    q = await svc.get_quota(db_session, paid.telegram_id)
    assert q.unlimited and q.used == svc.DAILY_SESSION_LIMIT + 3 and q.remaining > 0

    lapsed = await _user(
        db_session,
        subscription_plan="premium",
        subscription_expires_at=datetime.now(UTC) - timedelta(minutes=1),
    )
    await _use_sessions(db_session, lapsed, svc.DAILY_SESSION_LIMIT)
    q = await svc.get_quota(db_session, lapsed.telegram_id)
    assert not q.unlimited and q.remaining == 0  # back to the free limit


# ------------------------------------------------------------------ websocket gate


def test_ws_premium_user_past_free_limit_can_start(app, monkeypatch):
    async def premium_quota(_db, user_id):
        used = sum(1 for r in live_tests.FakeRepo.rows if r["telegram_id"] == user_id)
        return svc.Quota(svc.DAILY_SESSION_LIMIT, used, NOW, unlimited=True)

    monkeypatch.setattr(interview, "get_quota", premium_quota)
    live_tests.FakeRepo.rows.extend(
        {"id": i + 1, "telegram_id": live_tests.USER_ID, "end_reason": "user_ended"}
        for i in range(svc.DAILY_SESSION_LIMIT + 2)
    )
    with TestClient(app).websocket_connect("/interview/live") as ws:
        live_tests._auth(ws)
        ready = ws.receive_json()
        assert ready["type"] == "ready"
        assert ready["quota"]["unlimited"] is True and ready["quota"]["remaining"] > 0
        ws.send_json({"type": "end"})


app = live_tests.app  # reuse the fake-Gemini WebSocket app fixture


# ------------------------------------------------------------------ full flow


@pytest.mark.asyncio
async def test_free_user_hits_limit_buys_premium_then_unlimited(
    client, db_session, monkeypatch, tmp_path
):
    user = await _user(db_session)
    auth = {"Authorization": f"Bearer {create_access_token(subject=user.telegram_id)}"}

    # 1) Free user uses up the 5 daily sessions.
    await _use_sessions(db_session, user, svc.DAILY_SESSION_LIMIT)
    r = await client.get("/api/v1/interview/speaking/quota", headers=auth)
    assert r.status_code == 200
    assert r.json()["remaining"] == 0 and r.json()["unlimited"] is False
    me = (await client.get("/api/v1/users/me", headers=auth)).json()
    assert me["is_premium"] is False and me["subscription_plan"] == "free"

    # 2) Buys Premium with the receipt flow.
    monkeypatch.setattr(payment_api, "RECEIPTS_DIR", tmp_path)
    monkeypatch.setattr(payment_api, "schedule_payment_alert", lambda _id: None)
    name = f"{user.telegram_id}_0123456789ab.jpg"
    (tmp_path / name).write_bytes(b"jpg")
    r = await client.post(
        "/api/v1/payment",
        json={"package_id": PREMIUM_PACKAGE, "receipt_url": f"/uploads/receipts/{name}"},
        headers=auth,
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["package_id"] == PREMIUM_PACKAGE
    assert body["amount_som"] == PREMIUM_PRICE_SOM and body["coins"] == 0

    # 3) Admin approves in the bot.
    monkeypatch.setattr(payment_bot_service, "AsyncSessionLocal", lambda: _SessionProxy(db_session))
    approved = await payment_bot_service.approve_payment(body["id"], admin_id=1237002760)
    assert approved.status == "APPROVED"
    await db_session.refresh(user)
    assert user.subscription_plan == "premium" and user.coin_balance == 7  # no coins added
    left = user.subscription_expires_at - datetime.now(UTC)
    assert (
        timedelta(days=PREMIUM_DAYS) - timedelta(minutes=1) < left <= timedelta(days=PREMIUM_DAYS)
    )
    txs = await db_session.execute(
        select(CoinTransaction).where(CoinTransaction.telegram_id == user.telegram_id)
    )
    assert txs.scalars().all() == []

    # 4) Unlimited from now on, even past the free limit.
    await _use_sessions(db_session, user, 3)
    q = (await client.get("/api/v1/interview/speaking/quota", headers=auth)).json()
    assert q["unlimited"] is True and q["remaining"] > 0 and q["used"] == 8
    me = (await client.get("/api/v1/users/me", headers=auth)).json()
    assert me["is_premium"] is True and me["subscription_expires_at"]

    # Card in /panel shows it.
    assert "⭐️ Plan: <b>Premium</b> · until" in admin.plan_line(user)


@pytest.mark.asyncio
async def test_api_admin_approve_activates_premium(client, db_session, monkeypatch):
    buyer = await _user(db_session)
    adm = await _user(db_session)
    pr = PaymentRequest(
        telegram_id=buyer.telegram_id,
        package_id=PREMIUM_PACKAGE,
        amount_som=PREMIUM_PRICE_SOM,
        coins=0,
        receipt_url="/uploads/receipts/x.jpg",
    )
    db_session.add(pr)
    await db_session.flush()
    monkeypatch.setattr(payment_api, "_is_admin", lambda tid: tid == adm.telegram_id)
    r = await client.post(
        f"/api/v1/payment/{pr.id}/approve",
        json={},
        headers={"Authorization": f"Bearer {create_access_token(subject=adm.telegram_id)}"},
    )
    assert r.status_code == 200, r.text
    await db_session.refresh(buyer)
    assert premium.is_premium(buyer) and buyer.coin_balance == 7


@pytest.mark.asyncio
async def test_coin_packages_unchanged(db_session, monkeypatch):
    buyer = await _user(db_session)
    pr = PaymentRequest(
        telegram_id=buyer.telegram_id,
        package_id="pack_10",
        amount_som=10_000,
        coins=10,
        receipt_url="/uploads/receipts/x.jpg",
    )
    db_session.add(pr)
    await db_session.flush()
    monkeypatch.setattr(payment_bot_service, "AsyncSessionLocal", lambda: _SessionProxy(db_session))
    await payment_bot_service.approve_payment(pr.id, admin_id=1)
    await db_session.refresh(buyer)
    assert buyer.coin_balance == 17 and buyer.subscription_plan == "free"


# ------------------------------------------------------------------ bot + panel


def test_main_menu_has_premium_button():
    texts = [b.text for row in main_menu_keyboard().inline_keyboard for b in row]
    assert "⭐ Premium" in texts


def test_premium_text_and_keyboard():
    text = commands.premium_text(None)
    assert "Premium" in text and "Unlimited sessions, priority AI." in text
    assert "40,000 UZS/month" in text and "Uzcard / Humo" in text
    from app.bot.keyboards.main import premium_keyboard

    buy = premium_keyboard("free").inline_keyboard[0][0]
    assert buy.text == "⭐ Premium - 40,000 UZS/month"
    assert buy.web_app.url.endswith(PREMIUM_CHECKOUT_PATH)
    assert premium_keyboard("premium").inline_keyboard[0][0].text.startswith("⭐ Extend Premium")

    active = User(
        telegram_id=1,
        subscription_plan="premium",
        subscription_expires_at=datetime.now(UTC) + timedelta(days=5),
    )
    assert "active until" in commands.premium_text(active)


def test_plan_line_variants():
    assert admin.plan_line(User(telegram_id=1, subscription_plan="free")) == "📦 Plan: Free"
    lapsed = User(
        telegram_id=1,
        subscription_plan="premium",
        subscription_expires_at=datetime.now(UTC) - timedelta(days=1),
    )
    assert admin.plan_line(lapsed).startswith("📦 Plan: Free · Premium expired")


@pytest.mark.asyncio
async def test_stats_count_active_premium(db_session, monkeypatch):
    monkeypatch.setattr(admin_service, "AsyncSessionLocal", lambda: _SessionProxy(db_session))
    before = (await admin_service.get_stats()).premium_active
    soon = datetime.now(UTC) + timedelta(days=1)
    await _user(db_session, subscription_plan="premium", subscription_expires_at=soon)
    await _user(
        db_session,
        subscription_plan="premium",
        subscription_expires_at=datetime.now(UTC) - timedelta(days=1),
    )
    await _user(db_session)
    assert (await admin_service.get_stats()).premium_active == before + 1


@pytest.mark.asyncio
async def test_cmd_premium_replies(monkeypatch, db_session):
    monkeypatch.setattr(commands, "AsyncSessionLocal", lambda: _SessionProxy(db_session))

    async def always(*_a, **_k):
        return True

    monkeypatch.setattr(commands, "is_subscribed", always)
    u = await _user(db_session)
    answers = []

    async def answer(**kw):
        answers.append(kw)

    msg = SimpleNamespace(from_user=SimpleNamespace(id=u.telegram_id), answer=answer)
    await commands.cmd_premium(msg, bot=None)
    assert "Premium" in answers[0]["text"] and "VIP" in answers[0]["text"]
    rows = answers[0]["reply_markup"].inline_keyboard
    assert rows[0][0].text == "⭐ Premium - 40,000 UZS/month"
    assert rows[1][0].text == "👑 VIP - 75,000 UZS/month"
