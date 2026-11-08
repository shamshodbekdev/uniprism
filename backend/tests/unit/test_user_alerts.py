"""Admin alerts: new subscriber / user left (blocked the bot or deleted the account)."""

import random
import re
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from aiogram.enums import ChatMemberStatus, ChatType

from app.bot import broadcast
from app.bot.handlers import membership
from app.core.config import settings
from app.core.security import create_access_token
from app.db import redis as redis_module
from app.integrations import telegram as telegram_api
from app.integrations.telegram import client as tg
from app.models.user import User
from app.services import user_alerts

STAMP_RE = re.compile(r"🕐 \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}")


class _SessionProxy:
    """Stand-in for AsyncSessionLocal(): the test's session, commit → flush (rolled back later)."""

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


class _FakeRedis:
    def __init__(self):
        self.store: dict[str, str] = {}

    async def set(self, key, value, nx=False, ex=None):
        if nx and key in self.store:
            return None
        self.store[key] = value
        return True


@pytest.fixture
def db_proxy(monkeypatch, db_session):
    monkeypatch.setattr(user_alerts, "AsyncSessionLocal", lambda: _SessionProxy(db_session))
    monkeypatch.setattr(user_alerts, "VISIBILITY_INTERVAL", 0)
    return db_session


@pytest.fixture
def fake_redis(monkeypatch):
    fake = _FakeRedis()
    monkeypatch.setattr(redis_module, "redis_client", fake)
    return fake


@pytest.fixture
def sent(monkeypatch):
    messages: list[tuple[int, str, dict]] = []

    async def fake_send(chat_id, text, reply_markup=None, **kwargs):
        messages.append((chat_id, text, kwargs))
        return True

    monkeypatch.setattr(telegram_api, "send_message", fake_send)
    monkeypatch.setattr(settings, "user_alert_chat_ids", "1237002760")
    return messages


async def _user(db, name="Alert User", username="alert_user") -> User:
    u = User(
        telegram_id=random.randint(9_500_000_000, 9_599_999_999),
        full_name=name,
        username=username,
        coin_balance=0,
        streak_count=0,
        rating_average=0.0,
        rating_count=0,
    )
    db.add(u)
    await db.flush()
    return u


# ------------------------------------------------------------------ texts


def test_default_alert_recipient_is_the_client_admin():
    assert type(settings).model_fields["user_alert_chat_ids"].default == "1237002760"


def test_joined_text_format():
    when = datetime(2026, 11, 8, 9, 5, 7, tzinfo=UTC)  # 14:05:07 in Tashkent
    text = user_alerts.joined_text(42, "Ali <Valiyev>", "ali_v", when)
    lines = text.split("\n")
    assert lines[0] == "🟢 <b>Yangi obunachi · UniPrism</b>"
    assert lines[1] == '👤 <a href="tg://user?id=42">Ali &lt;Valiyev&gt;</a> (@ali_v)'
    assert lines[2] == "🕐 2026-11-08 14:05:07"
    assert lines[3] == f"🔗 Ochiq havola: @{settings.telegram_bot_username}"


def test_joined_text_without_username_or_name():
    text = user_alerts.joined_text(42, None, None, datetime.now(UTC))
    assert "User #42</a>\n" in text
    assert "(@" not in text


def test_left_text_format():
    when = datetime(2026, 11, 8, 20, 0, 0, tzinfo=UTC)
    text = user_alerts.left_text(7, "Bekzod", when, user_alerts.REASON_DELETED)
    lines = text.split("\n")
    assert lines[0] == "🔴 <b>Chiqib ketdi · UniPrism</b>"
    assert lines[1] == '👤 <a href="tg://user?id=7">Bekzod</a>'
    assert lines[2] == "🕐 2026-11-09 01:00:00"
    assert "o'chirgan" in lines[3]


def test_left_batch_text_caps_names():
    users = [(i, f"U{i}") for i in range(1, 26)]
    text = user_alerts.left_batch_text(users, datetime.now(UTC))
    assert "25 ta foydalanuvchi" in text
    assert text.count("👤") == user_alerts.BATCH_NAMES_MAX
    assert "yana 5 ta" in text
    assert STAMP_RE.search(text)


# ------------------------------------------------------------ new users


@pytest.mark.asyncio
async def test_new_user_alert_sent_once(db_proxy, fake_redis, sent):
    u = await _user(db_proxy)
    assert await user_alerts.notify_new_user(
        u.telegram_id, u.full_name, u.username, wait_for_commit=True
    )
    # Bot /start and Mini App login racing for the same user → one alert only.
    assert not await user_alerts.notify_new_user(u.telegram_id, u.full_name, u.username)
    assert len(sent) == 1
    chat_id, text, kwargs = sent[0]
    assert chat_id == 1237002760
    assert "Yangi obunachi" in text and "(@alert_user)" in text
    assert kwargs.get("track_blocked") is False


@pytest.mark.asyncio
async def test_new_user_alert_skipped_when_never_committed(db_proxy, fake_redis, sent):
    missing = random.randint(9_600_000_000, 9_699_999_999)
    assert not await user_alerts.notify_new_user(missing, "Ghost", None, wait_for_commit=True)
    assert sent == []


# ---------------------------------------------------------- users who left


@pytest.mark.asyncio
async def test_block_is_recorded_and_alerted_once(db_proxy, sent):
    u = await _user(db_proxy, name="Blocker")
    assert await user_alerts.mark_bot_blocked(u.telegram_id) == (u.telegram_id, "Blocker")
    assert await user_alerts.mark_bot_blocked(u.telegram_id) is None  # more 403s: no spam
    await db_proxy.refresh(u)
    assert u.bot_blocked_at is not None
    assert len(sent) == 1 and "Chiqib ketdi" in sent[0][1] and "Blocker" in sent[0][1]

    await user_alerts.mark_bot_unblocked(u.telegram_id)
    await db_proxy.refresh(u)
    assert u.bot_blocked_at is None
    # Blocked again later → a new alert.
    assert await user_alerts.mark_bot_blocked(u.telegram_id)
    assert len(sent) == 2


@pytest.mark.asyncio
async def test_block_of_unknown_user_is_ignored(db_proxy, sent):
    assert await user_alerts.mark_bot_blocked(random.randint(9_600_000_000, 9_699_999_999)) is None
    assert sent == []


@pytest.mark.asyncio
async def test_account_deleted_alert_waits_for_commit(db_proxy, sent):
    u = await _user(db_proxy, name="Leaver")
    # Row still there (deletion rolled back / not committed) → nothing sent.
    assert not await user_alerts.notify_account_deleted(u.telegram_id, u.full_name)
    gone = random.randint(9_600_000_000, 9_699_999_999)
    assert await user_alerts.notify_account_deleted(gone, "Leaver")
    assert "Chiqib ketdi" in sent[0][1] and "o'chirgan" in sent[0][1]


@pytest.mark.asyncio
async def test_delete_me_schedules_left_alert(client, db_session, monkeypatch):
    u = await _user(db_session, name="Deleter")
    calls = []
    monkeypatch.setattr(user_alerts, "schedule_account_deleted_alert", lambda *a: calls.append(a))
    r = await client.request(
        "DELETE",
        "/api/v1/users/me",
        json={"confirm": "DELETE"},
        headers={"Authorization": f"Bearer {create_access_token(subject=u.telegram_id)}"},
    )
    assert r.status_code == 204
    assert calls == [(u.telegram_id, "Deleter")]


# ------------------------------------------------------- 403 detection


def _fake_telegram(monkeypatch, response):
    class FakeResp:
        def json(self):
            return response

    class FakeClient:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, **kwargs):
            return FakeResp()

    monkeypatch.setattr(settings, "telegram_bot_token", "1:TEST")
    monkeypatch.setattr(tg.httpx, "AsyncClient", FakeClient)
    marked: list[int] = []
    monkeypatch.setattr(user_alerts, "schedule_mark_bot_blocked", marked.append)
    return marked


FORBIDDEN = {
    "ok": False,
    "error_code": 403,
    "description": "Forbidden: bot was blocked by the user",
}


@pytest.mark.asyncio
async def test_send_message_403_marks_user_blocked(monkeypatch):
    marked = _fake_telegram(monkeypatch, FORBIDDEN)
    assert await tg.send_message(555, "hi") is False
    assert marked == [555]


@pytest.mark.asyncio
async def test_403_ignored_for_alerts_and_groups(monkeypatch):
    marked = _fake_telegram(monkeypatch, FORBIDDEN)
    assert await tg.send_message(555, "hi", track_blocked=False) is False
    assert await tg.send_message(-100123, "hi") is False  # channel / group
    assert marked == []


@pytest.mark.asyncio
async def test_other_errors_do_not_mark_blocked(monkeypatch):
    marked = _fake_telegram(
        monkeypatch, {"ok": False, "error_code": 400, "description": "chat not found"}
    )
    assert await tg.send_message(555, "hi") is False
    assert marked == []


# ------------------------------------------------------------- bot side


def _member_event(status, chat_type=ChatType.PRIVATE, user_id=777):
    return SimpleNamespace(
        chat=SimpleNamespace(type=chat_type),
        from_user=SimpleNamespace(id=user_id, is_bot=False),
        new_chat_member=SimpleNamespace(status=status),
    )


@pytest.mark.asyncio
async def test_my_chat_member_kicked_and_restored(monkeypatch):
    calls = []

    async def blocked(uid, **kw):
        calls.append(("blocked", uid))

    async def unblocked(uid):
        calls.append(("unblocked", uid))

    monkeypatch.setattr(user_alerts, "mark_bot_blocked", blocked)
    monkeypatch.setattr(user_alerts, "mark_bot_unblocked", unblocked)
    await membership.on_my_chat_member(_member_event(ChatMemberStatus.KICKED))
    await membership.on_my_chat_member(_member_event(ChatMemberStatus.MEMBER))
    await membership.on_my_chat_member(
        _member_event(ChatMemberStatus.KICKED, chat_type=ChatType.GROUP)
    )
    assert calls == [("blocked", 777), ("unblocked", 777)]


@pytest.mark.asyncio
async def test_broadcast_batches_left_alerts(monkeypatch):
    async def recipients():
        return [1, 2, 3]

    async def copy(bot, user_id, *a):
        return "sent" if user_id == 1 else "blocked"

    async def status(*a, **k):
        return None

    async def mark(uid, *, notify=True):
        assert notify is False
        return (uid, f"U{uid}") if uid == 2 else None  # 3 was already known as blocked

    batches = []

    async def batch(users):
        batches.append(users)

    monkeypatch.setattr(broadcast, "broadcast_recipients", recipients)
    monkeypatch.setattr(broadcast, "_copy", copy)
    monkeypatch.setattr(broadcast, "_status", status)
    monkeypatch.setattr(broadcast, "SEND_INTERVAL", 0)
    monkeypatch.setattr(user_alerts, "mark_bot_blocked", mark)
    monkeypatch.setattr(user_alerts, "notify_blocked_batch", batch)

    job = broadcast.BroadcastJob(admin_id=1)
    await broadcast._run(None, job, 1, 1, None, 1, 1)
    assert (job.sent, job.blocked) == (1, 2)
    assert batches == [[(2, "U2")]]
