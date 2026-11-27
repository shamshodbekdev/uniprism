"""
User model — Telegram-authenticated students.
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, String, false, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.base import TimestampMixin


class User(Base, TimestampMixin):
    """A UniPrism user, authenticated via Telegram."""

    __tablename__ = "users"

    # Primary key: Telegram user ID
    telegram_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)

    # Profile
    username: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    full_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    phone_number: Mapped[str | None] = mapped_column(String(32), nullable=True)
    language_code: Mapped[str | None] = mapped_column(String(8), nullable=True)
    # Telegram profile picture (from WebApp initData); None → UI shows default avatar
    photo_url: Mapped[str | None] = mapped_column(String(512), nullable=True)
    # True once the user renamed themselves in Settings — Telegram login then
    # stops overwriting full_name with the Telegram first/last name.
    full_name_customized: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False
    )

    # Notification preferences (edited in Settings)
    notify_push: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False
    )
    notify_deadlines: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default=true(), nullable=False
    )
    notify_email: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False
    )

    # Wallet
    coin_balance: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    streak_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Referral
    referred_by: Mapped[int | None] = mapped_column(BigInteger, nullable=True, index=True)

    # Rating
    rating_average: Mapped[float] = mapped_column(default=0.0, nullable=False)
    rating_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Moderation — banned users are blocked in the bot and the API
    is_banned: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=false(), nullable=False, index=True
    )
    # Last time the user touched the bot or the Mini App (throttled writes)
    last_active_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )

    # Set when Telegram reports the user blocked the bot (403 / my_chat_member
    # "kicked"); cleared when they come back. Also de-duplicates "left" alerts.
    bot_blocked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # "How did you find us?" answer from the bot onboarding survey (see
    # app/bot/handlers/start.py REFERRAL_SOURCES); NULL until answered.
    referral_source: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)

    # Paid plan (app/services/premium.py): "free", "premium" or "vip". A paid
    # plan is active while expires_at is in the future; nothing resets it on
    # expiry. VIP-only features check premium.is_vip().
    subscription_plan: Mapped[str] = mapped_column(
        String(16), default="free", server_default="free", nullable=False
    )  # CHECK ck_users_subscription_plan: free | premium | vip
    subscription_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )

    # Relationships (lazy="selectin" avoids async lazy-load issues)
    transactions: Mapped[list["CoinTransaction"]] = relationship(
        "CoinTransaction",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    leads: Mapped[list["Lead"]] = relationship(
        "Lead",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<User tg_id={self.telegram_id} username={self.username!r}>"


if TYPE_CHECKING:
    from app.models.lead import Lead
    from app.models.transaction import CoinTransaction
