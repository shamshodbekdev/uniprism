"""
Shared FastAPI dependencies.
"""

from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.app_state import is_admin, is_maintenance
from app.core.security import decode_token
from app.db.session import get_db
from app.models.user import User
from app.repositories.user import UserRepository


async def get_current_user_id(
    authorization: Annotated[str | None, Header()] = None,
) -> int:
    """Extract user ID from JWT in the Authorization header."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization header",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization.removeprefix("Bearer ").strip()
    payload = decode_token(token)

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    return int(user_id)


async def get_current_user(
    db: Annotated[AsyncSession, Depends(get_db)],
    telegram_id: Annotated[int, Depends(get_current_user_id)],
) -> User:
    """Fetch the authenticated user from the DB."""
    repo = UserRepository(db)
    user = await repo.get_by_id(telegram_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    ensure_not_banned(user)
    if not is_admin(user.telegram_id) and await is_maintenance():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="UniPrism is under maintenance. Please try again shortly.",
        )

    # "Active today" statistic — at most one write per user every 5 minutes.
    now = datetime.now(UTC)
    if user.last_active_at is None or now - user.last_active_at > ACTIVITY_WRITE_INTERVAL:
        user.last_active_at = now
        # Flush now, before the endpoint runs: a pending UPDATE must not reach
        # a row the endpoint deletes in bulk (DELETE /users/me).
        await db.flush()

    return user


ACTIVITY_WRITE_INTERVAL = timedelta(minutes=5)


def ensure_not_banned(user: User) -> None:
    if user.is_banned:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account has been suspended.",
        )


DBSession = Annotated[AsyncSession, Depends(get_db)]
CurrentUserID = Annotated[int, Depends(get_current_user_id)]
CurrentUser = Annotated[User, Depends(get_current_user)]
