"""
Essay Audit endpoints.

POST /essay/audit   — analyze an essay with Gemini
GET  /essay/history — list user's past audits
"""

import structlog
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import desc, select

from app.api.v1.deps import CurrentUser, DBSession
from app.core.constants import COST_ESSAY_AUDIT
from app.models.essay import EssayAudit
from app.schemas.essay import (
    EssayAuditRequest,
    EssayAuditResponse,
    EssayHistoryItem,
    EssayHistoryResponse,
)
from app.services.billing import charge, ensure_affordable
from app.services.essay_service import EssayService, EssayServiceError

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.post(
    "/audit",
    response_model=EssayAuditResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyze an essay with Gemini AI",
)
async def audit_essay(
    payload: EssayAuditRequest,
    user: CurrentUser,
    db: DBSession,
) -> EssayAuditResponse:
    """Analyze an essay. Costs COST_ESSAY_AUDIT coins."""
    ensure_affordable(user, COST_ESSAY_AUDIT)

    service = EssayService()

    try:
        result = await service.analyze(payload)
    except EssayServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    # Save to DB
    audit = service.build_model(user.telegram_id, payload, result)
    db.add(audit)
    await db.flush()
    await db.refresh(audit)

    # Deduct coins
    await charge(db, user, COST_ESSAY_AUDIT, reason="ESSAY_AUDIT", external_id=f"essay_{audit.id}")

    return EssayAuditResponse(
        id=str(audit.id),
        overall_score=result["overall_score"],
        hook_score=result["hook_score"],
        show_dont_tell_score=result["show_dont_tell_score"],
        cliche_score=result["cliche_score"],
        reflection_score=result["reflection_score"],
        critical_flaws=result["critical_flaws"],
        actionable_tips=result["actionable_tips"],
        strengths=result["strengths"],
        coins_spent=COST_ESSAY_AUDIT,
        remaining_balance=user.coin_balance,
        created_at=audit.created_at,
    )


@router.get(
    "/history",
    response_model=EssayHistoryResponse,
    status_code=status.HTTP_200_OK,
    summary="List user's past essay audits",
)
async def get_history(
    user: CurrentUser,
    db: DBSession,
    limit: int = 20,
) -> EssayHistoryResponse:
    """Return the user's recent essay audits."""
    stmt = (
        select(EssayAudit)
        .where(EssayAudit.telegram_id == user.telegram_id)
        .order_by(desc(EssayAudit.created_at))
        .limit(limit)
    )
    result = await db.execute(stmt)
    audits = result.scalars().all()

    return EssayHistoryResponse(
        items=[
            EssayHistoryItem(
                id=str(a.id),
                overall_score=a.overall_score,
                created_at=a.created_at,
            )
            for a in audits
        ],
        total=len(audits),
    )
