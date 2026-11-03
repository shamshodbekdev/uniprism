"""
Pydantic schemas for referral endpoints.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ReferralStatusLiteral = Literal["pending", "completed"]


class ReferredFriend(BaseModel):
    """One user the current user invited."""

    telegram_id: int
    display_name: str
    username: str | None = None
    photo_url: str | None = None
    status: ReferralStatusLiteral
    # Coins the inviter received for this friend (0 while pending)
    reward_amount: int
    # When the friend arrived through the link
    invited_at: datetime
    # When the friend qualified and the reward was paid
    completed_at: datetime | None = None


class ReferralStats(BaseModel):
    """Referral overview for the current user."""

    referral_code: str
    referral_link: str
    share_text: str
    coins_per_referral: int
    coin_balance: int
    # Channel the invitee must join for the inviter to be rewarded
    channel_username: str

    invited_count: int
    completed_count: int
    pending_count: int
    total_earned: int

    referrals: list[ReferredFriend]


class ApplyReferralRequest(BaseModel):
    """Payload to apply a referral code."""

    referral_code: str = Field(
        ...,
        min_length=5,
        max_length=32,
        description="Referral code from an inviter (e.g. 'ref_123456789')",
    )


class ApplyReferralResponse(BaseModel):
    """Result of applying a referral code."""

    success: bool
    message: str
    status: ReferralStatusLiteral
    # True when this exact code had already been applied (idempotent repeat)
    already_applied: bool = False
    inviter_id: int
    inviter_name: str
    # Coins the inviter gets once the referral is completed
    reward_amount: int
    # Coins paid out by THIS request (0 if pending or paid earlier)
    reward_granted: int = 0
    channel_username: str
