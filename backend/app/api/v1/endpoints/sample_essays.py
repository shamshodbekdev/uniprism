"""Sample essays endpoints — public, read-only."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status

from app.api.v1.deps import DBSession
from app.repositories.sample_essay import SampleEssayRepository
from app.schemas.sample_essay import (
    SampleEssayDetail,
    SampleEssayListResponse,
)

router = APIRouter(prefix="/sample-essays", tags=["Sample Essays"])


@router.get("", response_model=SampleEssayListResponse)
async def list_sample_essays(
    db: DBSession,
    category: Annotated[str | None, Query(max_length=64)] = None,
    university: Annotated[str | None, Query(max_length=128)] = None,
    search: Annotated[str | None, Query(max_length=128)] = None,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> SampleEssayListResponse:
    repo = SampleEssayRepository(db)
    items, total = await repo.list_essays(
        category=category,
        university=university,
        search=search,
        offset=offset,
        limit=limit,
    )
    return SampleEssayListResponse(
        items=items,
        total=total,
        offset=offset,
        limit=limit,
    )


@router.get("/categories", response_model=list[str])
async def list_categories(db: DBSession) -> list[str]:
    repo = SampleEssayRepository(db)
    return await repo.list_categories()


@router.get("/universities", response_model=list[str])
async def list_universities(db: DBSession) -> list[str]:
    repo = SampleEssayRepository(db)
    return await repo.list_universities()


@router.get("/{essay_id}", response_model=SampleEssayDetail)
async def get_sample_essay(essay_id: int, db: DBSession) -> SampleEssayDetail:
    repo = SampleEssayRepository(db)
    essay = await repo.get_by_id(essay_id)
    if essay is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sample essay not found",
        )
    await repo.increment_view(essay)
    return essay
