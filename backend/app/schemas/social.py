"""
Pydantic schemas for the social layer: ratings, friends, direct messages.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

FriendshipState = Literal["none", "friends", "pending_outgoing", "pending_incoming"]


class UserCard(BaseModel):
    """Minimal public info about another user (no phone, no balance)."""

    telegram_id: int
    display_name: str
    username: str | None = None
    photo_url: str | None = None
    rating_average: float
    rating_count: int


class SocialProfile(UserCard):
    """A user's card plus the relationship with the current user."""

    friendship: FriendshipState
    my_rating: int | None = None


# ---------- Ratings ----------
class RatingCreate(BaseModel):
    rated_id: int
    score: int = Field(..., ge=1, le=5)


class RatingResult(BaseModel):
    rated_id: int
    my_rating: int
    rating_average: float
    rating_count: int


# ---------- Friends ----------
class FriendRequestCreate(BaseModel):
    friend_id: int


class FriendshipResult(BaseModel):
    user_id: int
    friendship: FriendshipState


class FriendOut(BaseModel):
    user: UserCard
    since: datetime
    unread_count: int = 0


class FriendRequestOut(BaseModel):
    user: UserCard
    created_at: datetime


class FriendQrOut(BaseModel):
    """The link encoded in a user's personal "add me" QR code."""

    telegram_id: int
    # t.me deep link — what the QR encodes; opens the bot from any camera app.
    url: str
    # Direct Mini App page (only works inside Telegram).
    web_url: str


class QrFriendResult(BaseModel):
    """Outcome of adding a friend from a scanned QR code."""

    message: str
    user: UserCard
    friendship: FriendshipState


class FriendRequestsOut(BaseModel):
    incoming: list[FriendRequestOut]
    outgoing: list[FriendRequestOut]


# ---------- Direct messages ----------
class MessageCreate(BaseModel):
    text: str = Field(..., min_length=1, max_length=2000)

    @field_validator("text")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Message cannot be empty")
        return v


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sender_id: int
    receiver_id: int
    text: str
    is_read: bool
    read_at: datetime | None = None
    timestamp: datetime


class MessageThread(BaseModel):
    user: SocialProfile
    messages: list[MessageOut]
    has_more: bool


class ConversationOut(BaseModel):
    user: UserCard
    is_friend: bool
    last_message: MessageOut
    unread_count: int


class MarkReadResult(BaseModel):
    marked: int


class UnreadSummary(BaseModel):
    messages: int
    friend_requests: int
