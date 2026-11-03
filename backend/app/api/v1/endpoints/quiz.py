"""
Quiz endpoints — daily SAT question + atomic winner detection.
"""

from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Request, status
from sqlalchemy import select

from app.api.v1.deps import CurrentUser, DBSession
from app.core.constants import REWARD_FLASH_QUIZ
from app.core.rate_limit import client_key, rate_limit
from app.core.redis_lock import try_win_quiz
from app.models.quiz import QuizQuestion
from app.repositories.quiz import QuizRepository
from app.repositories.transaction import TransactionRepository
from app.repositories.user import UserRepository
from app.schemas.quiz import (
    QuizLeaderboardEntry,
    QuizLeaderboardResponse,
    QuizQuestionPublic,
    QuizSubmitRequest,
    QuizSubmitResponse,
)

router = APIRouter()

QUIZ_WINDOW_SECONDS = 60


@router.get(
    "/daily",
    response_model=QuizQuestionPublic,
    status_code=status.HTTP_200_OK,
    summary="Get the latest quiz question",
)
async def get_daily_question(
    user: CurrentUser,
    db: DBSession,
) -> QuizQuestionPublic:
    """
    Return a quiz question the user has NOT yet answered.
    Each request gives a fresh 60-second window.
    """
    repo = QuizRepository(db)

    # Get all questions, ordered by ID (stable, never changes)
    stmt = select(QuizQuestion).order_by(QuizQuestion.id.asc())
    result = await db.execute(stmt)
    all_questions = list(result.scalars().all())

    if not all_questions:
        raise HTTPException(status_code=404, detail="No quiz questions available.")

    # Find the first unanswered question
    selected: QuizQuestion | None = None
    for q in all_questions:
        attempt = await repo.get_user_attempt(user.telegram_id, q.id)
        if attempt is None:
            selected = q
            break

    if selected is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You've answered all available questions. Come back later.",
        )

    return QuizQuestionPublic(
        id=selected.id,
        category=selected.category,
        question=selected.question,
        options=selected.options,
        published_at=datetime.now(UTC),
        seconds_remaining=QUIZ_WINDOW_SECONDS,
        seconds_total=QUIZ_WINDOW_SECONDS,
    )


@router.post(
    "/submit",
    response_model=QuizSubmitResponse,
    status_code=status.HTTP_200_OK,
    summary="Submit an answer to a quiz question",
)
async def submit_answer(
    payload: QuizSubmitRequest,
    user: CurrentUser,
    db: DBSession,
    request: Request,
) -> QuizSubmitResponse:
    """Submit an answer. The first correct answer wins +2 coins."""
    await rate_limit(client_key(request, "quiz"), max_requests=5, window_seconds=60)

    quiz_repo = QuizRepository(db)
    question = await quiz_repo.get_question(payload.question_id)

    if question is None:
        raise HTTPException(status_code=404, detail="Question not found")

    existing = await quiz_repo.get_user_attempt(user.telegram_id, question.id)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already answered this question",
        )

    is_correct = payload.selected_index == question.correct_index

    reward = 0
    is_winner = False

    if is_correct:
        won = await try_win_quiz(question.id, user.telegram_id)
        if won:
            reward = REWARD_FLASH_QUIZ
            is_winner = True

    await quiz_repo.create_attempt(
        telegram_id=user.telegram_id,
        question_id=question.id,
        selected_index=payload.selected_index,
        is_correct=is_correct,
        elapsed_ms=payload.elapsed_ms,
        reward_granted=reward,
    )

    if reward > 0:
        user_repo = UserRepository(db)
        tx_repo = TransactionRepository(db)
        await user_repo.add_coins(user, reward)
        await tx_repo.create(
            telegram_id=user.telegram_id,
            amount=reward,
            reason="FLASH_QUIZ",
            external_id=f"quiz_{question.id}",
        )

    return QuizSubmitResponse(
        is_correct=is_correct,
        correct_index=question.correct_index,
        explanation=question.explanation,
        reward_granted=reward,
        is_winner=is_winner,
        new_balance=user.coin_balance,
    )


@router.get(
    "/leaderboard",
    response_model=QuizLeaderboardResponse,
    status_code=status.HTTP_200_OK,
    summary="Top 10 fastest correct answers",
)
async def get_leaderboard(
    question_id: int,
    db: DBSession,
    limit: int = 10,
) -> QuizLeaderboardResponse:
    """Return the fastest correct answers for a question."""
    quiz_repo = QuizRepository(db)
    rows = await quiz_repo.leaderboard(question_id, limit=limit)

    entries = [
        QuizLeaderboardEntry(
            telegram_id=attempt.telegram_id,
            username=u.username,
            full_name=u.full_name,
            elapsed_ms=attempt.elapsed_ms,
            reward_granted=attempt.reward_granted,
        )
        for attempt, u in rows
    ]

    return QuizLeaderboardResponse(question_id=question_id, entries=entries)
