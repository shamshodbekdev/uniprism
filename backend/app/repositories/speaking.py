"""
Speaking session repository. Callers own the transaction (no commits here).
"""

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.speaking import SpeakingSession

# Sessions that never reached Gemini don't use up the user's daily quota.
NOT_COUNTED_REASONS = ("connect_failed",)


class SpeakingSessionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def count_since(self, telegram_id: int, since: datetime) -> int:
        stmt = select(func.count(SpeakingSession.id)).where(
            SpeakingSession.telegram_id == telegram_id,
            SpeakingSession.created_at >= since,
            SpeakingSession.end_reason.is_(None)
            | SpeakingSession.end_reason.not_in(NOT_COUNTED_REASONS),
        )
        return int((await self.db.execute(stmt)).scalar_one())

    async def create(
        self,
        *,
        telegram_id: int,
        persona: str,
        university: str | None,
        major: str | None,
        model: str,
    ) -> SpeakingSession:
        row = SpeakingSession(
            telegram_id=telegram_id,
            persona=persona,
            university=university,
            major=major,
            model=model,
            transcript=[],
        )
        self.db.add(row)
        await self.db.flush()
        return row

    async def finish(
        self,
        session_id: int,
        *,
        end_reason: str,
        transcript: list[dict[str, str]],
        now: datetime | None = None,
    ) -> SpeakingSession | None:
        row = await self.db.get(SpeakingSession, session_id)
        if row is None:
            return None
        now = now or datetime.now(UTC)
        row.end_reason = end_reason
        row.ended_at = now
        row.duration_seconds = max(0, int((now - row.created_at).total_seconds()))
        row.transcript = transcript
        row.turn_count = len(transcript)
        await self.db.flush()
        return row

    async def list_for_user(self, telegram_id: int, limit: int = 20) -> list[SpeakingSession]:
        stmt = (
            select(SpeakingSession)
            .where(
                SpeakingSession.telegram_id == telegram_id,
                SpeakingSession.end_reason.is_not(None),
                SpeakingSession.end_reason.not_in(NOT_COUNTED_REASONS),
            )
            .order_by(SpeakingSession.created_at.desc())
            .limit(limit)
        )
        return list((await self.db.execute(stmt)).scalars())
