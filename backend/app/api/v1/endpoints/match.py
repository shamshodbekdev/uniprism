"""Match Assessment endpoint."""

import structlog
from fastapi import APIRouter, HTTPException, status

from app.api.v1.deps import CurrentUser, DBSession
from app.core.constants import COST_MATCH_ASSESSMENT
from app.schemas.match import (
    MatchAssessmentRequest,
    MatchAssessmentResponse,
    MatchDimensions,
)
from app.services.billing import charge, ensure_affordable
from app.services.match_service import (
    DISCLAIMER,
    MatchService,
    MatchServiceError,
)

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.post(
    "/assess",
    response_model=MatchAssessmentResponse,
    status_code=status.HTTP_200_OK,
    summary="Assess student profile for a target university",
)
async def assess_profile(
    payload: MatchAssessmentRequest,
    user: CurrentUser,
    db: DBSession,
) -> MatchAssessmentResponse:
    """Evaluate profile strength. Costs COST_MATCH_ASSESSMENT coins."""
    ensure_affordable(user, COST_MATCH_ASSESSMENT)

    service = MatchService()
    try:
        result = await service.assess(payload)
    except MatchServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    await charge(
        db,
        user,
        COST_MATCH_ASSESSMENT,
        reason="MATCH_RATE",
        external_id=f"match_{payload.target_university[:32]}",
    )

    from datetime import UTC, datetime

    return MatchAssessmentResponse(
        id=f"match_{user.telegram_id}_{int(datetime.now(UTC).timestamp())}",
        target_university=payload.target_university,
        overall_score=result["overall_score"],
        category=result["category"],
        dimensions=MatchDimensions(**result["dimensions"]),
        strengths=result["strengths"],
        gaps=result["gaps"],
        actionable_tips=result["actionable_tips"],
        disclaimer=DISCLAIMER,
        coins_spent=COST_MATCH_ASSESSMENT,
        remaining_balance=user.coin_balance,
        created_at=datetime.now(UTC),
    )
