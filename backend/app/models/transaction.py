"""
Coin transaction model — audit trail for every coin movement.
"""

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.base import TimestampMixin


class CoinTransaction(Base, TimestampMixin):
    """A single coin credit or debit for a user."""

    __tablename__ = "coin_transactions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    telegram_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.telegram_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # +N for credit, -N for debit
    amount: Mapped[int] = mapped_column(Integer, nullable=False)

    # e.g. PURCHASE_50, REFERRAL, ESSAY_AUDIT
    reason: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    # Optional external reference (payment ID, etc.)
    external_id: Mapped[str | None] = mapped_column(String(128), nullable=True)

    # Relationship
    user: Mapped["User"] = relationship("User", back_populates="transactions")

    def __repr__(self) -> str:
        sign = "+" if self.amount >= 0 else ""
        return f"<CoinTransaction {self.telegram_id} {sign}{self.amount} {self.reason}>"


if TYPE_CHECKING:
    from app.models.user import User
