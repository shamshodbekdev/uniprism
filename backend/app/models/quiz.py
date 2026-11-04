"""
Quiz models — daily SAT question + user attempts.
"""

from datetime import UTC, datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.models.base import TimestampMixin


class QuizQuestion(Base, TimestampMixin):
    """A daily SAT question (RW or Math)."""

    __tablename__ = "quiz_questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Category
    category: Mapped[str] = mapped_column(
        String(32), nullable=False, index=True
    )  # 'Reading & Writing' | 'Math'

    # Question body
    question: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    correct_index: Mapped[int] = mapped_column(Integer, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)

    # Schedule
    published_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    def __repr__(self) -> str:
        return f"<QuizQuestion {self.id} {self.category}>"


class QuizAttempt(Base, TimestampMixin):
    """A single user's attempt on a quiz question."""

    __tablename__ = "quiz_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    telegram_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("users.telegram_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    question_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("quiz_questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Answer
    selected_index: Mapped[int] = mapped_column(Integer, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Timing (ms from question publish)
    elapsed_ms: Mapped[int] = mapped_column(Integer, nullable=False)

    # Reward if winner
    reward_granted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    last_attempt_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),  # naive UTC
        default=lambda: datetime.now(UTC).replace(tzinfo=None),
        nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"<QuizAttempt user={self.telegram_id} q={self.question_id} correct={self.is_correct}>"
        )
