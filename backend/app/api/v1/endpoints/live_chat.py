"""
Live Video Chat — LiveKit access-token issuance.

All media (audio/video) and text chat go through the LiveKit SFU.
The backend only authenticates the user (our JWT) and mints a short-lived
LiveKit access token whose identity/name come from the DB user record.
"""

import json
import secrets
from datetime import UTC, datetime, timedelta

import jwt as pyjwt
import structlog
from fastapi import APIRouter
from pydantic import BaseModel

from app.api.v1.deps import CurrentUser
from app.core.config import settings
from app.utils.users import display_name

logger = structlog.get_logger(__name__)

router = APIRouter()


class LiveKitTokenResponse(BaseModel):
    token: str
    url: str
    room: str
    identity: str
    name: str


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
async def get_livekit_token(user: CurrentUser) -> LiveKitTokenResponse:
    """
    Issue a LiveKit token for the authenticated user.

    Requires `Authorization: Bearer <access_token>`. Identity = telegram_id,
    name = the user's real name from the DB (never client-supplied).
    """
    # Per-connection identity: LiveKit kicks an existing participant with the
    # same identity (DUPLICATE_IDENTITY), so the same Telegram account opened
    # on a laptop + phone would keep disconnecting each other.
    identity = f"{user.telegram_id}-{secrets.token_hex(3)}"
    name = display_name(user)
    room = settings.livekit_room

    metadata = json.dumps({"photo_url": user.photo_url}) if user.photo_url else ""

    token = create_livekit_token(identity, name, room, metadata)
    logger.info("livekit_token_issued", identity=identity, name=name, room=room)

    return LiveKitTokenResponse(
        token=token,
        url=settings.livekit_public_url,
        room=room,
        identity=identity,
        name=name,
    )
