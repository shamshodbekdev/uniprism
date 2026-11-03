"""Pydantic schemas for sample essays."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SampleEssayListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author_name: str
    university: str
    avatar_url: str | None = None
    category: str
    tags: list[str] = Field(default_factory=list)
    word_count: int
    view_count: int


class SampleEssayDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    author_name: str
    university: str
    avatar_url: str | None = None
    category: str
    content: str
    analysis: str
    tags: list[str] = Field(default_factory=list)
    ai_strengths: list[str] = Field(default_factory=list)
    word_count: int
    view_count: int
    created_at: datetime


class SampleEssayListResponse(BaseModel):
    items: list[SampleEssayListItem]
    total: int
    offset: int
    limit: int
