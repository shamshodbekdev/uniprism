"""
QR friend flow: GET /users/me/qr and POST /users/add-friend/{telegram_id}.

Runs inside the rolled-back per-test session — nothing is committed.
"""

import random

import pytest
from sqlalchemy import select

from app.core.security import create_access_token
from app.models.social import Friendship, FriendshipStatus
from app.models.user import User


def _tg_id() -> int:
    return random.randint(9_300_000_000, 9_399_999_999)


async def _make_user(db, name: str = "QR Tester") -> User:
    user = User(
        telegram_id=_tg_id(),
        full_name=name,
        coin_balance=0,
        streak_count=0,
        rating_average=0.0,
        rating_count=0,
    )
    db.add(user)
    await db.flush()
    return user


def _auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=user.telegram_id)}"}


async def _rows(db, a: int, b: int) -> list[Friendship]:
    stmt = select(Friendship).where(
        ((Friendship.user_id == a) & (Friendship.friend_id == b))
        | ((Friendship.user_id == b) & (Friendship.friend_id == a))
    )
    return list((await db.execute(stmt)).scalars())


@pytest.mark.asyncio
async def test_qr_requires_login(client):
    assert (await client.get("/api/v1/users/me/qr")).status_code == 401
    assert (await client.post("/api/v1/users/add-friend/1")).status_code == 401


@pytest.mark.asyncio
async def test_my_qr_url(client, db_session):
    me = await _make_user(db_session)
    r = await client.get("/api/v1/users/me/qr", headers=_auth(me))
    assert r.status_code == 200
    assert r.json() == {
        "telegram_id": me.telegram_id,
        "url": f"https://t.me/UniPrismBot?start=friend_{me.telegram_id}",
        "web_url": f"https://uniprism.site/app/add-friend/{me.telegram_id}",
    }


@pytest.mark.asyncio
async def test_add_friend_unknown_user_404(client, db_session):
    me = await _make_user(db_session)
    r = await client.post("/api/v1/users/add-friend/1", headers=_auth(me))
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_add_self_400(client, db_session):
    me = await _make_user(db_session)
    r = await client.post(f"/api/v1/users/add-friend/{me.telegram_id}", headers=_auth(me))
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_request_then_already_sent(client, db_session):
    me = await _make_user(db_session)
    other = await _make_user(db_session, "Other Person")
    url = f"/api/v1/users/add-friend/{other.telegram_id}"

    r = await client.post(url, headers=_auth(me))
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["message"] == "Friend request sent!"
    assert body["friendship"] == "pending_outgoing"
    assert body["user"]["display_name"] == "Other Person"

    r = await client.post(url, headers=_auth(me))
    assert r.status_code == 200
    assert r.json()["message"] == "Request already sent"

    rows = await _rows(db_session, me.telegram_id, other.telegram_id)
    assert len(rows) == 1 and rows[0].status == FriendshipStatus.PENDING


@pytest.mark.asyncio
async def test_scan_back_accepts_and_then_already_friends(client, db_session):
    me = await _make_user(db_session)
    other = await _make_user(db_session)

    await client.post(f"/api/v1/users/add-friend/{other.telegram_id}", headers=_auth(me))
    # The other user scans my code → their pending request from me is accepted.
    r = await client.post(f"/api/v1/users/add-friend/{me.telegram_id}", headers=_auth(other))
    assert r.json()["message"] == "You are now friends!"
    assert r.json()["friendship"] == "friends"

    r = await client.post(f"/api/v1/users/add-friend/{other.telegram_id}", headers=_auth(me))
    assert r.json()["message"] == "Already friends"

    rows = await _rows(db_session, me.telegram_id, other.telegram_id)
    assert len(rows) == 1 and rows[0].status == FriendshipStatus.ACCEPTED


# ------------------------------------------------------------ bot deep link


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("friend_123", 123),
        (" friend_9300000091 ", 9300000091),
        ("friend_0", None),
        ("friend_", None),
        ("friend_12a", None),
        ("ref_123", None),
        ("", None),
    ],
)
def test_parse_friend_code(raw, expected):
    from app.services.referral_service import parse_friend_code

    assert parse_friend_code(raw) == expected


@pytest.mark.asyncio
async def test_bot_friend_reply(monkeypatch):
    from app.bot.handlers import start
    from app.repositories.user import UserRepository

    async def fake_get(self, tid):
        return User(telegram_id=tid, full_name="Bek <Ali>") if tid == 42 else None

    monkeypatch.setattr(UserRepository, "get_by_id", fake_get)

    own = await start.friend_link_reply(7, 7)
    assert "your own QR code" in own["text"]

    missing = await start.friend_link_reply(7, 99)
    assert "User not found" in missing["text"]

    ok = await start.friend_link_reply(7, 42)
    assert "Bek &lt;Ali&gt;" in ok["text"]  # HTML-escaped
    button = ok["reply_markup"].inline_keyboard[0][0]
    assert button.text == "➕ Add Bek <Ali>"
    assert button.web_app.url == "https://uniprism.site/app/add-friend/42"
