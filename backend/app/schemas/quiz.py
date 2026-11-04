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
    # -1 = time ran out without an answer
    selected_index: int = Field(..., ge=-1, le=10)
    # Client-measured time; informational only — the server measures its own.
    elapsed_ms: int = Field(0, ge=0)


class QuizSubmitResponse(BaseModel):
    is_correct: bool
    correct_index: int
    explanation: str
    reward_granted: int
    is_winner: bool
    timed_out: bool = False
    elapsed_ms: int = 0
    new_balance: int
    next_available_at: datetime


class QuizStatusResponse(BaseModel):
    can_play: bool
    next_available_at: datetime | None = None
    seconds_remaining: int = 0


class QuizLeaderboardEntry(BaseModel):
    rank: int
    telegram_id: int
    username: str | None = None
    full_name: str | None = None
    photo_url: str | None = None
    category: str | None = None
    elapsed_ms: int
    reward_granted: int


class QuizLeaderboardResponse(BaseModel):
    question_id: int | None = None
    period: str = "all"
    entries: list[QuizLeaderboardEntry]
