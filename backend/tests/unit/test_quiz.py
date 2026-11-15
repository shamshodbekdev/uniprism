"""
Quiz endpoint tests.

DB writes are flushed (never committed) so the per-test rollback cleans them
up. Redis is replaced with an in-memory fake so tests never touch real
``quiz:winner:*`` keys in the shared Redis.
"""

import time
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
import pytest_asyncio

from app.core.security import create_access_token
from app.db import redis as redis_module
from app.models.quiz import QuizAttempt, QuizQuestion
from app.models.user import User


class FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, str] = {}

    async def set(self, key, value, nx=False, ex=None):
        if nx and key in self.store:
            return None
        self.store[key] = str(value)
        return True

    async def get(self, key):
        return self.store.get(key)

    async def delete(self, *keys):
        return sum(1 for k in keys if self.store.pop(k, None) is not None)

    async def incr(self, key):
        self.store[key] = str(int(self.store.get(key, 0)) + 1)
        return int(self.store[key])

    async def expire(self, key, seconds):
        return True

    async def ttl(self, key):
        return 60


@pytest_asyncio.fixture
async def fake_redis(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(redis_module, "redis_client", fake)
    return fake


async def _make_user(db_session) -> tuple[User, dict]:
    tid = 9_300_000_000 + uuid4().int % 1_000_000
    user = User(telegram_id=tid, username=f"qt{tid}", full_name="Quiz Tester", coin_balance=0)
    db_session.add(user)
    await db_session.flush()
    return user, {"Authorization": f"Bearer {create_access_token(subject=tid)}"}


async def _make_question(db_session, correct: int = 1) -> QuizQuestion:
    q = QuizQuestion(
        category="Math",
        question=f"test question {uuid4()}",
        options=["a", "b", "c", "d"],
        correct_index=correct,
        explanation="because",
    )
    db_session.add(q)
    await db_session.flush()
    return q


async def _seed_bank(db_session, n: int = 6) -> list[QuizQuestion]:
    """CI starts from an empty database, so give the random picker a bank."""
    return [await _make_question(db_session) for _ in range(n)]


def _issue(fake: FakeRedis, user: User, q: QuizQuestion, seconds_ago: float = 1) -> None:
    fake.store[f"quiz:issued:{user.telegram_id}"] = (
        f"{q.id}:{int((time.time() - seconds_ago) * 1000)}"
    )


# ---------------------------------------------------------------- auth / validation


@pytest.mark.asyncio
async def test_daily_quiz_requires_auth(client):
    response = await client.get("/api/v1/quiz/daily")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_submit_quiz_requires_auth(client):
    response = await client.post(
        "/api/v1/quiz/submit",
        json={"question_id": 1, "selected_index": 0, "elapsed_ms": 5000},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_leaderboard_requires_auth(client):
    response = await client.get("/api/v1/quiz/leaderboard")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_submit_quiz_invalid_payload(client, db_session, fake_redis):
    _, headers = await _make_user(db_session)
    response = await client.post("/api/v1/quiz/submit", json={"question_id": 1}, headers=headers)
    assert response.status_code == 422


# ---------------------------------------------------------------- daily / cooldown


@pytest.mark.asyncio
async def test_daily_returns_random_question_and_resumes_same_one(client, db_session, fake_redis):
    await _seed_bank(db_session)
    user, headers = await _make_user(db_session)

    r1 = await client.get("/api/v1/quiz/daily", headers=headers)
    assert r1.status_code == 200, r1.text
    body = r1.json()
    assert body["seconds_total"] == 60
    assert "correct_index" not in body
    assert fake_redis.store[f"quiz:issued:{user.telegram_id}"].startswith(f"{body['id']}:")

    # Re-opening mid-question resumes it instead of re-rolling.
    r2 = await client.get("/api/v1/quiz/daily", headers=headers)
    assert r2.status_code == 200
    assert r2.json()["id"] == body["id"]


@pytest.mark.asyncio
async def test_daily_is_random(client, db_session, fake_redis):
    """Different fresh users should not all get the same (lowest-ID) question."""
    await _seed_bank(db_session)
    ids = set()
    for _ in range(8):
        _, headers = await _make_user(db_session)
        r = await client.get("/api/v1/quiz/daily", headers=headers)
        assert r.status_code == 200
        ids.add(r.json()["id"])
    assert len(ids) > 1


@pytest.mark.asyncio
async def test_cooldown_after_playing(client, db_session, fake_redis):
    user, headers = await _make_user(db_session)
    q = await _make_question(db_session, correct=2)
    _issue(fake_redis, user, q)

    r = await client.post(
        "/api/v1/quiz/submit",
        json={"question_id": q.id, "selected_index": 0, "elapsed_ms": 1},
        headers=headers,
    )
    assert r.status_code == 200, r.text
    assert r.json()["is_correct"] is False
    assert r.json()["correct_index"] == 2

    daily = await client.get("/api/v1/quiz/daily", headers=headers)
    assert daily.status_code == 429
    detail = daily.json()["detail"]
    assert 23 * 3600 < detail["seconds_remaining"] <= 24 * 3600
    assert "next_available_at" in detail

    status = (await client.get("/api/v1/quiz/status", headers=headers)).json()
    assert status["can_play"] is False
    assert status["seconds_remaining"] > 23 * 3600


@pytest.mark.asyncio
async def test_cooldown_expires_after_24h(client, db_session, fake_redis):
    await _seed_bank(db_session)
    user, headers = await _make_user(db_session)
    q = await _make_question(db_session)
    db_session.add(
        QuizAttempt(
            telegram_id=user.telegram_id,
            question_id=q.id,
            selected_index=0,
            is_correct=False,
            elapsed_ms=1000,
            reward_granted=0,
            last_attempt_at=datetime.now(UTC).replace(tzinfo=None) - timedelta(hours=24, minutes=1),
        )
    )
    await db_session.flush()

    status = (await client.get("/api/v1/quiz/status", headers=headers)).json()
    assert status["can_play"] is True
    r = await client.get("/api/v1/quiz/daily", headers=headers)
    assert r.status_code == 200
    assert r.json()["id"] != q.id  # never repeats an answered question


@pytest.mark.asyncio
async def test_abandoned_question_counts_as_play(client, db_session, fake_redis):
    user, headers = await _make_user(db_session)
    q = await _make_question(db_session)
    _issue(fake_redis, user, q, seconds_ago=120)

    r = await client.get("/api/v1/quiz/daily", headers=headers)
    assert r.status_code == 429
    attempt = await db_session.get(QuizAttempt, (await _only_attempt_id(db_session, user)))
    assert attempt.selected_index == -1 and attempt.is_correct is False


async def _only_attempt_id(db_session, user) -> int:
    from sqlalchemy import select

    rows = (
        (
            await db_session.execute(
                select(QuizAttempt.id).where(QuizAttempt.telegram_id == user.telegram_id)
            )
        )
        .scalars()
        .all()
    )
    assert len(rows) == 1
    return rows[0]


# ---------------------------------------------------------------- submit / reward


@pytest.mark.asyncio
async def test_only_first_correct_answer_wins(client, db_session, fake_redis):
    q = await _make_question(db_session, correct=1)

    u1, h1 = await _make_user(db_session)
    _issue(fake_redis, u1, q)
    r1 = await client.post(
        "/api/v1/quiz/submit", json={"question_id": q.id, "selected_index": 1}, headers=h1
    )
    assert r1.status_code == 200, r1.text
    assert r1.json()["is_winner"] is True
    assert r1.json()["reward_granted"] == 2
    assert r1.json()["new_balance"] == 2

    u2, h2 = await _make_user(db_session)
    _issue(fake_redis, u2, q)
    r2 = await client.post(
        "/api/v1/quiz/submit", json={"question_id": q.id, "selected_index": 1}, headers=h2
    )
    assert r2.status_code == 200
    assert r2.json()["is_correct"] is True
    assert r2.json()["is_winner"] is False
    assert r2.json()["reward_granted"] == 0
    await db_session.refresh(u2)
    assert u2.coin_balance == 0


@pytest.mark.asyncio
async def test_redis_lock_blocks_second_winner_without_db_row(client, db_session, fake_redis):
    """Simulates a concurrent winner whose DB row isn't visible yet."""
    q = await _make_question(db_session, correct=0)
    fake_redis.store[f"quiz:winner:{q.id}"] = "123"
    u, h = await _make_user(db_session)
    _issue(fake_redis, u, q)
    r = await client.post(
        "/api/v1/quiz/submit", json={"question_id": q.id, "selected_index": 0}, headers=h
    )
    assert r.json()["is_correct"] is True
    assert r.json()["reward_granted"] == 0


@pytest.mark.asyncio
async def test_submit_rejects_question_not_issued(client, db_session, fake_redis):
    q = await _make_question(db_session)
    _, h = await _make_user(db_session)
    r = await client.post(
        "/api/v1/quiz/submit", json={"question_id": q.id, "selected_index": 1}, headers=h
    )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_late_submit_is_timeout_and_server_measures_time(client, db_session, fake_redis):
    q = await _make_question(db_session, correct=1)
    u, h = await _make_user(db_session)
    _issue(fake_redis, u, q, seconds_ago=90)
    r = await client.post(
        "/api/v1/quiz/submit",
        json={"question_id": q.id, "selected_index": 1, "elapsed_ms": 1},
        headers=h,
    )
    body = r.json()
    assert body["timed_out"] is True and body["is_correct"] is False
    assert body["reward_granted"] == 0
    assert body["elapsed_ms"] == 60_000  # client's fake "1 ms" ignored


@pytest.mark.asyncio
async def test_timeout_index_is_wrong(client, db_session, fake_redis):
    q = await _make_question(db_session, correct=0)
    u, h = await _make_user(db_session)
    _issue(fake_redis, u, q, seconds_ago=60)
    r = await client.post(
        "/api/v1/quiz/submit", json={"question_id": q.id, "selected_index": -1}, headers=h
    )
    assert r.json()["timed_out"] is True and r.json()["correct_index"] == 0


@pytest.mark.asyncio
async def test_leaderboard_lists_fastest_correct(client, db_session, fake_redis):
    q = await _make_question(db_session, correct=3)
    u, h = await _make_user(db_session)
    _issue(fake_redis, u, q, seconds_ago=0.2)
    await client.post(
        "/api/v1/quiz/submit", json={"question_id": q.id, "selected_index": 3}, headers=h
    )

    per_q = (await client.get(f"/api/v1/quiz/leaderboard?question_id={q.id}", headers=h)).json()
    assert [e["telegram_id"] for e in per_q["entries"]] == [u.telegram_id]

    today = (await client.get("/api/v1/quiz/leaderboard?period=today&limit=50", headers=h)).json()
    times = [e["elapsed_ms"] for e in today["entries"]]
    assert times == sorted(times)
    assert len({e["telegram_id"] for e in today["entries"]}) == len(today["entries"])
    assert today["entries"][0]["rank"] == 1
