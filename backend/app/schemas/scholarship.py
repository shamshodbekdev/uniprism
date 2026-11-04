"""Scholarship Matcher schemas."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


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


# ============ Universities & portfolios ============


class UniversityOut(BaseModel):
    """University as returned to the frontend."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    qs_rank: int | None = None
    name: str
    country: str
    city: str | None = None
    founded: int | None = None
    type: str | None = None
    fields: str | None = None
    famous_for: str | None = None
    admission_requirements: str | None = None
    language_requirements: str | None = None
    tuition: str | None = None
    financial_aid: str | None = None
    international_opportunities: str | None = None
    additional: str | None = None
    website: str | None = None
    images: list[str] = Field(default_factory=list)
    logo_url: str | None = None
    description: str | None = None


class UniversityListResponse(BaseModel):
    universities: list[UniversityOut]
    total: int
    page: int
    page_size: int


class PortfolioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    university_id: int
    student_name: str
    avatar_url: str | None = None
    major: str
    degree_level: str
    graduation_year: int | None = None
    gpa: float | None = None
    sat_total: int | None = None
    ielts: float | None = None
    toefl: int | None = None
    extracurriculars: list[str] = Field(default_factory=list)
    awards: list[str] = Field(default_factory=list)
    essay_excerpt: str | None = None
    advice: str | None = None
    scholarship_name: str | None = None
    scholarship_amount: int | None = None


class PortfolioListResponse(BaseModel):
    portfolios: list[PortfolioOut]
    total: int
