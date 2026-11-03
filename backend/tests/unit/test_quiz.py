"""
Quiz endpoint tests.
"""

from uuid import uuid4

import pytest

from app.core.security import create_access_token
from app.models.user import User


@pytest.mark.asyncio
async def test_daily_quiz_requires_auth(client):
    """GET /quiz/daily without token must return 401."""
    response = await client.get("/api/v1/quiz/daily")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_submit_quiz_requires_auth(client):
    """POST /quiz/submit without token must return 401."""
    response = await client.post(
        "/api/v1/quiz/submit",
        json={"question_id": 1, "selected_index": 0, "elapsed_ms": 5000},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_submit_quiz_invalid_payload(client, db_session):
    """POST /quiz/submit with invalid payload must return 422."""
    telegram_id = uuid4().int % 1_000_000_000

    # Create user in DB so auth layer passes; validation runs after
    user = User(
        telegram_id=telegram_id,
        username="quiz_test_user",
        full_name="Quiz Test User",
    )
    db_session.add(user)
    await db_session.commit()

    token = create_access_token(subject=telegram_id)
    response = await client.post(
        "/api/v1/quiz/submit",
        json={"question_id": 1},  # missing selected_index, elapsed_ms
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_leaderboard_no_auth_required(client):
    """GET /quiz/leaderboard is public — no auth needed."""
    response = await client.get("/api/v1/quiz/leaderboard?question_id=999")
    assert response.status_code in (200, 404, 500)
