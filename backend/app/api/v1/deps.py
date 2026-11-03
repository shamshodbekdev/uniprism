"""
Shared FastAPI dependencies.
"""

from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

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

    return user


DBSession = Annotated[AsyncSession, Depends(get_db)]
CurrentUserID = Annotated[int, Depends(get_current_user_id)]
CurrentUser = Annotated[User, Depends(get_current_user)]
