"""
B2B lead model — captured from AI feedback funnels.
"""

from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.base import TimestampMixin


class Lead(Base, TimestampMixin):
    """A B2B lead — a user interested in mentorship / courses."""

    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    telegram_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.telegram_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Contact snapshot at time of capture
    full_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)

    # e.g. ESSAY_MENTOR, SAT_MATH_INTENSIVE
    interest_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    # e.g. NEW, CONTACTED, CONVERTED
    status: Mapped[str] = mapped_column(String(32), default="NEW", nullable=False, index=True)

    # Optional: source context (e.g. "essay_audit_score_below_80")
    source: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Relationship
    user: Mapped["User"] = relationship("User", back_populates="leads")

    def __repr__(self) -> str:
        return f"<Lead {self.telegram_id} {self.interest_type} {self.status}>"


if TYPE_CHECKING:
    from app.models.user import User
