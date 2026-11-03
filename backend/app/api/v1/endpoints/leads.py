"""
Lead endpoints — B2B funnel capture.
"""

from fastapi import APIRouter, status

from app.api.v1.deps import CurrentUser, DBSession
from app.repositories.lead import LeadRepository
from app.schemas.lead import LeadCreateRequest, LeadListResponse, LeadPublic

router = APIRouter()


@router.post(
    "",
    response_model=LeadPublic,
    status_code=status.HTTP_201_CREATED,
    summary="Create a B2B lead",
)
async def create_lead(
    payload: LeadCreateRequest,
    user: CurrentUser,
    db: DBSession,
) -> LeadPublic:
    """Capture a B2B lead (essay mentor, SAT intensive, etc.)."""
    repo = LeadRepository(db)
    lead = await repo.create(
        telegram_id=user.telegram_id,
        interest_type=payload.interest_type,
        full_name=payload.full_name or user.full_name,
        phone=payload.phone or user.phone_number,
        source=payload.source,
    )
    return LeadPublic.model_validate(lead)


@router.get(
    "",
    response_model=LeadListResponse,
    status_code=status.HTTP_200_OK,
    summary="List my leads",
)
async def list_my_leads(
    user: CurrentUser,
    db: DBSession,
) -> LeadListResponse:
    """Return all leads created by the current user."""
    repo = LeadRepository(db)
    items = await repo.list_by_user(user.telegram_id)
    total = await repo.count_by_user(user.telegram_id)

    return LeadListResponse(
        items=[LeadPublic.model_validate(lead) for lead in items],
        total=total,
    )
