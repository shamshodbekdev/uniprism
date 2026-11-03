"""Seed sample_essays table from JSON. Idempotent (safe to re-run)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import structlog
from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.models.sample_essay import SampleEssay

logger = structlog.get_logger(__name__)

SEED_FILE = Path(__file__).parent / "sample_essays.json"


def load_essays() -> list[dict]:
    if not SEED_FILE.exists():
        raise FileNotFoundError(f"Seed file not found: {SEED_FILE}")
    with SEED_FILE.open(encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("Seed JSON must be a list")
    return data


async def seed() -> None:
    essays = load_essays()
    logger.info("seed_start", total=len(essays))

    async with AsyncSessionLocal() as session:
        created = 0
        skipped = 0
        for item in essays:
            existing_stmt = select(SampleEssay).where(
                SampleEssay.title == item["title"],
                SampleEssay.author_name == item["author_name"],
            )
            existing = (await session.execute(existing_stmt)).scalar_one_or_none()

            if existing:
                skipped += 1
                continue

            essay = SampleEssay(**item)
            session.add(essay)
            created += 1

        await session.commit()

    logger.info("seed_done", created=created, skipped=skipped)


if __name__ == "__main__":
    asyncio.run(seed())
