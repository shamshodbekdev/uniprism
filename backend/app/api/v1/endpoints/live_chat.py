"""
Study Together — group video rooms (2-4 people) on LiveKit.

All media (audio/video), text chat and join/leave events go through the
LiveKit SFU. The backend authenticates the user (our JWT), picks/creates the
room (see app.services.study_rooms), mints a short-lived LiveKit token whose
identity/name come from the DB user record, and delivers friend invites.

Mounted at /live-chat for backwards compatibility with existing bot buttons.
"""

import html
import json
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt as pyjwt
import structlog
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from app.api.v1.deps import CurrentUser, DBSession
from app.core.config import settings
from app.core.rate_limit import rate_limit
from app.integrations.telegram.client import send_message
from app.models.social import FriendshipStatus
from app.repositories.social import SocialRepository
from app.services import study_rooms
from app.services.study_rooms import MAX_PARTICIPANTS, StudyRoomError
from app.utils.users import display_name

logger = structlog.get_logger(__name__)

router = APIRouter()


class LiveKitTokenResponse(BaseModel):
    token: str
    url: str
    room: str
    identity: str
    name: str
    max_participants: int = MAX_PARTICIPANTS


class InviteCreate(BaseModel):
    friend_id: int


class InviteResult(BaseModel):
    message: str
    # False when the Telegram message couldn't be delivered (bot blocked, etc.).
    # The invite still shows up inside the app.
    notified: bool


class StudyInvite(BaseModel):
    room_id: str
    from_id: int
    from_name: str
    from_photo_url: str | None = None
    ts: int
    participants: int
    max_participants: int


def invite_message(inviter_name: str, room_id: str) -> tuple[str, dict]:
    """Telegram text + inline keyboard for a Study Room invite."""
    join_url = f"{settings.twa_url.rstrip('/')}/live-chat?room={room_id}"
    text = f"📚 <b>{html.escape(inviter_name)}</b> invited you to join a Study Room. Join now!"
    markup = {"inline_keyboard": [[{"text": "🎥 Join Room", "web_app": {"url": join_url}}]]}
    return text, markup


def _raise(exc: StudyRoomError) -> None:
    raise HTTPException(exc.status_code, exc.message) from exc


def create_livekit_token(identity: str, name: str, room: str, metadata: str = "") -> str:
    """Mint a LiveKit access token (HS256 JWT signed with the API secret)."""
    now = datetime.now(UTC)
    payload = {
        "iss": settings.livekit_api_key,
        "sub": identity,
        "name": name,
        # Visible to every participant (participant.metadata) — public info only.
        "metadata": metadata,
        "nbf": int(now.timestamp()) - 10,  # tolerate small clock skew
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.livekit_token_ttl_minutes)).timestamp()),
        "jti": f"{identity}-{int(now.timestamp() * 1000)}",
        "video": {
            "room": room,
            "roomJoin": True,
            "canPublish": True,
            "canSubscribe": True,
            "canPublishData": True,
        },
    }
    return pyjwt.encode(payload, settings.livekit_api_secret, algorithm="HS256")


@router.get("/token", response_model=LiveKitTokenResponse)
async def get_livekit_token(
    user: CurrentUser,
    room_id: Annotated[str | None, Query(max_length=64)] = None,
    new: bool = False,
) -> LiveKitTokenResponse:
    """
    Issue a LiveKit token for a Study Together room.

    - `room_id`  join that room (an invite link). 404 if it ended, 409 if full.
    - `new=true` start a fresh private room (reachable only by invite).
    - neither    join an open public room with a free seat, or start one.

    Identity = `<telegram_id>-<random>`, name = the user's name from the DB
    (never client-supplied).
    """
    await rate_limit(f"study_token:{user.telegram_id}", max_requests=30, window_seconds=60)
    try:
        room, created = await study_rooms.pick_room(room_id, new=new)
    except StudyRoomError as exc:
        _raise(exc)

    # Per-connection identity: LiveKit kicks an existing participant with the
    # same identity (DUPLICATE_IDENTITY), so the same Telegram account opened
    # on a laptop + phone would keep disconnecting each other.
    identity = f"{user.telegram_id}-{secrets.token_hex(3)}"
    name = display_name(user)
    metadata = json.dumps({"photo_url": user.photo_url}) if user.photo_url else ""

    token = create_livekit_token(identity, name, room, metadata)
    if room_id:
        await study_rooms.clear_invite(user.telegram_id, room)
    logger.info("livekit_token_issued", identity=identity, room=room, created=created)

    return LiveKitTokenResponse(
        token=token,
        url=settings.livekit_public_url,
        room=room,
        identity=identity,
        name=name,
    )


@router.post("/rooms/{room_id}/invite", response_model=InviteResult)
async def invite_friend(
    room_id: str, payload: InviteCreate, user: CurrentUser, db: DBSession
) -> InviteResult:
    """Invite a friend into the room you're in. Sends them a Telegram message."""
    me = user.telegram_id
    if not study_rooms.is_room_id(room_id):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid room.")
    if payload.friend_id == me:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You can't invite yourself.")

    repo = SocialRepository(db)
    f = await repo.get_friendship(me, payload.friend_id)
    if f is None or f.status != FriendshipStatus.ACCEPTED:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You can only invite your friends.")
    friend = await repo.get_user(payload.friend_id)
    if friend is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    try:
        identities = await study_rooms.list_identities(room_id)
    except StudyRoomError as exc:
        _raise(exc)
    if identities is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This study room has ended.")
    in_room = {study_rooms.telegram_id_from_identity(i) for i in identities}
    if me not in in_room:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Join the room before inviting friends.")
    if payload.friend_id in in_room:
        raise HTTPException(status.HTTP_409_CONFLICT, f"{display_name(friend)} is already here.")
    if len(identities) >= MAX_PARTICIPANTS:
        raise HTTPException(
            status.HTTP_409_CONFLICT, f"Room is full ({MAX_PARTICIPANTS}/{MAX_PARTICIPANTS})."
        )

    await rate_limit(f"study_invite:{me}", max_requests=30, window_seconds=3600)
    name = display_name(user)
    fresh = await study_rooms.store_invite(
        room=room_id,
        inviter_id=me,
        inviter_name=name,
        inviter_photo=user.photo_url,
        friend_id=payload.friend_id,
    )
    if not fresh:
        return InviteResult(message="Invite already sent", notified=True)

    text, markup = invite_message(name, room_id)
    notified = await send_message(payload.friend_id, text, reply_markup=markup)
    logger.info(
        "study_invite_sent", room=room_id, inviter=me, friend=payload.friend_id, notified=notified
    )
    return InviteResult(message="Invite sent!", notified=notified)


@router.get("/invites", response_model=list[StudyInvite])
async def list_invites(user: CurrentUser) -> list[StudyInvite]:
    """Pending invites to rooms that are still open (newest first)."""
    try:
        invites = await study_rooms.pending_invites(user.telegram_id)
    except StudyRoomError:
        return []
    return [StudyInvite(**i) for i in invites]


@router.delete("/invites/{room_id}", status_code=status.HTTP_204_NO_CONTENT)
async def dismiss_invite(room_id: str, user: CurrentUser) -> None:
    if study_rooms.is_room_id(room_id):
        await study_rooms.clear_invite(user.telegram_id, room_id)
