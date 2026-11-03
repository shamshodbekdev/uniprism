"""
Referral endpoints.

Business rules live in app.services.referral_service (shared with the bot).
"""

from fastapi import APIRouter, BackgroundTasks, HTTPException, status

from app.api.v1.deps import CurrentUser, DBSession
from app.core.config import settings
from app.core.constants import REWARD_REFERRAL
from app.core.rate_limit import rate_limit
from app.models.referral import ReferralSource, ReferralStatus
from app.repositories.referral import ReferralRepository
from app.schemas.referral import (
    ApplyReferralRequest,
    ApplyReferralResponse,
    ReferralStats,
    ReferredFriend,
)
from app.services.referral_service import (
    ReferralError,
    ReferralService,
    notify_inviter,
    referral_code_for,
    referral_link_for,
)
from app.utils.users import display_name

router = APIRouter()


@router.get(
    "",
    response_model=ReferralStats,
    status_code=status.HTTP_200_OK,
    summary="Referral link, stats and the list of invited friends",
)
async def get_referral_stats(user: CurrentUser, db: DBSession) -> ReferralStats:
    rows = await ReferralRepository(db).list_for_inviter(user.telegram_id)

    referrals = [
        ReferredFriend(
            telegram_id=invitee.telegram_id,
            display_name=display_name(invitee),
            username=invitee.username,
            photo_url=invitee.photo_url,
            status=ref.status,
            reward_amount=ref.reward_amount,
            invited_at=ref.created_at,
            completed_at=ref.completed_at,
        )
        for ref, invitee in rows
    ]
    completed = [r for r in referrals if r.status == ReferralStatus.COMPLETED]
    link = referral_link_for(user.telegram_id)

    return ReferralStats(
        referral_code=referral_code_for(user.telegram_id),
        referral_link=link,
        share_text=(
            "Join me on UniPrism — the AI admissions assistant for essays, "
            "scholarships and university matching!"
        ),
        coins_per_referral=REWARD_REFERRAL,
        coin_balance=user.coin_balance,
        channel_username=settings.telegram_channel_username,
        invited_count=len(referrals),
        completed_count=len(completed),
        pending_count=len(referrals) - len(completed),
        total_earned=sum(r.reward_amount for r in completed),
        referrals=referrals,
    )


@router.post(
    "/apply",
    response_model=ApplyReferralResponse,
    status_code=status.HTTP_200_OK,
    summary="Apply an inviter's referral code (new users only)",
)
async def apply_referral(
    payload: ApplyReferralRequest,
    user: CurrentUser,
    db: DBSession,
    background_tasks: BackgroundTasks,
) -> ApplyReferralResponse:
    """
    Bind the current user to the inviter behind `referral_code`.

    - Own code, invalid code, unknown inviter, circular invites → rejected
    - Only accounts created within the last 72h may apply a code
    - A user can be referred once; re-applying the *same* code is idempotent
    - The inviter is paid +25 coins once this user has joined the channel
    """
    await rate_limit(f"referral_apply:{user.telegram_id}", max_requests=10, window_seconds=60)

    service = ReferralService(db)
    try:
        result = await service.apply(user, payload.referral_code, source=ReferralSource.WEBAPP)
    except ReferralError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    completion = await service.try_complete(user.telegram_id)
    if completion is not None:
        background_tasks.add_task(notify_inviter, completion)

    inviter_name = display_name(result.inviter)
    is_completed = result.referral.status == ReferralStatus.COMPLETED or completion is not None
    if is_completed:
        message = f"{inviter_name} received +{REWARD_REFERRAL} coins for inviting you."
    else:
        message = (
            f"{inviter_name} will receive +{REWARD_REFERRAL} coins once you join "
            f"{settings.telegram_channel_username}."
        )

    return ApplyReferralResponse(
        success=True,
        message=message,
        status=ReferralStatus.COMPLETED if is_completed else ReferralStatus.PENDING,
        already_applied=not result.created,
        inviter_id=result.inviter.telegram_id,
        inviter_name=inviter_name,
        reward_amount=REWARD_REFERRAL,
        reward_granted=completion.reward if completion else 0,
        channel_username=settings.telegram_channel_username,
    )
