"""Interview Simulator schemas."""

from pydantic import BaseModel, Field


class InterviewQuestion(BaseModel):
    """Single interview question."""

    id: str
    category: str
    text: str


class InterviewQuestionsResponse(BaseModel):
    """Response for GET /interview/questions."""

    questions: list[InterviewQuestion]


class InterviewEvaluateRequest(BaseModel):
    """Request body for POST /interview/evaluate."""

    question_id: str = Field(..., min_length=1, max_length=50)
    answer: str = Field(..., min_length=20, max_length=5000)


class InterviewDimensions(BaseModel):
    content: int = Field(..., ge=0, le=100)
    structure: int = Field(..., ge=0, le=100)
    authenticity: int = Field(..., ge=0, le=100)
    impact: int = Field(..., ge=0, le=100)


class InterviewEvaluateResponse(BaseModel):
    """Response from POST /interview/evaluate."""

    question_id: str
    question_text: str
    overall_score: int = Field(..., ge=0, le=100)
    dimensions: InterviewDimensions
    strengths: list[str]
    improvements: list[str]
    rewrite_suggestion: str
    coins_spent: int
    remaining_balance: int
