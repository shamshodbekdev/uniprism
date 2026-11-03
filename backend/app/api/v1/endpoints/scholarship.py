"""Scholarship Matcher endpoint."""

import structlog
from fastapi import APIRouter, HTTPException, status

from app.api.v1.deps import CurrentUser, DBSession
from app.core.constants import COST_SCHOLARSHIP_MATCH
from app.repositories.transaction import TransactionRepository
from app.repositories.user import UserRepository
from app.schemas.scholarship import (
    ScholarshipMatchRequest,
    ScholarshipMatchResponse,
)
from app.services.scholarship_service import (
    ScholarshipService,
    ScholarshipServiceError,
)

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.post(
    "/match",
    response_model=ScholarshipMatchResponse,
    status_code=status.HTTP_200_OK,
    summary="Find best scholarships for the student profile",
)
async def match_scholarships(
    payload: ScholarshipMatchRequest,
    user: CurrentUser,
    db: DBSession,
) -> ScholarshipMatchResponse:
    """Match student profile to scholarships. Costs 20 coins."""
    if user.coin_balance < COST_SCHOLARSHIP_MATCH:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Insufficient coins. Need {COST_SCHOLARSHIP_MATCH}.",
        )

    service = ScholarshipService()
    try:
        matches, total = await service.match(payload)
    except ScholarshipServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    user_repo = UserRepository(db)
    tx_repo = TransactionRepository(db)
    await user_repo.add_coins(user, -COST_SCHOLARSHIP_MATCH)
    await tx_repo.create(
        telegram_id=user.telegram_id,
        amount=-COST_SCHOLARSHIP_MATCH,
        reason="GRANT_LIST",
        external_id=f"scholarship_{payload.level}",
    )

    return ScholarshipMatchResponse(
        matches=matches,
        total_candidates=total,
        coins_spent=COST_SCHOLARSHIP_MATCH,
        remaining_balance=user.coin_balance,
    )
