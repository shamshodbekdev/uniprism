"""Scholarship Matcher endpoint."""

from typing import Annotated

import structlog
from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, or_, select

from app.api.v1.deps import CurrentUser, DBSession
from app.core.constants import COST_SCHOLARSHIP_MATCH
from app.models.portfolio import Portfolio
from app.models.university import University
from app.repositories.transaction import TransactionRepository
from app.repositories.user import UserRepository
from app.schemas.scholarship import (
    PortfolioListResponse,
    PortfolioOut,
    ScholarshipMatchRequest,
    ScholarshipMatchResponse,
    UniversityListResponse,
    UniversityOut,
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


# ============ Universities (public, read-only, free) ============


@router.get("/universities", response_model=UniversityListResponse)
async def list_universities(
    db: DBSession,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    country: Annotated[str | None, Query(max_length=64)] = None,
    search: Annotated[str | None, Query(max_length=128)] = None,
) -> UniversityListResponse:
    """List universities ordered by QS rank, with optional search/country filter."""
    filters = []
    if country:
        filters.append(University.country == country)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                University.name.ilike(pattern),
                University.country.ilike(pattern),
                University.city.ilike(pattern),
            )
        )

    total = (
        await db.execute(select(func.count()).select_from(University).where(*filters))
    ).scalar_one()
    rows = (
        await db.execute(
            select(University)
            .where(*filters)
            .order_by(University.qs_rank.asc().nulls_last(), University.name)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).scalars().all()

    return UniversityListResponse(
        universities=[UniversityOut.model_validate(u) for u in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/universities/{university_id}", response_model=UniversityOut)
async def get_university(university_id: int, db: DBSession) -> UniversityOut:
    uni = await db.get(University, university_id)
    if uni is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="University not found")
    return UniversityOut.model_validate(uni)


@router.get(
    "/universities/{university_id}/portfolios", response_model=PortfolioListResponse
)
async def list_university_portfolios(
    university_id: int, db: DBSession
) -> PortfolioListResponse:
    if await db.get(University, university_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="University not found")
    rows = (
        await db.execute(
            select(Portfolio)
            .where(Portfolio.university_id == university_id)
            .order_by(Portfolio.id)
        )
    ).scalars().all()
    return PortfolioListResponse(
        portfolios=[PortfolioOut.model_validate(p) for p in rows], total=len(rows)
    )
