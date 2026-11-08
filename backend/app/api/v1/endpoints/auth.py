"""
Authentication endpoints — Telegram initData verification.
"""

from datetime import UTC, datetime

from fastapi import APIRouter, BackgroundTasks, Request, status

from app.api.v1.deps import DBSession, ensure_not_banned
from app.core.config import settings
from app.core.rate_limit import client_key, rate_limit
from app.core.security import (
    create_access_token,
    create_refresh_token,
    verify_telegram_init_data,
)
from app.repositories.user import UserRepository
from app.schemas.auth import TelegramLoginRequest, TelegramLoginResponse
from app.schemas.user import UserPublic
from app.services import user_alerts
from app.services.referral_service import ReferralService, complete_pending_referral
from app.utils.users import clean_photo_url

router = APIRouter()


@router.post(
    "/telegram",
    response_model=TelegramLoginResponse,
    status_code=status.HTTP_200_OK,
    summary="Authenticate via Telegram WebApp",
)
async def telegram_login(
    payload: TelegramLoginRequest,
    db: DBSession,
    request: Request,
    background_tasks: BackgroundTasks,
) -> TelegramLoginResponse:
    """Verify Telegram initData and issue JWT tokens."""
    # Rate limit: 10 requests / minute / IP
    await rate_limit(client_key(request, "auth"), max_requests=10, window_seconds=60)

    verified = verify_telegram_init_data(payload.init_data)
    tg_user = verified["user"]

    telegram_id = int(tg_user.get("id", 0))
    username = tg_user.get("username")
    first_name = tg_user.get("first_name", "")
    last_name = tg_user.get("last_name", "")
    full_name = f"{first_name} {last_name}".strip() or None
    language_code = tg_user.get("language_code")
    # photo_url is part of the HMAC-signed `user` object (same data the client
    # sees as initDataUnsafe.user), so it is trusted. Telegram omits it when the
    # user hides their photo — in that case we clear the stored one.
    photo_url = clean_photo_url(tg_user.get("photo_url"))

    repo = UserRepository(db)
    user, created = await repo.get_or_create(
        telegram_id=telegram_id,
        username=username,
        full_name=full_name,
        language_code=language_code,
        photo_url=photo_url,
    )

    if created:
        # Sent only once this request's commit is visible (never on rollback).
        user_alerts.schedule_new_user_alert(
            telegram_id, full_name, username, wait_for_commit=True
        )
    else:
        await repo.update_profile(
            user,
            username=username,
            # Keep a name the user chose in Settings; otherwise mirror Telegram.
            full_name=None if user.full_name_customized else full_name,
            language_code=language_code,
            photo_url=photo_url,
            clear_photo=photo_url is None,
        )
        # Invited user came back — if they've joined the channel since, pay the
        # inviter. Runs after the response (Bot API call must not slow login).
        if await ReferralService(db).has_pending(telegram_id):
            background_tasks.add_task(complete_pending_referral, telegram_id)

    ensure_not_banned(user)
    user.last_active_at = datetime.now(UTC)

    access_token = create_access_token(subject=telegram_id)
    refresh_token = create_refresh_token(subject=telegram_id)

    return TelegramLoginResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.jwt_access_token_expire_minutes * 60,
        user=UserPublic.model_validate(user),
    )
