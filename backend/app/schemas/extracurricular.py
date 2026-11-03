"""Extracurricular Architect schemas."""

from typing import Literal

from pydantic import BaseModel, Field


class ExtracurricularRequest(BaseModel):
    """Request body for POST /extracurricular/design."""

    interests: str = Field(..., min_length=3, max_length=500)
    major: str = Field(..., min_length=2, max_length=100)
    hours_per_week: int = Field(5, ge=1, le=40)
    budget: Literal["none", "low", "medium", "high"] = "low"
    country: str = Field("Uzbekistan", max_length=100)
    grade: str = Field("11th grade", max_length=50)


class ExtracurricularProject(BaseModel):
    title: str
    summary: str
    impact: str
    steps: list[str]
    resources: list[str]
    timeline_days: int = Field(..., ge=7, le=365)
    difficulty: Literal["easy", "medium", "hard"]


class ExtracurricularResponse(BaseModel):
    """Response from POST /extracurricular/design."""

    projects: list[ExtracurricularProject]
    positioning_tip: str
    coins_spent: int
    remaining_balance: int
