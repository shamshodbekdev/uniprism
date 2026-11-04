"""
Faculty Connect endpoints.

POST /faculty/search — find professors + papers + cold emails.
"""

import structlog
from fastapi import APIRouter, HTTPException, status

from app.api.v1.deps import CurrentUser, DBSession
from app.core.constants import COST_FACULTY_CONNECT
from app.schemas.faculty import (
    FacultySearchRequest,
    FacultySearchResponse,
)
from app.services.billing import charge, ensure_affordable
from app.services.faculty_service import FacultyService, FacultyServiceError

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.post(
    "/search",
    response_model=FacultySearchResponse,
    status_code=status.HTTP_200_OK,
    summary="Find professors + cold emails for a research topic",
)
async def search_faculty(
    payload: FacultySearchRequest,
    user: CurrentUser,
    db: DBSession,
) -> FacultySearchResponse:
    """
    Find professors working on a topic and generate cold emails.

    Costs COST_FACULTY_CONNECT coins per search (currently free).
    """
    # 1. Check balance
    ensure_affordable(user, COST_FACULTY_CONNECT)

    # 2. Run service
    try:
        service = FacultyService()
        matches = await service.search(payload)
    except FacultyServiceError as exc:
        logger.warning("faculty_search_failed", error=str(exc), topic=payload.topic)
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.error("faculty_search_unexpected", error=str(exc), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Faculty search failed. Please try again later.",
        ) from exc

    # 3. Charge coins
    await charge(
        db,
        user,
        COST_FACULTY_CONNECT,
        reason="FACULTY_CONNECT",
        external_id=f"faculty_{payload.topic[:32]}",
    )

    return FacultySearchResponse(
        topic=payload.topic,
        matches=matches,
        coins_spent=COST_FACULTY_CONNECT,
        remaining_balance=user.coin_balance,
    )
