"""
Pydantic schemas for quiz endpoints.
"""

from datetime import datetime

from pydantic import BaseModel, Field


class QuizQuestionPublic(BaseModel):
    """Question presented to the user (no correct answer revealed)."""

    id: int
    category: str
    question: str
    options: list[str]
    published_at: datetime
    seconds_remaining: int
    seconds_total: int


class QuizSubmitRequest(BaseModel):
    question_id: int
    selected_index: int = Field(..., ge=0, le=10)
    elapsed_ms: int = Field(..., ge=0)


class QuizSubmitResponse(BaseModel):
    is_correct: bool
    correct_index: int
    explanation: str
    reward_granted: int
    is_winner: bool
    new_balance: int


class QuizLeaderboardEntry(BaseModel):
    telegram_id: int
    username: str | None = None
    full_name: str | None = None
    elapsed_ms: int
    reward_granted: int


class QuizLeaderboardResponse(BaseModel):
    question_id: int
    entries: list[QuizLeaderboardEntry]
