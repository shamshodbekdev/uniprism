"""Repository for SampleEssay — read-heavy, filtering, pagination."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.sample_essay import SampleEssay


class SampleEssayRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_essays(
        self,
        *,
        category: str | None = None,
        university: str | None = None,
        search: str | None = None,
        offset: int = 0,
        limit: int = 20,
        vip_only: bool = False,
    ) -> tuple[list[SampleEssay], int]:
        """Public essays, or with ``vip_only`` the VIP exclusives."""
        stmt = select(SampleEssay).where(
            SampleEssay.is_published.is_(True), SampleEssay.vip_only.is_(vip_only)
        )

        if category:
            stmt = stmt.where(SampleEssay.category == category)
        if university:
            stmt = stmt.where(SampleEssay.university == university)
        if search:
            pattern = f"%{search.strip()}%"
            stmt = stmt.where(
                SampleEssay.title.ilike(pattern) | SampleEssay.author_name.ilike(pattern)
            )

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one()

        stmt = stmt.order_by(SampleEssay.created_at.desc()).offset(offset).limit(limit)
        rows = (await self.db.execute(stmt)).scalars().all()
        return list(rows), total

    async def get_by_id(self, essay_id: int, *, vip: bool = False) -> SampleEssay | None:
        """A published essay; VIP exclusives only when ``vip`` is set."""
        stmt = select(SampleEssay).where(
            SampleEssay.id == essay_id,
            SampleEssay.is_published.is_(True),
        )
        if not vip:
            stmt = stmt.where(SampleEssay.vip_only.is_(False))
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def increment_view(self, essay: SampleEssay) -> None:
        essay.view_count += 1
        await self.db.flush()

    async def list_categories(self) -> list[str]:
        stmt = (
            select(SampleEssay.category)
            .where(SampleEssay.is_published.is_(True), SampleEssay.vip_only.is_(False))
            .distinct()
            .order_by(SampleEssay.category)
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def list_universities(self) -> list[str]:
        stmt = (
            select(SampleEssay.university)
            .where(SampleEssay.is_published.is_(True), SampleEssay.vip_only.is_(False))
            .distinct()
            .order_by(SampleEssay.university)
        )
        return list((await self.db.execute(stmt)).scalars().all())

    async def count_all(self) -> int:
        stmt = select(func.count()).select_from(SampleEssay)
        return (await self.db.execute(stmt)).scalar_one()

    async def create_many(self, essays: list[dict]) -> int:
        """Bulk insert. Returns number of created rows."""
        objects = [SampleEssay(**data) for data in essays]
        self.db.add_all(objects)
        await self.db.flush()
        return len(objects)
