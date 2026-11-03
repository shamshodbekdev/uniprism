"""Match Assessment schemas."""

from datetime import datetime

from pydantic import BaseModel, Field


class MatchAssessmentRequest(BaseModel):
    """Request body for POST /match/assess."""

    target_university: str = Field(..., min_length=2, max_length=200)
    sat_total: int | None = Field(None, ge=400, le=1600)
    sat_math: int | None = Field(None, ge=200, le=800)
    sat_ebrw: int | None = Field(None, ge=200, le=800)
    ielts: float | None = Field(None, ge=0, le=9)
    toefl: int | None = Field(None, ge=0, le=120)
    gpa: float = Field(..., ge=0, le=4.0)
    extracurriculars: list[str] = Field(default_factory=list, max_length=20)
    intended_major: str | None = Field(None, max_length=100)
    country: str = Field("Uzbekistan", max_length=100)


class MatchDimensions(BaseModel):
    academic: int = Field(..., ge=0, le=100)
    tests: int = Field(..., ge=0, le=100)
    extracurriculars: int = Field(..., ge=0, le=100)
    awards: int = Field(..., ge=0, le=100)
    research: int = Field(..., ge=0, le=100)
    fit: int = Field(..., ge=0, le=100)


class MatchAssessmentResponse(BaseModel):
    """Response from POST /match/assess."""

    id: str
    target_university: str
    overall_score: int = Field(..., ge=0, le=100)
    category: str
    dimensions: MatchDimensions
    strengths: list[str]
    gaps: list[str]
    actionable_tips: list[str]
    disclaimer: str
    coins_spent: int
    remaining_balance: int
    created_at: datetime
