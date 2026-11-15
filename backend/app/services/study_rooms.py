"""
Study Together rooms — small (2-4 person) LiveKit rooms.

LiveKit is the source of truth for who is in a room: rooms are created through
its RoomService with `max_participants=4`, so the SFU itself rejects a 5th
participant even if two people grab the last seat at the same moment. The API
pre-checks capacity only to give a friendly "Room is full (4/4)" error.

Join/leave notifications ride on LiveKit's own signaling connection
(ParticipantConnected / ParticipantDisconnected reach every client in the
room), so there is no separate WebSocket server.

Invites are kept in Redis for INVITE_TTL so the invited friend also sees them
inside the app (not only as a Telegram message).
"""

from __future__ import annotations

import asyncio
import json
import re
import secrets
import time
from dataclasses import dataclass
from typing import Any

import httpx
import jwt as pyjwt
import structlog

from app.core.config import settings
from app.db import redis as _redis  # read .redis_client at call time

logger = structlog.get_logger(__name__)

MAX_PARTICIPANTS = 4
ROOM_PREFIX = "study-"
ROOM_ID_RE = re.compile(r"^study-[a-f0-9]{12}$")
# An empty room is closed by LiveKit after this long (seconds).
EMPTY_TIMEOUT_S = 10 * 60
INVITE_TTL_S = 15 * 60
INVITE_RESEND_S = 60

_TIMEOUT = httpx.Timeout(5.0, connect=3.0)


class StudyRoomError(Exception):
    """A room rule was violated. `message` is safe to show to end users."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.message = message


@dataclass(frozen=True)
class RoomInfo:
    name: str
    num_participants: int
    public: bool


# ---------------------------------------------------------------- helpers


def new_room_id() -> str:
    return f"{ROOM_PREFIX}{secrets.token_hex(6)}"


def is_room_id(value: str) -> bool:
    return bool(ROOM_ID_RE.match(value or ""))


def telegram_id_from_identity(identity: str) -> int | None:
    """Identities are `<telegram_id>-<random>` (see live_chat.get_livekit_token)."""
    head = (identity or "").split("-", 1)[0]
    return int(head) if head.isdigit() else None


# ------------------------------------------------------- LiveKit RoomService


def _admin_token(room: str | None = None) -> str:
    now = int(time.time())
    grant: dict[str, Any] = {"roomCreate": True, "roomList": True, "roomAdmin": True}
    if room:
        grant["room"] = room
    payload = {
        "iss": settings.livekit_api_key,
        "sub": "uniprism-api",
        "nbf": now - 10,
        "exp": now + 60,
        "video": grant,
    }
    return pyjwt.encode(payload, settings.livekit_api_secret, algorithm="HS256")


async def _twirp(method: str, body: dict[str, Any], room: str | None = None) -> dict[str, Any]:
    url = f"{settings.livekit_api_url.rstrip('/')}/twirp/livekit.RoomService/{method}"
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            resp = await client.post(
                url, json=body, headers={"Authorization": f"Bearer {_admin_token(room)}"}
            )
    except httpx.HTTPError as exc:
        logger.warning("livekit_api_error", method=method, error=str(exc))
        raise StudyRoomError(503, "The video server is unavailable. Try again shortly.") from exc
    if resp.status_code == 404:
        return {"_not_found": True}
    if resp.status_code >= 400:
        logger.warning(
            "livekit_api_not_ok", method=method, status=resp.status_code, body=resp.text[:200]
        )
        raise StudyRoomError(503, "The video server is unavailable. Try again shortly.")
    return resp.json() if resp.content else {}


async def create_room(name: str, *, public: bool) -> None:
    await _twirp(
        "CreateRoom",
        {
            "name": name,
            "max_participants": MAX_PARTICIPANTS,
            "empty_timeout": EMPTY_TIMEOUT_S,
            "departure_timeout": EMPTY_TIMEOUT_S,
            "metadata": json.dumps({"public": public}),
        },
    )


async def list_rooms(names: list[str] | None = None) -> list[RoomInfo]:
    data = await _twirp("ListRooms", {"names": names} if names else {})
    out: list[RoomInfo] = []
    for r in data.get("rooms", []):
        name = r.get("name", "")
        if not name.startswith(ROOM_PREFIX):
            continue
        try:
            public = bool(json.loads(r.get("metadata") or "{}").get("public"))
        except ValueError:
            public = False
        out.append(RoomInfo(name, int(r.get("num_participants") or 0), public))
    return out


async def list_identities(room: str) -> list[str] | None:
    """Participant identities in `room`, or None if the room doesn't exist."""
    data = await _twirp("ListParticipants", {"room": room}, room=room)
    if data.get("_not_found"):
        return None
    return [p.get("identity", "") for p in data.get("participants", [])]


async def get_room(room: str) -> RoomInfo | None:
    return next(
        (r for r in await _with_live_counts(await list_rooms([room])) if r.name == room), None
    )


async def _with_live_counts(rooms: list[RoomInfo]) -> list[RoomInfo]:
    """
    Replace ListRooms' num_participants (refreshed lazily by LiveKit, seconds
    behind) with a live ListParticipants count.
    """
    if not rooms:
        return []
    counts = await asyncio.gather(*(list_identities(r.name) for r in rooms))
    return [
        RoomInfo(r.name, len(ids), r.public)
        for r, ids in zip(rooms, counts, strict=True)
        if ids is not None
    ]


# ----------------------------------------------------------- room selection


async def pick_room(room_id: str | None, *, new: bool) -> tuple[str, bool]:
    """
    Decide which room the caller joins. Returns (room_name, created).

    - room_id given → that room (must exist and have a free seat)
    - new=True      → a fresh private room (only reachable by invite)
    - neither       → the fullest public room with a free seat, else a new public one
    """
    if room_id:
        if not is_room_id(room_id):
            raise StudyRoomError(400, "Invalid room link.")
        info = await get_room(room_id)
        if info is None:
            raise StudyRoomError(404, "This study room has ended.")
        if info.num_participants >= MAX_PARTICIPANTS:
            raise StudyRoomError(409, f"Room is full ({MAX_PARTICIPANTS}/{MAX_PARTICIPANTS}).")
        return room_id, False

    if not new:
        public = [r for r in await list_rooms() if r.public]
        open_rooms = [
            r for r in await _with_live_counts(public) if 0 < r.num_participants < MAX_PARTICIPANTS
        ]
        if open_rooms:
            best = max(open_rooms, key=lambda r: r.num_participants)
            return best.name, False

    name = new_room_id()
    await create_room(name, public=not new)
    return name, True


# ------------------------------------------------------------------ invites


def _invites_key(telegram_id: int) -> str:
    return f"study:invites:{telegram_id}"


async def store_invite(
    *, room: str, inviter_id: int, inviter_name: str, inviter_photo: str | None, friend_id: int
) -> bool:
    """Record an invite. Returns False if the same invite was sent < INVITE_RESEND_S ago."""
    client = _redis.redis_client
    if client is None:
        return True
    fresh = await client.set(
        f"study:invite-sent:{room}:{friend_id}", "1", nx=True, ex=INVITE_RESEND_S
    )
    if not fresh:
        return False
    key = _invites_key(friend_id)
    await client.hset(
        key,
        room,
        json.dumps(
            {
                "room_id": room,
                "from_id": inviter_id,
                "from_name": inviter_name,
                "from_photo_url": inviter_photo,
                "ts": int(time.time()),
            }
        ),
    )
    await client.expire(key, INVITE_TTL_S)
    return True


async def pending_invites(telegram_id: int) -> list[dict[str, Any]]:
    """Unexpired invites for rooms that still exist, newest first."""
    client = _redis.redis_client
    if client is None:
        return []
    key = _invites_key(telegram_id)
    raw = await client.hgetall(key)
    if not raw:
        return []
    now = int(time.time())
    live = {r.name: r for r in await _with_live_counts(await list_rooms(list(raw)))}
    out: list[dict[str, Any]] = []
    stale: list[str] = []
    for room, value in raw.items():
        try:
            inv = json.loads(value)
        except ValueError:
            stale.append(room)
            continue
        info = live.get(room)
        if info is None or now - int(inv.get("ts", 0)) > INVITE_TTL_S:
            stale.append(room)
            continue
        inv["participants"] = info.num_participants
        inv["max_participants"] = MAX_PARTICIPANTS
        out.append(inv)
    if stale:
        await client.hdel(key, *stale)
    out.sort(key=lambda i: i["ts"], reverse=True)
    return out


async def clear_invite(telegram_id: int, room: str) -> None:
    client = _redis.redis_client
    if client is not None:
        await client.hdel(_invites_key(telegram_id), room)
