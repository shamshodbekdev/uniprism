"""
SocialRepository user lookups skip User's collections, and say so when touched.

Runs inside the rolled-back per-test session — nothing is committed.
"""

import random

import pytest
from sqlalchemy.exc import InvalidRequestError

from app.models.user import User
from app.repositories.social import SocialRepository


@pytest.mark.asyncio
async def test_user_lookups_raise_on_unloaded_collections(db_session):
    telegram_id = random.randint(9_300_000_000, 9_399_999_999)
    db_session.add(
        User(
            telegram_id=telegram_id,
            full_name="Social Tester",
            coin_balance=0,
            streak_count=0,
            rating_average=0.0,
            rating_count=0,
        )
    )
    await db_session.flush()
    repo = SocialRepository(db_session)

    db_session.expunge_all()
    single = await repo.get_user(telegram_id)
    db_session.expunge_all()
    batch = (await repo.users_by_ids([telegram_id]))[telegram_id]

    for user in (single, batch):
        assert user is not None and user.full_name == "Social Tester"
        for collection in ("transactions", "leads"):
            with pytest.raises(InvalidRequestError):
                getattr(user, collection)
