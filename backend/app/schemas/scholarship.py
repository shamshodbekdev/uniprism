"""Scholarship Matcher schemas."""

from typing import Literal

from pydantic import BaseModel, Field


class ScholarshipMatchRequest(BaseModel):
    """Request body for POST /scholarship/match."""

    country: str = Field("Uzbekistan", max_length=100)
    level: Literal["bachelor", "master", "phd", "any"] = "bachelor"
    gpa: float = Field(..., ge=0, le=4.0)
    ielts: float | None = Field(None, ge=0, le=9)
    sat_total: int | None = Field(None, ge=400, le=1600)
    field: str = Field("any", max_length=100)


class ScholarshipMatch(BaseModel):
    """Single matched scholarship."""

    id: str
    name: str
    country: str
    level: str
    amount_usd: int | str
    deadline: str
    link: str
    description: str
    eligible: bool
    match_score: int = Field(..., ge=0, le=100)
    reason: str


class ScholarshipMatchResponse(BaseModel):
    """Response from POST /scholarship/match."""

    matches: list[ScholarshipMatch]
    total_candidates: int
    coins_spent: int
    remaining_balance: int
