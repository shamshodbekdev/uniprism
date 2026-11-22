"""
UniSpeak: one live voice session (Gemini Live) and its score.
"""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Float, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.base import TimestampMixin


class SpeakingSession(Base, TimestampMixin):
    """A live voice interview; ``created_at`` is when it started."""

    __tablename__ = "speaking_sessions"
    __table_args__ = (Index("ix_speaking_sessions_user_created", "telegram_id", "created_at"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    telegram_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.telegram_id", ondelete="CASCADE"), nullable=False
    )

    # ielts | cefr | daily | visa | admissions
    mode: Mapped[str] = mapped_column(
        String(16), default="admissions", server_default="admissions", nullable=False
    )
    # Scenario key, e.g. "ielts_part2" or "visa_us" (app/integrations/gemini/prompts/unispeak.py)
    persona: Mapped[str] = mapped_column(String(32), nullable=False)
    voice: Mapped[str | None] = mapped_column(String(8), nullable=True)  # female | male
    university: Mapped[str | None] = mapped_column(String(120), nullable=True)
    major: Mapped[str | None] = mapped_column(String(120), nullable=True)
    model: Mapped[str] = mapped_column(String(64), nullable=False)

    # NULL while the session is running; then user_ended, time_limit, error, ...
    end_reason: Mapped[str | None] = mapped_column(String(32), nullable=True)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    turn_count: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    # [{"role": "model" | "user", "text": str}, ...]
    transcript: Mapped[list[dict[str, str]]] = mapped_column(
        JSONB, default=list, server_default="[]", nullable=False
    )

    # Scored report (app/services/unispeak_scoring.py); NULL until scored.
    evaluation: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)  # band / points / % / 0-100
    score_label: Mapped[str | None] = mapped_column(String(16), nullable=True)  # "6.5", "B2", ...
    evaluated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<SpeakingSession {self.id} user={self.telegram_id} {self.persona}>"
