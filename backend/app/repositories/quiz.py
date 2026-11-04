"""
Quiz repository — daily questions + attempts.
"""

from datetime import datetime

from sqlalchemy import desc, func, select, text
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.quiz import QuizAttempt, QuizQuestion
from app.models.user import User


class QuizRepository:
    """Quiz data access."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_question(self, question_id: int) -> QuizQuestion | None:
        stmt = select(QuizQuestion).where(QuizQuestion.id == question_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_latest_question(self) -> QuizQuestion | None:
        stmt = select(QuizQuestion).order_by(desc(QuizQuestion.published_at)).limit(1)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_user_attempt(self, telegram_id: int, question_id: int) -> QuizAttempt | None:
        stmt = (
            select(QuizAttempt)
            .where(QuizAttempt.telegram_id == telegram_id)
            .where(QuizAttempt.question_id == question_id)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def has_winner(self, question_id: int) -> bool:
        """Has any user already won this question?"""
        stmt = (
            select(QuizAttempt.id)
            .where(QuizAttempt.question_id == question_id)
            .where(QuizAttempt.reward_granted > 0)
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def create_attempt(
        self,
        telegram_id: int,
        question_id: int,
        selected_index: int,
        is_correct: bool,
        elapsed_ms: int,
        reward_granted: int,
    ) -> QuizAttempt:
        attempt = QuizAttempt(
            telegram_id=telegram_id,
            question_id=question_id,
            selected_index=selected_index,
            is_correct=is_correct,
            elapsed_ms=elapsed_ms,
            reward_granted=reward_granted,
        )
        self.db.add(attempt)
        await self.db.flush()
        return attempt

    async def leaderboard(
        self, question_id: int, limit: int = 10
    ) -> list[tuple[QuizAttempt, User]]:
        stmt = (
            select(QuizAttempt, User)
            .join(User, User.telegram_id == QuizAttempt.telegram_id)
            .where(QuizAttempt.question_id == question_id)
            .where(QuizAttempt.is_correct.is_(True))
            .order_by(QuizAttempt.elapsed_ms.asc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return list(result.all())

    async def lock_user(self, telegram_id: int) -> None:
        """Serialize quiz actions per user for the rest of this transaction."""
        await self.db.execute(
            text("SELECT pg_advisory_xact_lock(hashtext('quiz'), hashtext(:tid))"),
            {"tid": str(telegram_id)},
        )

    async def random_unanswered_question(self, telegram_id: int) -> QuizQuestion | None:
        answered = select(QuizAttempt.question_id).where(QuizAttempt.telegram_id == telegram_id)
        stmt = (
            select(QuizQuestion)
            .where(QuizQuestion.id.not_in(answered))
            .order_by(func.random())
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def global_leaderboard(
        self, limit: int = 10, since: datetime | None = None
    ) -> list[tuple[QuizAttempt, User, str]]:
        """Each user's single fastest correct answer, fastest first."""
        best = (
            select(QuizAttempt.id)
            .where(QuizAttempt.is_correct.is_(True))
            .ext(distinct_on(QuizAttempt.telegram_id))
            .order_by(QuizAttempt.telegram_id, QuizAttempt.elapsed_ms.asc(), QuizAttempt.id.asc())
        )
        if since is not None:
            best = best.where(QuizAttempt.last_attempt_at >= since)
        stmt = (
            select(QuizAttempt, User, QuizQuestion.category)
            .join(User, User.telegram_id == QuizAttempt.telegram_id)
            .join(QuizQuestion, QuizQuestion.id == QuizAttempt.question_id)
            .where(QuizAttempt.id.in_(best))
            .order_by(QuizAttempt.elapsed_ms.asc(), QuizAttempt.id.asc())
            .limit(limit)
        )
        result = await self.db.execute(stmt)
        return [tuple(r) for r in result.all()]  # type: ignore[misc]

    async def get_last_attempt_time(self, telegram_id: int) -> datetime | None:
        """Return the timestamp of the user's most recent attempt, if any."""
        stmt = (
            select(QuizAttempt.last_attempt_at)
            .where(QuizAttempt.telegram_id == telegram_id)
            .order_by(QuizAttempt.last_attempt_at.desc())
            .limit(1)
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
