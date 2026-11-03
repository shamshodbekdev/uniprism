"""
Social endpoints — post-call ratings, friends and direct messages.

Real-time delivery is done by client polling (the inbox and the open thread
refresh every few seconds), which works through every proxy in front of the
API without WebSocket upgrades.
"""

from typing import Annotated

import structlog
from fastapi import APIRouter, HTTPException, Query, status

from app.api.v1.deps import CurrentUser, DBSession
from app.core.rate_limit import rate_limit
from app.models.user import User
from app.repositories.social import SocialRepository, friendship_state
from app.schemas.social import (
    ConversationOut,
    FriendOut,
    FriendRequestCreate,
    FriendRequestOut,
    FriendRequestsOut,
    FriendshipResult,
    MarkReadResult,
    MessageCreate,
    MessageOut,
    MessageThread,
    RatingCreate,
    RatingResult,
    SocialProfile,
    UnreadSummary,
    UserCard,
)
from app.utils.users import display_name

logger = structlog.get_logger(__name__)

router = APIRouter()


def _card(user: User) -> UserCard:
    return UserCard(
        telegram_id=user.telegram_id,
        display_name=display_name(user),
        username=user.username,
        photo_url=user.photo_url,
        rating_average=round(user.rating_average or 0.0, 2),
        rating_count=user.rating_count or 0,
    )


async def _require_other(repo: SocialRepository, me: User, other_id: int) -> User:
    if other_id == me.telegram_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You can't do that with yourself")
    other = await repo.get_user(other_id)
    if other is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return other


async def _profile(repo: SocialRepository, me: User, other: User) -> SocialProfile:
    f = await repo.get_friendship(me.telegram_id, other.telegram_id)
    return SocialProfile(
        **_card(other).model_dump(),
        friendship=friendship_state(me.telegram_id, f),  # type: ignore[arg-type]
        my_rating=await repo.get_my_rating(me.telegram_id, other.telegram_id),
    )


# ====================================================================== users
@router.get("/users/{user_id}", response_model=SocialProfile)
async def get_profile(user_id: int, user: CurrentUser, db: DBSession) -> SocialProfile:
    """Public card of another user + friendship state + my rating of them."""
    repo = SocialRepository(db)
    other = await _require_other(repo, user, user_id)
    return await _profile(repo, user, other)


@router.get("/unread", response_model=UnreadSummary)
async def unread_summary(user: CurrentUser, db: DBSession) -> UnreadSummary:
    repo = SocialRepository(db)
    return UnreadSummary(
        messages=await repo.count_unread(user.telegram_id),
        friend_requests=await repo.count_incoming_requests(user.telegram_id),
    )


# ==================================================================== ratings
@router.post("/ratings", response_model=RatingResult)
async def rate_user(payload: RatingCreate, user: CurrentUser, db: DBSession) -> RatingResult:
    """Rate a call partner 1-5. Re-rating replaces your previous score."""
    repo = SocialRepository(db)
    await _require_other(repo, user, payload.rated_id)
    await rate_limit(f"rate:{user.telegram_id}", max_requests=60, window_seconds=3600)

    rated = await repo.rate(user.telegram_id, payload.rated_id, payload.score)
    logger.info("user_rated", rater=user.telegram_id, rated=payload.rated_id, score=payload.score)
    return RatingResult(
        rated_id=rated.telegram_id,
        my_rating=payload.score,
        rating_average=round(rated.rating_average, 2),
        rating_count=rated.rating_count,
    )


# ==================================================================== friends
@router.get("/friends", response_model=list[FriendOut])
async def list_friends(user: CurrentUser, db: DBSession) -> list[FriendOut]:
    repo = SocialRepository(db)
    me = user.telegram_id
    rows = await repo.list_friends(me)
    other_ids = [f.friend_id if f.user_id == me else f.user_id for f in rows]
    users = await repo.users_by_ids(other_ids)
    unread = await repo.unread_by_sender(me)

    out: list[FriendOut] = []
    for f, oid in zip(rows, other_ids, strict=True):
        u = users.get(oid)
        if u is None:
            continue
        out.append(
            FriendOut(
                user=_card(u),
                since=f.accepted_at or f.created_at,
                unread_count=unread.get(oid, 0),
            )
        )
    return out


@router.get("/friends/requests", response_model=FriendRequestsOut)
async def list_friend_requests(user: CurrentUser, db: DBSession) -> FriendRequestsOut:
    repo = SocialRepository(db)
    me = user.telegram_id
    incoming, outgoing = await repo.list_requests(me)
    users = await repo.users_by_ids(
        [f.user_id for f in incoming] + [f.friend_id for f in outgoing]
    )
    return FriendRequestsOut(
        incoming=[
            FriendRequestOut(user=_card(users[f.user_id]), created_at=f.created_at)
            for f in incoming
            if f.user_id in users
        ],
        outgoing=[
            FriendRequestOut(user=_card(users[f.friend_id]), created_at=f.created_at)
            for f in outgoing
            if f.friend_id in users
        ],
    )


@router.post("/friends", response_model=FriendshipResult, status_code=status.HTTP_200_OK)
async def add_friend(
    payload: FriendRequestCreate, user: CurrentUser, db: DBSession
) -> FriendshipResult:
    """
    Send a friend request. If the other user already sent you one, you
    become friends immediately.
    """
    repo = SocialRepository(db)
    await _require_other(repo, user, payload.friend_id)
    await rate_limit(f"friend:{user.telegram_id}", max_requests=40, window_seconds=3600)

    f = await repo.request_friend(user.telegram_id, payload.friend_id)
    state = friendship_state(user.telegram_id, f)
    logger.info("friend_request", user=user.telegram_id, other=payload.friend_id, state=state)
    return FriendshipResult(user_id=payload.friend_id, friendship=state)  # type: ignore[arg-type]


@router.post("/friends/{user_id}/accept", response_model=FriendshipResult)
async def accept_friend(user_id: int, user: CurrentUser, db: DBSession) -> FriendshipResult:
    repo = SocialRepository(db)
    await _require_other(repo, user, user_id)
    f = await repo.accept(user.telegram_id, user_id)
    if f is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No pending request from this user")
    return FriendshipResult(user_id=user_id, friendship="friends")


@router.delete("/friends/{user_id}", response_model=FriendshipResult)
async def remove_friend(user_id: int, user: CurrentUser, db: DBSession) -> FriendshipResult:
    """Unfriend, cancel your request, or decline theirs."""
    repo = SocialRepository(db)
    await repo.remove(user.telegram_id, user_id)
    return FriendshipResult(user_id=user_id, friendship="none")


# ============================================================ direct messages
@router.get("/conversations", response_model=list[ConversationOut])
async def list_conversations(user: CurrentUser, db: DBSession) -> list[ConversationOut]:
    """Inbox: one row per conversation partner, newest first."""
    repo = SocialRepository(db)
    me = user.telegram_id
    convs = await repo.list_conversations(me)
    other_ids = [m.receiver_id if m.sender_id == me else m.sender_id for m, _ in convs]
    users = await repo.users_by_ids(other_ids)
    friends = await repo.friend_ids_among(me, other_ids)

    return [
        ConversationOut(
            user=_card(users[oid]),
            is_friend=oid in friends,
            last_message=MessageOut.model_validate(msg),
            unread_count=unread,
        )
        for (msg, unread), oid in zip(convs, other_ids, strict=True)
        if oid in users
    ]


@router.get("/conversations/{user_id}", response_model=MessageThread)
async def get_thread(
    user_id: int,
    user: CurrentUser,
    db: DBSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    before_id: Annotated[int | None, Query(ge=1)] = None,
) -> MessageThread:
    repo = SocialRepository(db)
    other = await _require_other(repo, user, user_id)
    messages, has_more = await repo.get_thread(user.telegram_id, user_id, limit, before_id)
    return MessageThread(
        user=await _profile(repo, user, other),
        messages=[MessageOut.model_validate(m) for m in messages],
        has_more=has_more,
    )


@router.post(
    "/conversations/{user_id}/messages",
    response_model=MessageOut,
    status_code=status.HTTP_201_CREATED,
)
async def send_message(
    user_id: int, payload: MessageCreate, user: CurrentUser, db: DBSession
) -> MessageOut:
    repo = SocialRepository(db)
    await _require_other(repo, user, user_id)
    await rate_limit(f"dm:{user.telegram_id}", max_requests=30, window_seconds=60)

    msg = await repo.send_message(user.telegram_id, user_id, payload.text)
    return MessageOut.model_validate(msg)


@router.post("/conversations/{user_id}/read", response_model=MarkReadResult)
async def mark_read(user_id: int, user: CurrentUser, db: DBSession) -> MarkReadResult:
    """Mark every message this user sent me as read (read receipts)."""
    repo = SocialRepository(db)
    return MarkReadResult(marked=await repo.mark_read(user.telegram_id, user_id))
