"""
Social models — friendships, direct messages and post-call ratings.
"""

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.base import TimestampMixin


class FriendshipStatus:
    PENDING = "pending"
    ACCEPTED = "accepted"


class Friendship(Base, TimestampMixin):
    """
    One row per user pair.

    `user_id` is the requester, `friend_id` the addressee. A functional unique
    index on (LEAST, GREATEST) guarantees a single row per unordered pair, so
    A→B and B→A can never both exist.
    """

    __tablename__ = "friendships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), nullable=False, index=True
    )
    friend_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, default=FriendshipStatus.PENDING, server_default="pending"
    )
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint("user_id <> friend_id", name="ck_friendships_not_self"),
        CheckConstraint("status IN ('pending', 'accepted')", name="ck_friendships_status"),
        Index(
            "uq_friendships_pair",
            text("LEAST(user_id, friend_id)"),
            text("GREATEST(user_id, friend_id)"),
            unique=True,
        ),
    )


class DirectMessage(Base):
    """A private message between two users."""

    __tablename__ = "direct_messages"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    sender_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), nullable=False
    )
    receiver_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), nullable=False
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("sender_id <> receiver_id", name="ck_direct_messages_not_self"),
        Index("ix_direct_messages_pair", "sender_id", "receiver_id", "id"),
        Index("ix_direct_messages_receiver_unread", "receiver_id", "is_read"),
    )


class UserRating(Base, TimestampMixin):
    """
    A post-call rating one user gave another (1-5).

    One row per (rater, rated) pair — re-rating updates the score, so a user
    can't inflate or tank someone's average by rating repeatedly.
    `users.rating_average` / `rating_count` are recomputed from this table.
    """

    __tablename__ = "user_ratings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rater_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), nullable=False
    )
    rated_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), nullable=False, index=True
    )
    score: Mapped[int] = mapped_column(SmallInteger, nullable=False)

    __table_args__ = (
        UniqueConstraint("rater_id", "rated_id", name="uq_user_ratings_pair"),
        CheckConstraint("score BETWEEN 1 AND 5", name="ck_user_ratings_score"),
        CheckConstraint("rater_id <> rated_id", name="ck_user_ratings_not_self"),
    )
