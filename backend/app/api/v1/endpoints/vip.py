"""VIP plan features: status, exclusive materials, 1-on-1 support link.

Everything except GET /vip (the status, also shown to non-VIP users as an
upsell) needs an active VIP plan: 403 otherwise.
"""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from app.api.v1.deps import CurrentUser, DBSession
from app.core.config import settings
from app.data.vip_materials import VIP_CUE_CARDS
from app.models.user import User
from app.repositories.sample_essay import SampleEssayRepository
from app.schemas.sample_essay import SampleEssayDetail, SampleEssayListItem
from app.services import premium

router = APIRouter()

# Scenario keys of VIP-only UniSpeak sessions (prompts/unispeak.py vip_only).
MENTOR_SCENARIO = "daily_mentor"
# Features in early access for VIP users before general release. Empty: no
# feature is in early access right now.
EARLY_ACCESS_FEATURES: tuple[str, ...] = ()


class VipStatus(BaseModel):
    is_vip: bool
    plan: str
    expires_at: str | None
    support_url: str | None  # only for VIP users
    mentor_scenario: str
    early_access: list[str]


class CueCard(BaseModel):
    id: str
    topic: str
    points: list[str]
    explain: str
    plan: list[str]
    phrases: list[str]
    part3: list[str]


class VipMaterials(BaseModel):
    cue_cards: list[CueCard]
    essays: list[SampleEssayListItem]


def require_vip(user: User) -> None:
    if not premium.is_vip(user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="VIP plan required")


@router.get("", response_model=VipStatus)
async def vip_status(user: CurrentUser) -> VipStatus:
    vip = premium.is_vip(user)
    plan = premium.user_plan(user)
    return VipStatus(
        is_vip=vip,
        plan=plan,
        expires_at=(
            user.subscription_expires_at.isoformat()
            if plan != premium.PLAN_FREE and user.subscription_expires_at
            else None
        ),
        support_url=settings.vip_support_url if vip else None,
        mentor_scenario=MENTOR_SCENARIO,
        early_access=list(EARLY_ACCESS_FEATURES) if vip else [],
    )


@router.get("/materials", response_model=VipMaterials)
async def vip_materials(
    user: CurrentUser,
    db: DBSession,
    limit: Annotated[int, Query(ge=1, le=50)] = 50,
) -> VipMaterials:
    require_vip(user)
    essays, _ = await SampleEssayRepository(db).list_essays(vip_only=True, limit=limit)
    return VipMaterials(
        cue_cards=[CueCard(**c) for c in VIP_CUE_CARDS],
        essays=[SampleEssayListItem.model_validate(e) for e in essays],
    )


@router.get("/essays/{essay_id}", response_model=SampleEssayDetail)
async def vip_essay(essay_id: int, user: CurrentUser, db: DBSession) -> SampleEssayDetail:
    require_vip(user)
    repo = SampleEssayRepository(db)
    essay = await repo.get_by_id(essay_id, vip=True)
    if essay is None:
        raise HTTPException(status_code=404, detail="Essay not found")
    await repo.increment_view(essay)
    return SampleEssayDetail.model_validate(essay)
