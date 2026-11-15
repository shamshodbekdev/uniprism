"""AI Chat schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator

MESSAGE_MAX_LENGTH = 2000
#: Only the most recent turns matter for context (the service uses the last 10).
HISTORY_MAX_ITEMS = 20


class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str = Field(..., min_length=1, max_length=MESSAGE_MAX_LENGTH)

    @field_validator("content", mode="before")
    @classmethod
    def _clip_content(cls, v: Any) -> Any:
        # Earlier AI replies can be longer than the limit; history is context
        # only, so clip instead of rejecting the whole request.
        return v[:MESSAGE_MAX_LENGTH] if isinstance(v, str) else v


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=MESSAGE_MAX_LENGTH)
    history: list[ChatMessage] = Field(default_factory=list, max_length=HISTORY_MAX_ITEMS)

    @field_validator("history", mode="before")
    @classmethod
    def _keep_recent_history(cls, v: Any) -> Any:
        # Long conversations (or old clients sending everything) must not 422:
        # keep only the most recent turns and drop empty entries.
        if not isinstance(v, list):
            return v
        kept = [
            m for m in v if not (isinstance(m, dict) and not str(m.get("content") or "").strip())
        ]
        return kept[-HISTORY_MAX_ITEMS:]


class ChatResponse(BaseModel):
    reply: str
    refused: bool = False
    created_at: datetime
