"""VIP plan: buy via receipt → admin approves → unlimited sessions + VIP features."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.api.v1.endpoints import interview, payment as payment_api
from app.bot.handlers import admin, commands
from app.bot.keyboards.main import VIP_CHECKOUT_PATH, premium_keyboard
from app.core.constants import PLAN_DAYS, VIP_PACKAGE, VIP_PRICE_SOM
from app.core.security import create_access_token
from app.integrations.gemini.prompts import unispeak
from app.models.payment import PaymentRequest
from app.models.sample_essay import SampleEssay
from app.services import admin_service, live_interview_service as svc, payment_bot_service, premium
from tests.unit import test_interview_live as live_tests
from tests.unit.test_premium import _SessionProxy, _use_sessions, _user

NOW = datetime(2026, 11, 27, 12, 0, tzinfo=UTC)
DAY = timedelta(days=1)


def _u(plan: str = "free", days: float | None = None):
    from app.models.user import User

    exp = NOW + timedelta(days=days) if days is not None else None
    return User(telegram_id=1, subscription_plan=plan, subscription_expires_at=exp)


# ------------------------------------------------------------------ plan rules


def test_active_plan_and_flags():
    assert premium.user_plan(_u()) == "free"
    vip = _u("vip", 3)
    assert premium.user_plan(vip, NOW) == "vip"
    assert premium.is_vip(vip, NOW) and premium.is_premium(vip, NOW)  # VIP includes Premium
    prem = _u("premium", 3)
    assert premium.is_premium(prem, NOW) and not premium.is_vip(prem, NOW)
    lapsed = _u("vip", -1)
    assert premium.user_plan(lapsed, NOW) == "free" and not premium.is_vip(lapsed, NOW)


def test_extend_vip_new_stack_and_expired():
    u = _u()
    assert premium.extend_plan(u, "vip", NOW) == NOW + timedelta(days=PLAN_DAYS)
    assert u.subscription_plan == "vip"
    premium.extend_plan(u, "vip", NOW + 10 * DAY)
    assert u.subscription_expires_at == NOW + timedelta(days=2 * PLAN_DAYS)
    later = NOW + 100 * DAY
    assert premium.extend_plan(u, "vip", later) == later + timedelta(days=PLAN_DAYS)


def test_upgrade_premium_to_vip_converts_days_left():
    u = _u("premium", 15)  # 15 Premium days = 15 x 40/75 = 8 VIP days
    premium.extend_plan(u, "vip", NOW)
    assert u.subscription_plan == "vip"
    assert u.subscription_expires_at == NOW + timedelta(days=PLAN_DAYS + 8)


def test_premium_bought_while_vip_stays_vip():
    u = _u("vip", 10)  # 30 Premium days are worth 16 VIP days
    premium.extend_plan(u, "premium", NOW)
    assert u.subscription_plan == "vip"
    assert u.subscription_expires_at == NOW + timedelta(days=10 + 16)


def test_extend_plan_rejects_free():
    with pytest.raises(ValueError):
        premium.extend_plan(_u(), "free", NOW)


def test_package_mapping_and_labels():
    assert VIP_PACKAGE == "vip_75k" and VIP_PRICE_SOM == 75_000
    assert premium.plan_for_package(VIP_PACKAGE) == "vip"
    assert premium.plan_for_package("pack_10") is None
    assert premium.package_label(VIP_PACKAGE, 0) == "👑 UniSpeak VIP · 30 days"


# ------------------------------------------------------------------ full flow


async def _buy(client, db_session, monkeypatch, tmp_path, user, package):
    auth = {"Authorization": f"Bearer {create_access_token(subject=user.telegram_id)}"}
    monkeypatch.setattr(payment_api, "RECEIPTS_DIR", tmp_path)
    monkeypatch.setattr(payment_api, "schedule_payment_alert", lambda _id: None)
    name = f"{user.telegram_id}_0123456789ab.jpg"
    (tmp_path / name).write_bytes(b"jpg")
    r = await client.post(
        "/api/v1/payment",
        json={"package_id": package, "receipt_url": f"/uploads/receipts/{name}"},
        headers=auth,
    )
    assert r.status_code == 201, r.text
    return r.json(), auth


@pytest.mark.asyncio
async def test_free_user_hits_limit_buys_vip_then_unlimited_and_vip_features(
    client, db_session, monkeypatch, tmp_path
):
    user = await _user(db_session)
    await _use_sessions(db_session, user, svc.DAILY_SESSION_LIMIT)
    body, auth = await _buy(client, db_session, monkeypatch, tmp_path, user, VIP_PACKAGE)
    assert body["amount_som"] == VIP_PRICE_SOM and body["coins"] == 0

    q = (await client.get("/api/v1/interview/speaking/quota", headers=auth)).json()
    assert q["remaining"] == 0 and q["plan"] == "free"
    assert (await client.get("/api/v1/vip/materials", headers=auth)).status_code == 403
    st = (await client.get("/api/v1/vip", headers=auth)).json()
    assert st["is_vip"] is False and st["support_url"] is None

    # Admin sees the plan on the pending request, then approves in the bot.
    from app.models.payment import PaymentRequest

    pr = await db_session.get(PaymentRequest, body["id"])
    text = admin.payment_text(pr, user, "💳")
    assert "👑 UniSpeak VIP · 30 days" in text and "75,000 so'm" in text
    monkeypatch.setattr(payment_bot_service, "AsyncSessionLocal", lambda: _SessionProxy(db_session))
    await payment_bot_service.approve_payment(body["id"], admin_id=1237002760)
    await db_session.refresh(user)
    assert user.subscription_plan == "vip" and user.coin_balance == 7

    await _use_sessions(db_session, user, 2)
    q = (await client.get("/api/v1/interview/speaking/quota", headers=auth)).json()
    assert q["unlimited"] is True and q["plan"] == "vip" and q["remaining"] > 0
    me = (await client.get("/api/v1/users/me", headers=auth)).json()
    assert me["is_vip"] is True and me["is_premium"] is True and me["plan"] == "vip"

    st = (await client.get("/api/v1/vip", headers=auth)).json()
    assert st["is_vip"] is True and st["support_url"].startswith("https://t.me/")
    mats = (await client.get("/api/v1/vip/materials", headers=auth)).json()
    assert len(mats["cue_cards"]) >= 6 and isinstance(mats["essays"], list)

    assert admin.plan_line(user).startswith("👑 Plan: <b>VIP</b> · until")
    msg, markup = admin.plan_approved_message(user)
    assert "UniSpeak VIP" in msg and markup.inline_keyboard[0][0].web_app.url.endswith("/vip")


@pytest.mark.asyncio
async def test_api_admin_approve_vip(client, db_session, monkeypatch):
    buyer = await _user(db_session)
    adm = await _user(db_session)
    pr = PaymentRequest(
        telegram_id=buyer.telegram_id,
        package_id=VIP_PACKAGE,
        amount_som=VIP_PRICE_SOM,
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
    assert premium.is_vip(buyer) and buyer.coin_balance == 7


@pytest.mark.asyncio
async def test_vip_only_essays_hidden_from_public_list(client, db_session):
    vip_essay = SampleEssay(
        title="VIP exclusive essay zz-test",
        author_name="A",
        university="U",
        category="cat-zz-test",
        content="c",
        analysis="a",
        vip_only=True,
    )
    db_session.add(vip_essay)
    await db_session.flush()
    r = (await client.get("/api/v1/sample-essays?search=zz-test")).json()
    assert r["total"] == 0
    assert (await client.get(f"/api/v1/sample-essays/{vip_essay.id}")).status_code == 404
    assert "cat-zz-test" not in (await client.get("/api/v1/sample-essays/categories")).json()

    vip = await _user(
        db_session, subscription_plan="vip", subscription_expires_at=datetime.now(UTC) + DAY
    )
    auth = {"Authorization": f"Bearer {create_access_token(subject=vip.telegram_id)}"}
    mats = (await client.get("/api/v1/vip/materials", headers=auth)).json()
    assert vip_essay.id in [e["id"] for e in mats["essays"]]
    r = await client.get(f"/api/v1/vip/essays/{vip_essay.id}", headers=auth)
    assert r.status_code == 200 and r.json()["title"] == vip_essay.title


@pytest.mark.asyncio
async def test_stats_count_vip_separately(db_session, monkeypatch):
    monkeypatch.setattr(admin_service, "AsyncSessionLocal", lambda: _SessionProxy(db_session))
    before = await admin_service.get_stats()
    soon = datetime.now(UTC) + DAY
    await _user(db_session, subscription_plan="vip", subscription_expires_at=soon)
    await _user(db_session, subscription_plan="vip", subscription_expires_at=soon)
    await _user(
        db_session, subscription_plan="vip", subscription_expires_at=datetime.now(UTC) - DAY
    )
    await _user(db_session, subscription_plan="premium", subscription_expires_at=soon)
    after = await admin_service.get_stats()
    assert after.vip_active == before.vip_active + 2
    assert after.premium_active == before.premium_active + 1


@pytest.mark.asyncio
async def test_plan_check_constraint(db_session):
    from sqlalchemy.exc import IntegrityError

    with pytest.raises(IntegrityError):
        await _user(db_session, subscription_plan="gold")


# ------------------------------------------------------------------ Personal Mentor


def test_mentor_scenario_is_vip_only_with_history_prompt():
    s = unispeak.resolve_scenario("daily_mentor")
    assert s.key == "daily_mentor" and s.vip_only and s.mode == "daily"
    assert not any(x.vip_only for x in unispeak.SCENARIOS.values() if x.key != "daily_mentor")
    plan = unispeak.build_plan(s, gender="female", notes="- 20 Nov IELTS · Part 2: 6.0")
    assert "personal English mentor" in plan.prompt and "IELTS · Part 2: 6.0" in plan.prompt
    first = unispeak.build_plan(s, gender="male")
    assert "first session together" in first.prompt


@pytest.mark.asyncio
async def test_mentor_notes_from_recent_scored_sessions(db_session):
    from app.models.speaking import SpeakingSession

    u = await _user(db_session)
    assert await svc.mentor_notes(db_session, u.telegram_id) == ""
    db_session.add(
        SpeakingSession(
            telegram_id=u.telegram_id,
            persona="ielts_part2",
            mode="ielts",
            voice="female",
            model="m",
            end_reason="completed",
            transcript=[],
            turn_count=1,
            score_label="6.5",
            evaluation={
                "improvements": ["Use more linking words"],
                "strengths": ["Clear pronunciation"],
                "corrections": [{"original": "I am go", "better": "I am going"}],
                "estimated_cefr": "B2",
            },
        )
    )
    await db_session.flush()
    notes = await svc.mentor_notes(db_session, u.telegram_id)
    assert "IELTS · Part 2: 6.5" in notes and "CEFR B2" in notes
    assert "linking words" in notes and "'I am go' -> 'I am going'" in notes


app = live_tests.app  # fake-Gemini WebSocket app fixture


def _quota(plan: str):
    async def q(_db, user_id):
        return svc.Quota(svc.DAILY_SESSION_LIMIT, 0, NOW, plan != "free", plan)

    return q


@pytest.mark.parametrize("plan", ["free", "premium"])
def test_ws_mentor_closes_4402_without_vip(app, monkeypatch, plan):
    monkeypatch.setattr(interview, "get_quota", _quota(plan))
    with TestClient(app).websocket_connect("/interview/live") as ws:
        live_tests._auth(ws, scenario="daily_mentor")
        assert live_tests._close_code(ws) == interview.WS_VIP_ONLY
    assert live_tests.FakeRepo.rows == []  # no session row, nothing counted


def test_ws_mentor_starts_for_vip_with_history(app, monkeypatch):
    monkeypatch.setattr(interview, "get_quota", _quota("vip"))

    async def notes(_db, _uid):
        return "- 20 Nov CEFR · Speaking test: B1"

    monkeypatch.setattr(interview, "mentor_notes", notes)
    with TestClient(app).websocket_connect("/interview/live") as ws:
        live_tests._auth(ws, scenario="daily_mentor")
        ready = ws.receive_json()
        assert ready["type"] == "ready" and ready["scenario"] == "daily_mentor"
        assert ready["quota"]["plan"] == "vip"
        ws.send_json({"type": "end"})
    prompt = live_tests.FakeLiveClient.instances[0].kwargs["system_instruction"]
    assert "CEFR · Speaking test: B1" in prompt


def test_ws_regular_scenario_unaffected_for_free(app):
    with TestClient(app).websocket_connect("/interview/live") as ws:
        live_tests._auth(ws, scenario="daily_happy")
        assert ws.receive_json()["type"] == "ready"
        ws.send_json({"type": "end"})


# ------------------------------------------------------------------ priority AI


@pytest.mark.asyncio
async def test_paid_scoring_skips_free_queue(monkeypatch):
    import asyncio

    started: list[str] = []
    gate = asyncio.Event()

    async def slow_score(scenario, turns, **_kw):
        started.append(turns[0]["text"])
        await gate.wait()
        return {"headline": {"value": 1, "label": "1"}}

    class _DB:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        def begin(self):
            return self

    class _Repo:
        def __init__(self, _db):
            pass

        async def save_evaluation(self, *_a):
            return None

    monkeypatch.setattr(interview, "score_session", slow_score)
    monkeypatch.setattr(interview, "AsyncSessionLocal", _DB)
    monkeypatch.setattr(interview, "SpeakingSessionRepository", _Repo)
    monkeypatch.setattr(interview, "_free_scoring", asyncio.Semaphore(1))
    s = unispeak.resolve_scenario("daily_happy")

    def job(i, text, priority):
        return asyncio.ensure_future(
            interview._score_once(
                90_000 + i,
                s,
                [{"role": "user", "text": text}],
                audio_wav=None,
                university=None,
                major=None,
                priority=priority,
            )
        )

    jobs = [job(1, "free-1", False), job(2, "free-2", False), job(3, "paid", True)]
    await asyncio.sleep(0.05)
    assert started == ["free-1", "paid"]  # free-2 waits for a slot, paid does not
    gate.set()
    await asyncio.gather(*jobs)
    assert started == ["free-1", "paid", "free-2"]


# ------------------------------------------------------------------ bot


def test_premium_screen_shows_both_tiers_with_shop_buttons():
    text = commands.premium_text(None)
    assert "⭐ <b>Premium</b> — <b>40,000 UZS/month</b>" in text
    assert "👑 <b>VIP</b> — <b>75,000 UZS/month</b>" in text
    assert "personal mentor, exclusive materials" in text
    rows = premium_keyboard("free").inline_keyboard
    assert rows[1][0].text == "👑 VIP - 75,000 UZS/month"
    assert rows[1][0].web_app.url.endswith(VIP_CHECKOUT_PATH)

    vip_rows = premium_keyboard("vip").inline_keyboard
    labels = [r[0].text for r in vip_rows]
    assert labels[0].startswith("👑 Extend VIP") and not any("⭐" in t for t in labels)
    up = premium_keyboard("premium").inline_keyboard[1][0].text
    assert up.startswith("👑 Upgrade to VIP")

    active = _u("vip", 5)
    active.subscription_expires_at = datetime.now(UTC) + 5 * DAY
    assert "Your VIP is active until" in commands.premium_text(active)


@pytest.mark.asyncio
async def test_cmd_premium_for_vip_user(monkeypatch, db_session):
    monkeypatch.setattr(commands, "AsyncSessionLocal", lambda: _SessionProxy(db_session))

    async def always(*_a, **_k):
        return True

    monkeypatch.setattr(commands, "is_subscribed", always)
    u = await _user(
        db_session, subscription_plan="vip", subscription_expires_at=datetime.now(UTC) + DAY
    )
    answers = []

    async def answer(**kw):
        answers.append(kw)

    await commands.cmd_premium(
        SimpleNamespace(from_user=SimpleNamespace(id=u.telegram_id), answer=answer), bot=None
    )
    assert "Your VIP is active until" in answers[0]["text"]


def test_plan_line_vip_expired():
    assert admin.plan_line(_u("vip", -1)).startswith("📦 Plan: Free · VIP expired")
