"""
User endpoints.
"""

from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from app.api.v1.deps import CurrentUser, DBSession
from app.api.v1.endpoints.social import card as social_card
from app.core.config import settings
from app.core.logging import get_logger
from app.core.rate_limit import rate_limit
from app.models.social import FriendshipStatus
from app.repositories.social import SocialRepository, friendship_state
from app.repositories.user import UserRepository
from app.schemas.social import FriendQrOut, QrFriendResult
from app.schemas.user import UserDeleteRequest, UserPublic, UserUpdateMe
from app.services import user_alerts
from app.services.referral_service import friend_link_for

router = APIRouter()
logger = get_logger(__name__)

RECEIPTS_DIR = Path("uploads/receipts")


@router.get(
    "/me",
    response_model=UserPublic,
    status_code=status.HTTP_200_OK,
    summary="Get current user profile",
)
async def get_me(user: CurrentUser) -> UserPublic:
    """Return the authenticated user's profile."""
    return UserPublic.model_validate(user)


@router.get(
    "/me/qr",
    response_model=FriendQrOut,
    summary="Link encoded in the current user's add-friend QR code",
)
async def get_my_qr(user: CurrentUser) -> FriendQrOut:
    base = settings.twa_url.rstrip("/")
    return FriendQrOut(
        telegram_id=user.telegram_id,
        url=friend_link_for(user.telegram_id),
        web_url=f"{base}/add-friend/{user.telegram_id}",
    )


@router.post(
    "/add-friend/{telegram_id}",
    response_model=QrFriendResult,
    summary="Send a friend request to the owner of a scanned QR code",
)
async def add_friend_by_qr(telegram_id: int, user: CurrentUser, db: DBSession) -> QrFriendResult:
    """
    Idempotent: scanning the same code twice never creates a second row.
    If the scanned user had already sent *us* a request, this accepts it
    (same rule as POST /social/friends).
    """
    me = user.telegram_id
    if telegram_id == me:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "That's your own QR code")

    repo = SocialRepository(db)
    other = await repo.get_user(telegram_id)
    if other is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")

    card = social_card(other)
    existing = await repo.get_friendship(me, telegram_id)
    if existing is not None and existing.status == FriendshipStatus.ACCEPTED:
        return QrFriendResult(message="Already friends", user=card, friendship="friends")
    if existing is not None and existing.user_id == me:
        return QrFriendResult(
            message="Request already sent", user=card, friendship="pending_outgoing"
        )

    await rate_limit(f"friend:{me}", max_requests=40, window_seconds=3600)
    f = await repo.request_friend(me, telegram_id)
    state = friendship_state(me, f)
    logger.info("friend_request_qr", user=me, other=telegram_id, state=state)
    message = "You are now friends!" if state == "friends" else "Friend request sent!"
    return QrFriendResult(message=message, user=card, friendship=state)  # type: ignore[arg-type]


@router.patch(
    "/me",
    response_model=UserPublic,
    status_code=status.HTTP_200_OK,
    summary="Update current user's name and notification preferences",
)
async def update_me(
    payload: UserUpdateMe,
    user: CurrentUser,
    db: DBSession,
) -> UserPublic:
    """Partial update — only fields present in the body are changed."""
    await rate_limit(f"user_update:{user.telegram_id}", max_requests=30, window_seconds=60)

    repo = UserRepository(db)
    updated = await repo.update_settings(
        user,
        full_name=payload.full_name,
        notify_push=payload.notify_push,
        notify_deadlines=payload.notify_deadlines,
        notify_email=payload.notify_email,
    )
    return UserPublic.model_validate(updated)


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Permanently delete the current user's account and data",
)
async def delete_me(
    payload: UserDeleteRequest,
    user: CurrentUser,
    db: DBSession,
    background_tasks: BackgroundTasks,
) -> None:
    """
    Irreversible. Requires `{"confirm": "DELETE"}` in the body so a stray
    request can't wipe an account.
    """
    await rate_limit(f"user_delete:{user.telegram_id}", max_requests=3, window_seconds=60)

    telegram_id = user.telegram_id
    full_name = user.full_name
    await UserRepository(db).delete_account(telegram_id)
    # Admin "left" alert, sent only once the deletion has been committed.
    user_alerts.schedule_account_deleted_alert(telegram_id, full_name)
    # Files are removed after the response, i.e. after get_db() has committed,
    # so a failed commit never leaves an account whose receipts are gone.
    background_tasks.add_task(_remove_user_files, telegram_id)
    logger.info("account_deleted", telegram_id=telegram_id)


def _remove_user_files(telegram_id: int) -> None:
    """Uploaded payment receipts are named "<telegram_id>_<random>.<ext>"."""
    if not RECEIPTS_DIR.is_dir():
        return
    for f in RECEIPTS_DIR.glob(f"{telegram_id}_*"):
        try:
            f.unlink()
        except OSError:
            logger.warning("account_delete_file_failed", path=str(f))
