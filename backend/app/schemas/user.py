"""
Pydantic schemas for User endpoints.
"""

import re
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator

from app.services import premium

# Collapse any run of whitespace (incl. newlines/tabs) into a single space.
_WS_RE = re.compile(r"\s+")
# Control / zero-width / bidi-override characters that could be used to fake
# or hide a display name.
_FORBIDDEN_RE = re.compile(r"[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")


class UserPublic(BaseModel):
    """Public user data returned to the client."""

    model_config = ConfigDict(from_attributes=True)

    telegram_id: int
    username: str | None = None
    full_name: str | None = None
    phone_number: str | None = None
    language_code: str | None = None
    photo_url: str | None = None

    coin_balance: int
    streak_count: int
    rating_average: float
    rating_count: int

    # Settings
    notify_push: bool = True
    notify_deadlines: bool = True
    notify_email: bool = False

    # Paid plan as stored; `plan` is the one in force (an expired plan is "free").
    subscription_plan: str = "free"
    subscription_expires_at: datetime | None = None

    created_at: datetime

    @computed_field  # type: ignore[prop-decorator]
    @property
    def plan(self) -> str:
        return premium.active_plan(self.subscription_plan, self.subscription_expires_at)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_premium(self) -> bool:
        """Premium benefits: unlimited sessions, priority AI (VIP includes them)."""
        return self.plan != premium.PLAN_FREE

    @computed_field  # type: ignore[prop-decorator]
    @property
    def is_vip(self) -> bool:
        """VIP-only features: Personal Mentor, exclusive materials, 1-on-1 support."""
        return self.plan == premium.PLAN_VIP


class UserUpdateMe(BaseModel):
    """
    Fields the current user can change from Settings. Every field is optional;
    only the ones sent are applied.

    `username` is intentionally NOT editable: it mirrors the user's real
    Telegram @handle (re-synced on every login) and is shown publicly, so a
    free-form value would allow impersonating other users.
    """

    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(None, max_length=128)
    notify_push: bool | None = None
    notify_deadlines: bool | None = None
    notify_email: bool | None = None

    @field_validator("full_name")
    @classmethod
    def _clean_full_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        v = _FORBIDDEN_RE.sub("", v)
        v = _WS_RE.sub(" ", v).strip()
        if len(v) < 2:
            raise ValueError("Name must be at least 2 characters.")
        if len(v) > 64:
            raise ValueError("Name must be at most 64 characters.")
        return v


class UserDeleteRequest(BaseModel):
    """Explicit confirmation required to delete an account."""

    model_config = ConfigDict(extra="forbid")

    confirm: Literal["DELETE"]
