"""'How did you find us?' survey after the channel check, and the admin alert carrying the answer."""

import asyncio
import random
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.bot.callbacks import Src
from app.bot.handlers import start
from app.core.config import settings
from app.db import redis as redis_module
from app.integrations import telegram as telegram_api
from app.models.user import User
from app.services import user_alerts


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


class _FakeRedis:
    def __init__(self):
        self.store: dict[str, str] = {}

    async def set(self, key, value, nx=False, ex=None):
        if nx and key in self.store:
            return None
        self.store[key] = value
        return True

    async def getdel(self, key):
        return self.store.pop(key, None)


class _Bot:
    def __init__(self):
        self.sent: list[tuple[int, str, object]] = []

    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        self.sent.append((chat_id, text, reply_markup))


class _Msg:
    def __init__(self, tg_user):
        self.from_user = tg_user
        self.answers: list[tuple[str, object]] = []
        self.edits: list[tuple[str, object]] = []

    async def answer(self, text, reply_markup=None, **kwargs):
        self.answers.append((text, reply_markup))

    async def edit_text(self, text, reply_markup=None, **kwargs):
        self.edits.append((text, reply_markup))


class _Callback:
    def __init__(self, tg_user):
        self.from_user = tg_user
        self.message = _Msg(tg_user)
        self.alerts: list[tuple[str | None, bool]] = []

    async def answer(self, text=None, show_alert=False, **kwargs):
        self.alerts.append((text, show_alert))


class _State:
    async def clear(self):
        pass


@pytest.fixture
def env(monkeypatch, db_session):
    proxy = lambda: _SessionProxy(db_session)  # noqa: E731
    monkeypatch.setattr(start, "AsyncSessionLocal", proxy)
    fake = _FakeRedis()
    monkeypatch.setattr(redis_module, "redis_client", fake)
    subscribed = {"ok": True}

    async def fake_is_subscribed(bot, user_id, *, fresh=False):
        return subscribed["ok"]

    monkeypatch.setattr(start, "is_subscribed", fake_is_subscribed)

    async def fake_register(telegram_id, username, full_name, language_code):
        user = await db_session.get(User, telegram_id)
        if user is not None:
            return user, False
        user = User(
            telegram_id=telegram_id,
            username=username,
            full_name=full_name,
            coin_balance=0,
            streak_count=0,
            rating_average=0.0,
            rating_count=0,
        )
        db_session.add(user)
        await db_session.flush()
        return user, True

    monkeypatch.setattr(start, "register_bot_user", fake_register)

    alerts: list[tuple[int, str]] = []

    async def fake_send(chat_id, text, reply_markup=None, **kwargs):
        alerts.append((chat_id, text))
        return True

    monkeypatch.setattr(telegram_api, "send_message", fake_send)
    monkeypatch.setattr(settings, "user_alert_chat_ids", "1237002760")
    return SimpleNamespace(db=db_session, redis=fake, subscribed=subscribed, alerts=alerts)


def _tg_user():
    return SimpleNamespace(
        id=random.randint(9_700_000_000, 9_799_999_999),
        first_name="Aziza",
        last_name="Karimova",
        username="aziza_k",
        language_code="uz",
    )


async def _drain():
    if user_alerts._tasks:
        await asyncio.gather(*list(user_alerts._tasks))


async def _source(db, user_id):
    db.expire_all()
    return (
        await db.execute(select(User.referral_source).where(User.telegram_id == user_id))
    ).scalar_one()


def _buttons(markup):
    return [b for row in markup.inline_keyboard for b in row]


# ------------------------------------------------------------------ texts


def test_joined_text_shows_source():
    when = datetime(2026, 11, 26, 7, 0, 0, tzinfo=UTC)
    lines = user_alerts.joined_text(42, "Ali", "ali", when, "instagram").split("\n")
    assert lines[0] == "🟢 <b>Yangi obunachi · UniPrism</b>"
    assert lines[4] == "📊 <b>Manba: Instagram</b>"
    assert "📊 <b>Manba: —</b>" in user_alerts.joined_text(42, "Ali", None, when)


def test_survey_keyboard_has_all_sources():
    markup = start.referral_source_keyboard()
    buttons = _buttons(markup)
    assert [b.text for b in buttons] == [
        "📸 Instagram",
        "👥 Friends / Family",
        "✈️ Telegram",
        "🔍 Google",
        "▶️ YouTube",
        "🌐 Other",
    ]
    values = [Src.unpack(b.callback_data).v for b in buttons]
    assert values == list(user_alerts.REFERRAL_SOURCES)
    assert len(markup.inline_keyboard) == 3


# ------------------------------------------------------------------ flow


@pytest.mark.asyncio
async def test_new_user_join_check_survey_then_alert_with_source(env):
    tg = _tg_user()
    bot = _Bot()
    env.subscribed["ok"] = False

    msg = _Msg(tg)
    await start.cmd_start(msg, bot, SimpleNamespace(args=None), _State())
    await _drain()
    assert "One quick step" in msg.answers[0][0]
    assert env.alerts == []  # held back until the survey is answered

    # Taps "I've joined — check" after joining → survey replaces the gate.
    env.subscribed["ok"] = True
    cb = _Callback(tg)
    await start.cb_check_subscription(cb, bot)
    text, markup = cb.message.edits[0]
    assert text == start.SURVEY_TEXT
    assert _buttons(markup)[0].text == "📸 Instagram"

    answer = _Callback(tg)
    await start.cb_referral_source(answer, Src(v="instagram"), bot)
    await _drain()
    assert await _source(env.db, tg.id) == "instagram"
    assert answer.message.edits[0][0] == start.SURVEY_THANKS
    assert "Thank you!" in start.SURVEY_THANKS and "saved" in start.SURVEY_THANKS
    assert "Welcome, Aziza" in bot.sent[-1][1]  # then the main menu
    assert _buttons(bot.sent[-1][2])[0].text == "🚀 Open UniPrism"

    assert len(env.alerts) == 1
    chat_id, alert = env.alerts[0]
    assert chat_id == 1237002760
    assert "Yangi obunachi" in alert and "Aziza Karimova" in alert and "(@aziza_k)" in alert
    assert "📊 <b>Manba: Instagram</b>" in alert

    # An old survey message tapped again: first answer kept, no second alert.
    again = _Callback(tg)
    await start.cb_referral_source(again, Src(v="google"), bot)
    await _drain()
    assert await _source(env.db, tg.id) == "instagram"
    assert len(env.alerts) == 1

    # Next /start goes straight to the menu.
    msg2 = _Msg(tg)
    await start.cmd_start(msg2, bot, SimpleNamespace(args=None), _State())
    assert "Welcome, Aziza" in msg2.answers[0][0]


@pytest.mark.asyncio
async def test_already_subscribed_new_user_gets_survey_on_start(env):
    tg = _tg_user()
    msg = _Msg(tg)
    await start.cmd_start(msg, _Bot(), SimpleNamespace(args=None), _State())
    assert msg.answers[0][0] == start.SURVEY_TEXT
    await start.cb_referral_source(_Callback(tg), Src(v="friends"), _Bot())
    await _drain()
    assert await _source(env.db, tg.id) == "friends"
    assert "Manba: Do'stlar / Oila" in env.alerts[0][1]


@pytest.mark.asyncio
async def test_existing_user_answering_survey_is_not_reported_as_new(env):
    tg = _tg_user()
    await start.cmd_start(_Msg(tg), _Bot(), SimpleNamespace(args=None), _State())
    env.redis.store.clear()  # i.e. an old user, no held-back alert
    await start.cb_referral_source(_Callback(tg), Src(v="youtube"), _Bot())
    await _drain()
    assert await _source(env.db, tg.id) == "youtube"
    assert env.alerts == []


@pytest.mark.asyncio
async def test_without_redis_alert_is_sent_at_once(env, monkeypatch):
    monkeypatch.setattr(redis_module, "redis_client", None)
    tg = _tg_user()
    await start.cmd_start(_Msg(tg), _Bot(), SimpleNamespace(args=None), _State())
    await _drain()
    assert len(env.alerts) == 1 and "Manba: —" in env.alerts[0][1]


@pytest.mark.asyncio
async def test_unknown_source_is_ignored(env):
    tg = _tg_user()
    await start.cmd_start(_Msg(tg), _Bot(), SimpleNamespace(args=None), _State())
    cb = _Callback(tg)
    await start.cb_referral_source(cb, Src(v="tiktok"), _Bot())
    assert await _source(env.db, tg.id) is None
    assert cb.message.edits == []


# ------------------------------------------------------------------ /panel stats


@pytest.mark.asyncio
async def test_stats_break_down_sources(monkeypatch, db_session):
    from app.bot.handlers import admin
    from app.services import admin_service

    monkeypatch.setattr(admin_service, "AsyncSessionLocal", lambda: _SessionProxy(db_session))
    before = await admin_service.get_stats()
    for source in ("instagram", "instagram", "google", None):
        db_session.add(
            User(
                telegram_id=random.randint(9_800_000_000, 9_899_999_999),
                referral_source=source,
                coin_balance=0,
                streak_count=0,
                rating_average=0.0,
                rating_count=0,
            )
        )
    await db_session.flush()
    st = await admin_service.get_stats()

    def counts(stats):
        return {src: (n, week) for src, n, week in stats.referral_sources}

    old, new = counts(before), counts(st)
    assert new["instagram"][0] - old.get("instagram", (0, 0))[0] == 2
    assert new["instagram"][1] - old.get("instagram", (0, 0))[1] == 2  # joined this week
    assert new["google"][0] - old.get("google", (0, 0))[0] == 1
    assert st.source_unanswered - before.source_unanswered == 1
    assert [n for _, n, _ in st.referral_sources] == sorted(
        (n for _, n, _ in st.referral_sources), reverse=True
    )

    block = admin.sources_block(st)
    assert block.startswith("<b>How users found us</b>")
    assert "📸 Instagram: <b>" in block and "🔍 Google: <b>" in block
    assert f"❔ Not answered yet: <b>{st.source_unanswered:,}</b>" in block


def test_sources_block_percentages_and_empty():
    from dataclasses import MISSING, fields

    from app.bot.handlers import admin
    from app.services.admin_service import Stats

    base = {f.name: 0 for f in fields(Stats) if f.default is MISSING}
    st = Stats(
        **base,
        referral_sources=(("instagram", 3, 1), ("friends", 1, 0)),
        source_unanswered=5,
    )
    lines = admin.sources_block(st).split("\n")
    assert lines[1] == "📸 Instagram: <b>3</b> (75%) · +1 this week"
    assert lines[2] == "👥 Friends / Family: <b>1</b> (25%)"
    assert lines[3] == "❔ Not answered yet: <b>5</b>"
    assert "No survey answers yet" in admin.sources_block(Stats(**base))
