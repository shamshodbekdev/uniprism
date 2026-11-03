"""
DEV-ONLY auth endpoint.

Auto-creates a user and returns a JWT.
BLOCKED in production (APP_ENV != development).
"""

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.api.v1.deps import DBSession
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
)
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.auth import TelegramLoginResponse
from app.schemas.user import UserPublic

router = APIRouter()


class DevLoginRequest(BaseModel):
    telegram_id: int = 123456


@router.post("/dev-login", response_model=TelegramLoginResponse)
async def dev_login(
    payload: DevLoginRequest,
    db: DBSession,
) -> TelegramLoginResponse:
    """DEV ONLY — instant login without Telegram. Blocked in production."""
    if settings.app_env != "development":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Dev login is disabled in production.",
        )

    repo = UserRepository(db)
    user = await repo.get_by_id(payload.telegram_id)

    if user is None:
        user = User(
            telegram_id=payload.telegram_id,
            username=f"dev_{payload.telegram_id}",
            full_name="Student",
            coin_balance=1000,
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)

    access_token = create_access_token(subject=user.telegram_id)
    refresh_token = create_refresh_token(subject=user.telegram_id)

    return TelegramLoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        token_type="bearer",  # noqa: S106
        expires_in=settings.jwt_access_token_expire_minutes * 60,
        user=UserPublic.model_validate(user),
    )
