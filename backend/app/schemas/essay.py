"""
Essay Audit schemas.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class EssayAuditRequest(BaseModel):
    """Request body for POST /essay/audit."""

    essay_text: str = Field(
        ...,
        min_length=200,
        max_length=20000,
        description="Essay text (min 50 words ~ 200 chars)",
    )
    prompt_type: Literal["common_app", "supplemental", "scholarship"] = "common_app"


class EssayAuditResponse(BaseModel):
    """Response from POST /essay/audit."""

    id: str
    overall_score: int = Field(..., ge=0, le=100)
    hook_score: int = Field(..., ge=0, le=100)
    show_dont_tell_score: int = Field(..., ge=0, le=100)
    cliche_score: int = Field(..., ge=0, le=100)
    reflection_score: int = Field(..., ge=0, le=100)
    critical_flaws: list[str]
    actionable_tips: list[str]
    strengths: list[str]
    coins_spent: int
    remaining_balance: int
    created_at: datetime


class EssayHistoryItem(BaseModel):
    """Single item in essay audit history."""

    id: str
    overall_score: int
    created_at: datetime


class EssayHistoryResponse(BaseModel):
    """Response from GET /essay/history."""

    items: list[EssayHistoryItem]
    total: int
