"""
Essay audit model — stores AI feedback on Common App essays.
"""

from sqlalchemy import BigInteger, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.base import TimestampMixin


class EssayAudit(Base, TimestampMixin):
    """A single AI-powered essay audit."""

    __tablename__ = "essay_audits"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    telegram_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.telegram_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Input
    essay_text: Mapped[str] = mapped_column(Text, nullable=False)
    prompt_type: Mapped[str] = mapped_column(String(32), default="common_app", nullable=False)

    # AI output
    overall_score: Mapped[int] = mapped_column(Integer, nullable=False)
    hook_score: Mapped[int] = mapped_column(Integer, nullable=False)
    show_dont_tell_score: Mapped[int] = mapped_column(Integer, nullable=False)
    cliche_score: Mapped[int] = mapped_column(Integer, nullable=False)
    reflection_score: Mapped[int] = mapped_column(Integer, nullable=False)

    # Structured lists stored as JSONB
    critical_flaws: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    actionable_tips: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)
    strengths: Mapped[list[str]] = mapped_column(JSONB, default=list, nullable=False)

    # Meta
    model_used: Mapped[str | None] = mapped_column(String(64), nullable=True)
    tokens_used: Mapped[int | None] = mapped_column(Integer, nullable=True)

    def __repr__(self) -> str:
        return f"<EssayAudit {self.id} user={self.telegram_id} score={self.overall_score}>"
