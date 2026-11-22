"""
Speaking session repository. Callers own the transaction (no commits here).
"""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.speaking import SpeakingSession

# Free sessions: never reached Gemini, failed on our side, or the AI barely heard the user.
NOT_COUNTED_REASONS = ("connect_failed", "error", "no_speech")


class SpeakingSessionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def count_since(self, telegram_id: int, since: datetime) -> int:
        """Sessions that use up the daily quota: running ones, plus finished ones
        where the user actually spoke (a session the AI never heard is free)."""
        stmt = select(func.count(SpeakingSession.id)).where(
            SpeakingSession.telegram_id == telegram_id,
            SpeakingSession.created_at >= since,
            SpeakingSession.end_reason.is_(None)
            | (
                SpeakingSession.end_reason.not_in(NOT_COUNTED_REASONS)
                & SpeakingSession.transcript.contains([{"role": "user"}])
            ),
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
        mode: str = "admissions",
        voice: str | None = None,
    ) -> SpeakingSession:
        row = SpeakingSession(
            telegram_id=telegram_id,
            mode=mode,
            persona=persona,
            voice=voice,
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

    async def list_for_user(
        self, telegram_id: int, limit: int = 20, mode: str | None = None
    ) -> list[SpeakingSession]:
        stmt = select(SpeakingSession).where(
            SpeakingSession.telegram_id == telegram_id,
            SpeakingSession.end_reason.is_not(None),
            SpeakingSession.end_reason != "connect_failed",  # nothing happened in those
        )
        if mode:
            stmt = stmt.where(SpeakingSession.mode == mode)
        stmt = stmt.order_by(SpeakingSession.created_at.desc()).limit(limit)
        return list((await self.db.execute(stmt)).scalars())

    async def get_for_user(self, session_id: int, telegram_id: int) -> SpeakingSession | None:
        row = await self.db.get(SpeakingSession, session_id)
        if row is None or row.telegram_id != telegram_id:
            return None
        return row

    async def save_evaluation(
        self, session_id: int, evaluation: dict[str, Any], now: datetime | None = None
    ) -> SpeakingSession | None:
        row = await self.db.get(SpeakingSession, session_id)
        if row is None:
            return None
        headline = evaluation.get("headline") or {}
        row.evaluation = evaluation
        row.score = float(headline.get("value", 0))
        row.score_label = str(headline.get("label", ""))[:16] or None
        row.evaluated_at = now or datetime.now(UTC)
        await self.db.flush()
        return row
