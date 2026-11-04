"""
Flash Quiz endpoints.

Rules:
  * One play per user per 24 hours (rolling, from ``last_attempt_at``).
  * Each play is a random question the user has never seen, with a 60 s window.
  * The server records when it issued the question and measures answer time
    itself, so the leaderboard can't be spoofed with a fake ``elapsed_ms``.
  * Only the first-ever correct answer to a question wins +2 coins
    (DB check + Redis ``SET NX`` lock without expiry).
  * Opening a question counts as the day's play: walking away without
    answering is recorded as a timed-out attempt.
"""

import time
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse

from app.api.v1.deps import CurrentUser, DBSession
from app.core.constants import REWARD_FLASH_QUIZ
from app.core.rate_limit import client_key, rate_limit
from app.core.redis_lock import (
    clear_issued_quiz,
    get_issued_quiz,
    set_issued_quiz,
    try_win_quiz,
)
from app.repositories.quiz import QuizRepository
from app.repositories.transaction import TransactionRepository
from app.repositories.user import UserRepository
from app.schemas.quiz import (
    QuizLeaderboardEntry,
    QuizLeaderboardResponse,
    QuizQuestionPublic,
    QuizStatusResponse,
    QuizSubmitRequest,
    QuizSubmitResponse,
)

router = APIRouter()

QUIZ_WINDOW_SECONDS = 60
# Allowance for network latency on submit after the visible timer hits zero.
SUBMIT_GRACE_SECONDS = 10
COOLDOWN = timedelta(hours=24)
TIMEOUT_INDEX = -1


def _utcnow() -> datetime:
    """Naive UTC — matches the ``last_attempt_at`` column."""
    return datetime.now(UTC).replace(tzinfo=None)


def _now_ms() -> int:
    return int(time.time() * 1000)


def _ms_to_naive(ms: int) -> datetime:
    return datetime.fromtimestamp(ms / 1000, UTC).replace(tzinfo=None)


def _cooldown_until(last: datetime | None) -> datetime | None:
    """Return when the user may play next, or None if they can play now."""
    if last is None:
        return None
    nxt = last + COOLDOWN
    return nxt if nxt > _utcnow() else None


def _cooldown_payload(next_at: datetime) -> dict:
    remaining = max(1, int((next_at - _utcnow()).total_seconds()))
    return {
        "message": "You've already played today. A new question unlocks 24 hours after your last attempt.",
        "next_available_at": next_at.replace(tzinfo=UTC).isoformat(),
        "seconds_remaining": remaining,
    }


def _cooldown_response(next_at: datetime) -> JSONResponse:
    # Returned (not raised) so that any forfeit recorded in this request is
    # still committed by the session dependency.
    payload = _cooldown_payload(next_at)
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={"detail": payload},
        headers={"Retry-After": str(payload["seconds_remaining"])},
    )


@router.get(
    "/status",
    response_model=QuizStatusResponse,
    summary="Whether the user can play now, and when the cooldown ends",
)
async def get_status(user: CurrentUser, db: DBSession) -> QuizStatusResponse:
    repo = QuizRepository(db)
    next_at = _cooldown_until(await repo.get_last_attempt_time(user.telegram_id))
    if next_at is None:
        return QuizStatusResponse(can_play=True)
    return QuizStatusResponse(
        can_play=False,
        next_available_at=next_at.replace(tzinfo=UTC),
        seconds_remaining=_cooldown_payload(next_at)["seconds_remaining"],
    )


@router.get(
    "/daily",
    response_model=QuizQuestionPublic,
    status_code=status.HTTP_200_OK,
    summary="Get today's random quiz question (429 while on cooldown)",
    responses={429: {"description": "Already played in the last 24 hours"}},
)
async def get_daily_question(user: CurrentUser, db: DBSession):
    repo = QuizRepository(db)
    await repo.lock_user(user.telegram_id)

    next_at = _cooldown_until(await repo.get_last_attempt_time(user.telegram_id))
    if next_at is not None:
        return _cooldown_response(next_at)

    now_ms = _now_ms()

    # A question already handed out and not yet answered: resume it rather
    # than issuing a new one (no re-rolling for an easier question).
    issued = await get_issued_quiz(user.telegram_id)
    if issued is not None:
        qid, issued_ms = issued
        question = await repo.get_question(qid)
        already = question and await repo.get_user_attempt(user.telegram_id, qid)
        if question is None or already:
            await clear_issued_quiz(user.telegram_id)
        else:
            elapsed_s = (now_ms - issued_ms) / 1000
            if elapsed_s <= QUIZ_WINDOW_SECONDS:
                return QuizQuestionPublic(
                    id=question.id,
                    category=question.category,
                    question=question.question,
                    options=question.options,
                    published_at=datetime.fromtimestamp(issued_ms / 1000, UTC),
                    seconds_remaining=max(0, int(QUIZ_WINDOW_SECONDS - elapsed_s)),
                    seconds_total=QUIZ_WINDOW_SECONDS,
                )
            # Window expired without an answer: that was today's play.
            attempt = await repo.create_attempt(
                telegram_id=user.telegram_id,
                question_id=question.id,
                selected_index=TIMEOUT_INDEX,
                is_correct=False,
                elapsed_ms=QUIZ_WINDOW_SECONDS * 1000,
                reward_granted=0,
            )
            attempt.last_attempt_at = _ms_to_naive(issued_ms)
            await db.flush()
            await clear_issued_quiz(user.telegram_id)
            next_at = _cooldown_until(attempt.last_attempt_at)
            if next_at is not None:
                return _cooldown_response(next_at)

    question = await repo.random_unanswered_question(user.telegram_id)
    if question is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You've answered every question in the bank. New questions are coming soon!",
        )

    await set_issued_quiz(user.telegram_id, question.id, now_ms)

    return QuizQuestionPublic(
        id=question.id,
        category=question.category,
        question=question.question,
        options=question.options,
        published_at=datetime.fromtimestamp(now_ms / 1000, UTC),
        seconds_remaining=QUIZ_WINDOW_SECONDS,
        seconds_total=QUIZ_WINDOW_SECONDS,
    )


@router.post(
    "/submit",
    response_model=QuizSubmitResponse,
    status_code=status.HTTP_200_OK,
    summary="Submit an answer to the issued question",
)
async def submit_answer(
    payload: QuizSubmitRequest,
    user: CurrentUser,
    db: DBSession,
    request: Request,
):
    """Submit an answer. Only the first-ever correct answer to a question wins +2 coins."""
    await rate_limit(client_key(request, "quiz"), max_requests=5, window_seconds=60)

    quiz_repo = QuizRepository(db)
    await quiz_repo.lock_user(user.telegram_id)

    question = await quiz_repo.get_question(payload.question_id)
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found")

    if await quiz_repo.get_user_attempt(user.telegram_id, question.id) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already answered this question",
        )

    next_at = _cooldown_until(await quiz_repo.get_last_attempt_time(user.telegram_id))
    if next_at is not None:
        return _cooldown_response(next_at)

    issued = await get_issued_quiz(user.telegram_id)
    if issued is None or issued[0] != question.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This question was not issued to you. Start the quiz again.",
        )
    issued_ms = issued[1]

    if payload.selected_index >= len(question.options):
        raise HTTPException(status_code=422, detail="selected_index out of range")

    elapsed_ms = max(0, _now_ms() - issued_ms)
    timed_out = (
        payload.selected_index == TIMEOUT_INDEX
        or elapsed_ms > (QUIZ_WINDOW_SECONDS + SUBMIT_GRACE_SECONDS) * 1000
    )
    elapsed_ms = min(elapsed_ms, QUIZ_WINDOW_SECONDS * 1000)
    is_correct = not timed_out and payload.selected_index == question.correct_index

    reward = 0
    is_winner = False
    # DB check first (survives a Redis flush), then the atomic Redis claim
    # (handles two users answering in the same instant).
    if (
        is_correct
        and not await quiz_repo.has_winner(question.id)
        and await try_win_quiz(question.id, user.telegram_id)
    ):
        reward = REWARD_FLASH_QUIZ
        is_winner = True

    attempt = await quiz_repo.create_attempt(
        telegram_id=user.telegram_id,
        question_id=question.id,
        selected_index=payload.selected_index,
        is_correct=is_correct,
        elapsed_ms=elapsed_ms,
        reward_granted=reward,
    )
    attempt.last_attempt_at = _ms_to_naive(issued_ms)
    await db.flush()

    if reward > 0:
        await UserRepository(db).add_coins(user, reward)
        await TransactionRepository(db).create(
            telegram_id=user.telegram_id,
            amount=reward,
            reason="FLASH_QUIZ",
            external_id=f"quiz_{question.id}",
        )

    await clear_issued_quiz(user.telegram_id)

    return QuizSubmitResponse(
        is_correct=is_correct,
        correct_index=question.correct_index,
        explanation=question.explanation,
        reward_granted=reward,
        is_winner=is_winner,
        timed_out=timed_out,
        elapsed_ms=elapsed_ms,
        new_balance=user.coin_balance,
        next_available_at=(attempt.last_attempt_at + COOLDOWN).replace(tzinfo=UTC),
    )


@router.get(
    "/leaderboard",
    response_model=QuizLeaderboardResponse,
    status_code=status.HTTP_200_OK,
    summary="Fastest correct answers",
)
async def get_leaderboard(
    user: CurrentUser,
    db: DBSession,
    question_id: int | None = None,
    period: Literal["today", "all"] = "all",
    limit: int = Query(10, ge=1, le=50),
) -> QuizLeaderboardResponse:
    """
    Without ``question_id``: each player's single fastest correct answer
    (``period=today`` limits it to the last 24 h). With ``question_id``:
    the fastest correct answers to that one question.
    """
    quiz_repo = QuizRepository(db)

    if question_id is not None:
        rows = [(a, u, None) for a, u in await quiz_repo.leaderboard(question_id, limit=limit)]
    else:
        since = _utcnow() - COOLDOWN if period == "today" else None
        rows = await quiz_repo.global_leaderboard(limit=limit, since=since)

    entries = [
        QuizLeaderboardEntry(
            rank=i + 1,
            telegram_id=attempt.telegram_id,
            username=u.username,
            full_name=u.full_name,
            photo_url=u.photo_url,
            category=category,
            elapsed_ms=attempt.elapsed_ms,
            reward_granted=attempt.reward_granted,
        )
        for i, (attempt, u, category) in enumerate(rows)
    ]

    return QuizLeaderboardResponse(question_id=question_id, period=period, entries=entries)
