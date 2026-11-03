"""
Faculty Connect schemas.

Flow: topic -> OpenAlex experts -> Gemini analysis -> cold email.
"""

from pydantic import BaseModel, Field


class PaperSummary(BaseModel):
    """AI-generated summary of a professor's recent paper."""

    title: str = Field(..., description="Paper title")
    year: int | None = Field(None, description="Publication year")

    key_finding: str = Field(
        ...,
        description="What did the professor discover? (1-2 sentences)",
    )
    current_challenge: str = Field(
        ...,
        description="What is the lab missing / next problem? (1-2 sentences)",
    )
    student_role: str = Field(
        ...,
        description="How can a motivated student help? (1-2 sentences)",
    )


class ProfessorProfile(BaseModel):
    """A professor (researcher) with their latest work."""

    openalex_id: str = Field(..., description="OpenAlex author ID")
    name: str = Field(..., description="Full display name")
    institution: str = Field(..., description="Last known institution")
    country: str | None = Field(None, description="Institution country code")
    works_count: int = Field(0, description="Total works")
    cited_by_count: int = Field(0, description="Total citations")
    orcid: str | None = Field(None, description="ORCID iD if available")
    homepage_url: str | None = Field(None, description="Personal homepage")
    top_topics: list[str] = Field(
        default_factory=list,
        description="Top 3-5 research topics",
    )


class ColdEmail(BaseModel):
    """AI-generated cold email to a professor."""

    subject: str = Field(..., description="Email subject line")
    body: str = Field(..., description="Email body (3 paragraphs, ~200 words)")
    word_count: int = Field(..., description="Approximate word count")


class FacultyMatch(BaseModel):
    """A professor + their paper summary + a ready-to-send email."""

    professor: ProfessorProfile
    paper: PaperSummary
    email: ColdEmail
    match_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="How well the student fits this professor (0-100)",
    )


class FacultySearchRequest(BaseModel):
    """Request body for POST /faculty/search."""

    topic: str = Field(
        ...,
        min_length=3,
        max_length=200,
        description='Research topic, e.g. "quantum computing"',
    )
    student_skills: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description="Student's skills/interests (used to personalize emails)",
    )
    student_name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Student's full name for email signature",
    )
    max_results: int = Field(
        3,
        ge=1,
        le=5,
        description="Number of professors to return (1-5)",
    )


class FacultySearchResponse(BaseModel):
    """Response from POST /faculty/search."""

    topic: str
    matches: list[FacultyMatch]
    coins_spent: int
    remaining_balance: int
