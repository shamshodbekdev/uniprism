"""
Quiz repository — daily questions + attempts.
"""

from sqlalchemy import desc, select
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
