"""
User endpoints.
"""

from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, status

from app.api.v1.deps import CurrentUser, DBSession
from app.core.logging import get_logger
from app.core.rate_limit import rate_limit
from app.repositories.user import UserRepository
from app.schemas.user import UserDeleteRequest, UserPublic, UserUpdateMe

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
    await UserRepository(db).delete_account(telegram_id)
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
