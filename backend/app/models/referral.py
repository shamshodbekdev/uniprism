"""
Referral model — one row per invited user, tracking the invite lifecycle.

Lifecycle:
    pending   → the invitee arrived through an inviter's link (bound, not rewarded)
    completed → the invitee qualified (joined the channel); the inviter was paid

`invitee_id` is UNIQUE, so a user can be referred at most once — enforced by the
database, not just application code, which makes concurrent applies race-safe.
"""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.base import TimestampMixin


class ReferralStatus:
    PENDING = "pending"
    COMPLETED = "completed"


class ReferralSource:
    BOT = "bot"  # /start ref_<id> in the bot chat
    WEBAPP = "webapp"  # start_param detected by the Mini App


class Referral(Base, TimestampMixin):
    """An invitation from `inviter_id` that brought `invitee_id` to UniPrism."""

    __tablename__ = "referrals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    inviter_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), nullable=False
    )
    invitee_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.telegram_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=ReferralStatus.PENDING, server_default="pending"
    )
    # Coins actually paid to the inviter (0 while pending)
    reward_amount: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    source: Mapped[str] = mapped_column(
        String(16), nullable=False, default=ReferralSource.WEBAPP, server_default="webapp"
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint("inviter_id <> invitee_id", name="ck_referrals_not_self"),
        CheckConstraint("status IN ('pending', 'completed')", name="ck_referrals_status"),
        CheckConstraint("reward_amount >= 0", name="ck_referrals_reward_non_negative"),
        # Inviter's list (ordered by date) + daily-cap lookup
        Index("ix_referrals_inviter_created", "inviter_id", "created_at"),
        Index("ix_referrals_inviter_status_completed", "inviter_id", "status", "completed_at"),
    )

    def __repr__(self) -> str:
        return f"<Referral {self.inviter_id}→{self.invitee_id} {self.status}>"
