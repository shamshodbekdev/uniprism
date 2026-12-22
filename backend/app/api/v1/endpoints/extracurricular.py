"""Extracurricular Architect endpoint."""

import structlog
from fastapi import APIRouter, HTTPException, status

from app.api.v1.deps import CurrentUser, DBSession
from app.core.constants import COST_EXTRACURRICULAR
from app.schemas.extracurricular import (
    ExtracurricularProject,
    ExtracurricularRequest,
    ExtracurricularResponse,
)
from app.services.billing import charge, ensure_affordable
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
    """Generate project ideas. Costs COST_EXTRACURRICULAR coins (currently free)."""
    ensure_affordable(user, COST_EXTRACURRICULAR)

    service = ExtracurricularService()
    try:
        result = await service.design(payload)
    except ExtracurricularServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)
        ) from exc

    await charge(
        db,
        user,
        COST_EXTRACURRICULAR,
        reason="EXTRACURRICULAR",
        external_id=f"ec_{payload.major[:32]}",
    )

    return ExtracurricularResponse(
        projects=[ExtracurricularProject(**p) for p in result["projects"]],
        positioning_tip=result["positioning_tip"],
        coins_spent=COST_EXTRACURRICULAR,
        remaining_balance=user.coin_balance,
    )
