"""
Study Together rooms: token/room selection, capacity, friend invites.

LiveKit's RoomService and Redis are replaced by in-memory fakes — tests never
touch the real video server, real Redis or Telegram. DB work runs in the
rolled-back per-test session.
"""

import random

import pytest

from app.api.v1.endpoints import live_chat
from app.core.security import create_access_token
from app.db import redis as redis_module
from app.models.social import Friendship, FriendshipStatus
from app.models.user import User
from app.services import study_rooms


class FakeLiveKit:
    """Rooms: name -> {"public": bool, "identities": [..]}."""

    def __init__(self) -> None:
        self.rooms: dict[str, dict] = {}

    async def twirp(self, method, body, room=None):
        if method == "CreateRoom":
            self.rooms.setdefault(
                body["name"], {"public": '"public": true' in body["metadata"], "ids": []}
            )
            assert body["max_participants"] == 4
            return {}
        if method == "ListRooms":
            names = body.get("names")
            return {
                "rooms": [
                    # LiveKit refreshes this lazily — report it stale so the
                    # code must rely on live ListParticipants counts.
                    {
                        "name": n,
                        "num_participants": 0,
                        "metadata": '{"public": %s}' % ("true" if r["public"] else "false"),
                    }
                    for n, r in self.rooms.items()
                    if not names or n in names
                ]
            }
        if method == "ListParticipants":
            if body["room"] not in self.rooms:
                return {"_not_found": True}
            return {"participants": [{"identity": i} for i in self.rooms[body["room"]]["ids"]]}
        raise AssertionError(method)

    def join(self, room: str, telegram_id: int) -> None:
        self.rooms[room]["ids"].append(f"{telegram_id}-{random.randbytes(3).hex()}")


class FakeRedis:
    def __init__(self) -> None:
        self.kv: dict[str, str] = {}
        self.h: dict[str, dict[str, str]] = {}

    async def set(self, key, value, nx=False, ex=None):
        if nx and key in self.kv:
            return None
        self.kv[key] = value
        return True

    async def incr(self, key):  # rate_limit
        self.kv[key] = str(int(self.kv.get(key, 0)) + 1)
        return int(self.kv[key])

    async def expire(self, key, seconds):
        return True

    async def ttl(self, key):
        return 60

    async def hset(self, key, field, value):
        self.h.setdefault(key, {})[field] = value

    async def hgetall(self, key):
        return dict(self.h.get(key, {}))

    async def hdel(self, key, *fields):
        for f in fields:
            self.h.get(key, {}).pop(f, None)


@pytest.fixture
def lk(monkeypatch):
    fake = FakeLiveKit()
    monkeypatch.setattr(study_rooms, "_twirp", fake.twirp)
    return fake


@pytest.fixture
def fake_redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(redis_module, "redis_client", fake)
    return fake


@pytest.fixture
def sent(monkeypatch):
    messages: list[tuple[int, str, dict]] = []

    async def fake_send(chat_id, text, reply_markup=None):
        messages.append((chat_id, text, reply_markup))
        return True

    monkeypatch.setattr(live_chat, "send_message", fake_send)
    return messages


async def _user(db, name="Study User") -> User:
    u = User(
        telegram_id=random.randint(9_400_000_000, 9_499_999_999),
        full_name=name,
        coin_balance=0,
        streak_count=0,
        rating_average=0.0,
        rating_count=0,
    )
    db.add(u)
    await db.flush()
    return u


async def _befriend(db, a: User, b: User) -> None:
    db.add(
        Friendship(user_id=a.telegram_id, friend_id=b.telegram_id, status=FriendshipStatus.ACCEPTED)
    )
    await db.flush()


def _auth(u: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(subject=u.telegram_id)}"}


async def _token(client, u, **params):
    return await client.get("/api/v1/live-chat/token", params=params, headers=_auth(u))


# ------------------------------------------------------------------ tokens


@pytest.mark.asyncio
async def test_token_requires_login(client):
    assert (await client.get("/api/v1/live-chat/token")).status_code == 401


@pytest.mark.asyncio
async def test_new_room_is_private_and_capped(client, db_session, lk, fake_redis):
    u = await _user(db_session)
    r = await _token(client, u, new="true")
    assert r.status_code == 200, r.text
    body = r.json()
    assert study_rooms.is_room_id(body["room"])
    assert body["max_participants"] == 4
    assert body["identity"].startswith(f"{u.telegram_id}-")
    assert lk.rooms[body["room"]]["public"] is False


@pytest.mark.asyncio
async def test_quick_match_fills_open_public_room(client, db_session, lk, fake_redis):
    a, b = await _user(db_session), await _user(db_session)
    first = (await _token(client, a)).json()["room"]
    assert lk.rooms[first]["public"] is True
    lk.join(first, a.telegram_id)

    # A private room with people in it is never offered to strangers.
    private = (await _token(client, a, new="true")).json()["room"]
    lk.join(private, a.telegram_id)

    assert (await _token(client, b)).json()["room"] == first


@pytest.mark.asyncio
async def test_quick_match_skips_full_rooms(client, db_session, lk, fake_redis):
    a = await _user(db_session)
    full = (await _token(client, a)).json()["room"]
    for _ in range(4):
        lk.join(full, random.randint(1, 10**9))
    assert (await _token(client, a)).json()["room"] != full


@pytest.mark.asyncio
async def test_join_by_room_id(client, db_session, lk, fake_redis):
    a, b = await _user(db_session), await _user(db_session)
    room = (await _token(client, a, new="true")).json()["room"]
    lk.join(room, a.telegram_id)

    for n in (2, 3, 4):
        r = await _token(client, b, room_id=room)
        assert r.status_code == 200 and r.json()["room"] == room
        lk.join(room, 10_000 + n)

    r = await _token(client, b, room_id=room)
    assert r.status_code == 409
    assert r.json()["detail"] == "Room is full (4/4)."


@pytest.mark.asyncio
async def test_join_ended_or_invalid_room(client, db_session, lk, fake_redis):
    u = await _user(db_session)
    assert (await _token(client, u, room_id="study-000000000000")).status_code == 404
    assert (await _token(client, u, room_id="uniprism-live")).status_code == 400


# ----------------------------------------------------------------- invites


async def _room_with(client, lk, owner: User) -> str:
    room = (await _token(client, owner, new="true")).json()["room"]
    lk.join(room, owner.telegram_id)
    return room


@pytest.mark.asyncio
async def test_invite_flow(client, db_session, lk, fake_redis, sent):
    me = await _user(db_session, "Shamshodbek")
    friend = await _user(db_session, "Bekzod")
    await _befriend(db_session, me, friend)
    room = await _room_with(client, lk, me)

    r = await client.post(
        f"/api/v1/live-chat/rooms/{room}/invite",
        json={"friend_id": friend.telegram_id},
        headers=_auth(me),
    )
    assert r.status_code == 200, r.text
    assert r.json() == {"message": "Invite sent!", "notified": True}

    chat_id, text, markup = sent[0]
    assert chat_id == friend.telegram_id
    assert text == "📚 <b>Shamshodbek</b> invited you to join a Study Room. Join now!"
    assert markup["inline_keyboard"][0][0]["web_app"]["url"].endswith(f"/live-chat?room={room}")

    # Second tap within a minute: no second Telegram message.
    r = await client.post(
        f"/api/v1/live-chat/rooms/{room}/invite",
        json={"friend_id": friend.telegram_id},
        headers=_auth(me),
    )
    assert r.json()["message"] == "Invite already sent"
    assert len(sent) == 1

    # The friend sees it in the app…
    invites = (await client.get("/api/v1/live-chat/invites", headers=_auth(friend))).json()
    assert [(i["room_id"], i["from_name"], i["participants"]) for i in invites] == [
        (room, "Shamshodbek", 1)
    ]

    # …and joining clears it.
    assert (await _token(client, friend, room_id=room)).status_code == 200
    assert (await client.get("/api/v1/live-chat/invites", headers=_auth(friend))).json() == []


@pytest.mark.asyncio
async def test_invite_rules(client, db_session, lk, fake_redis, sent):
    me = await _user(db_session)
    friend = await _user(db_session)
    stranger = await _user(db_session)
    await _befriend(db_session, friend, me)  # direction doesn't matter
    room = await _room_with(client, lk, me)
    url = f"/api/v1/live-chat/rooms/{room}/invite"

    r = await client.post(url, json={"friend_id": stranger.telegram_id}, headers=_auth(me))
    assert r.status_code == 403  # not a friend

    r = await client.post(url, json={"friend_id": me.telegram_id}, headers=_auth(friend))
    assert r.status_code == 403  # inviter not in the room

    r = await client.post(
        "/api/v1/live-chat/rooms/study-000000000000/invite",
        json={"friend_id": friend.telegram_id},
        headers=_auth(me),
    )
    assert r.status_code == 404  # room ended

    lk.join(room, friend.telegram_id)
    r = await client.post(url, json={"friend_id": friend.telegram_id}, headers=_auth(me))
    assert r.status_code == 409  # already here

    lk.rooms[room]["ids"] = lk.rooms[room]["ids"][:1]
    for _ in range(3):
        lk.join(room, random.randint(1, 10**9))
    r = await client.post(url, json={"friend_id": friend.telegram_id}, headers=_auth(me))
    assert r.status_code == 409
    assert r.json()["detail"] == "Room is full (4/4)."
    assert sent == []


@pytest.mark.asyncio
async def test_invites_for_ended_rooms_disappear(client, db_session, lk, fake_redis, sent):
    me, friend = await _user(db_session), await _user(db_session)
    await _befriend(db_session, me, friend)
    room = await _room_with(client, lk, me)
    await client.post(
        f"/api/v1/live-chat/rooms/{room}/invite",
        json={"friend_id": friend.telegram_id},
        headers=_auth(me),
    )
    del lk.rooms[room]
    assert (await client.get("/api/v1/live-chat/invites", headers=_auth(friend))).json() == []
