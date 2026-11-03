"""Interview Simulator endpoints."""

import asyncio
import tempfile
from pathlib import Path

import structlog
from fastapi import APIRouter, File, HTTPException, UploadFile, status
from pydantic import BaseModel

from app.api.v1.deps import CurrentUser, DBSession
from app.core.constants import COST_INTERVIEW_EVAL
from app.repositories.transaction import TransactionRepository
from app.repositories.user import UserRepository
from app.schemas.interview import (
    InterviewDimensions,
    InterviewEvaluateRequest,
    InterviewEvaluateResponse,
    InterviewQuestion,
    InterviewQuestionsResponse,
)
from app.services.interview_service import InterviewService, InterviewServiceError

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.get("/questions", response_model=InterviewQuestionsResponse)
async def list_questions(category: str = "any", limit: int = 5) -> InterviewQuestionsResponse:
    service = InterviewService()
    questions = service.list_questions(category=category, limit=limit)
    return InterviewQuestionsResponse(questions=[InterviewQuestion(**q) for q in questions])


@router.post("/generate")
async def generate_custom_questions(payload: dict) -> dict:
    university = payload.get("university", "MIT")
    major = payload.get("major", "Computer Science")
    service = InterviewService()
    questions = await service.generate_questions(university, major)
    return {"questions": questions}


class EvaluateFullRequest(BaseModel):
    questions: list[str]
    answers: list[str]


@router.post("/evaluate-full")
async def evaluate_full(payload: EvaluateFullRequest):
    service = InterviewService()
    result = await service.evaluate_full_interview(payload.questions, payload.answers)
    return result


@router.post("/transcribe")
async def transcribe_audio(file: UploadFile = File(...)) -> dict:
    service = InterviewService()
    with tempfile.NamedTemporaryFile(delete=False, suffix=".webm") as temp_audio:
        content = await file.read()
        temp_audio.write(content)
        temp_path = temp_audio.name

    try:
        text = await service.transcribe_audio(temp_path)
        return {"text": text}
    finally:
        await asyncio.to_thread(Path(temp_path).unlink, missing_ok=True)


@router.post("/evaluate", response_model=InterviewEvaluateResponse)
async def evaluate_answer(
    payload: InterviewEvaluateRequest,
    user: CurrentUser,
    db: DBSession,
) -> InterviewEvaluateResponse:
    if user.coin_balance < COST_INTERVIEW_EVAL:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=f"Insufficient coins. Need {COST_INTERVIEW_EVAL}.",
        )

    service = InterviewService()
    try:
        result = await service.evaluate(payload)
    except InterviewServiceError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    user_repo = UserRepository(db)
    tx_repo = TransactionRepository(db)
    await user_repo.add_coins(user, -COST_INTERVIEW_EVAL)
    await tx_repo.create(
        telegram_id=user.telegram_id,
        amount=-COST_INTERVIEW_EVAL,
        reason="INTERVIEW_EVAL",
        external_id=f"interview_{payload.question_id}",
    )

    return InterviewEvaluateResponse(
        question_id=payload.question_id,
        question_text=result["question_text"],
        overall_score=result["overall_score"],
        dimensions=InterviewDimensions(**result["dimensions"]),
        strengths=result["strengths"],
        improvements=result["improvements"],
        rewrite_suggestion=result["rewrite_suggestion"],
        coins_spent=COST_INTERVIEW_EVAL,
        remaining_balance=user.coin_balance,
    )
