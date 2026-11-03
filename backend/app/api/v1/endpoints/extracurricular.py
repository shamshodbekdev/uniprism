"""Extracurricular Architect endpoint."""

import structlog
from fastapi import APIRouter, HTTPException, status

from app.api.v1.deps import CurrentUser, DBSession
from app.core.constants import COST_EXTRACURRICULAR
from app.repositories.transaction import TransactionRepository
from app.repositories.user import UserRepository
from app.schemas.extracurricular import (
    ExtracurricularProject,
    ExtracurricularRequest,
    ExtracurricularResponse,
)
from app.services.extracurricular_service import (
    ExtracurricularService,
    ExtracurricularServiceError,
)

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.post(
    "/design",
    response_model=ExtracurricularResponse,
    status_code=status.HTTP_200_OK,
    summary="Design 3 extracurricular projects for the student",
)
async def design_projects(
    payload: ExtracurricularRequest,
    user: CurrentUser,
    db: DBSession,
) -> ExtracurricularResponse:
    """Generate project ideas. Costs 15 coins."""
    if user.coin_balance < COST_EXTRACURRICULAR:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Insufficient coins. Need {COST_EXTRACURRICULAR}.",
        )

    service = ExtracurricularService()
    try:
        result = await service.design(payload)
    except ExtracurricularServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    user_repo = UserRepository(db)
    tx_repo = TransactionRepository(db)
    await user_repo.add_coins(user, -COST_EXTRACURRICULAR)
    await tx_repo.create(
        telegram_id=user.telegram_id,
        amount=-COST_EXTRACURRICULAR,
        reason="EXTRACURRICULAR",
        external_id=f"ec_{payload.major[:32]}",
    )

    return ExtracurricularResponse(
        projects=[ExtracurricularProject(**p) for p in result["projects"]],
        positioning_tip=result["positioning_tip"],
        coins_spent=COST_EXTRACURRICULAR,
        remaining_balance=user.coin_balance,
    )
