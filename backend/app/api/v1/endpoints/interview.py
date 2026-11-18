"""Interview Simulator endpoints."""

import asyncio
import contextlib
import tempfile
from pathlib import Path

import structlog
from fastapi import APIRouter, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from app.api.v1.deps import CurrentUser, DBSession
from app.core.app_state import is_admin, is_maintenance
from app.core.constants import COST_INTERVIEW_EVAL
from app.core.security import decode_token
from app.db.session import AsyncSessionLocal
from app.integrations.gemini.live import DEFAULT_LIVE_MODEL
from app.repositories.speaking import SpeakingSessionRepository
from app.repositories.user import UserRepository
from app.schemas.interview import (
    InterviewDimensions,
    InterviewEvaluateRequest,
    InterviewEvaluateResponse,
    InterviewQuestion,
    InterviewQuestionsResponse,
)
from app.services.billing import charge, ensure_affordable
from app.services.interview_service import InterviewService, InterviewServiceError
from app.services.live_interview_service import (
    LiveInterviewSession,
    Quota,
    SessionBusyError,
    claim_user_slot,
    clean_field,
    get_quota,
    resolve_persona,
)

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.get("/questions", response_model=InterviewQuestionsResponse)
async def list_questions(category: str = "any", limit: int = 5) -> InterviewQuestionsResponse:
    service = InterviewService()
    questions = service.list_questions(category=category, limit=limit)
    return InterviewQuestionsResponse(questions=[InterviewQuestion(**q) for q in questions])


@router.post("/generate")
async def generate_custom_questions(payload: dict, _user: CurrentUser) -> dict:
    university = payload.get("university", "MIT")
    major = payload.get("major", "Computer Science")
    service = InterviewService()
    questions = await service.generate_questions(university, major)
    return {"questions": questions}


class EvaluateFullRequest(BaseModel):
    questions: list[str]
    answers: list[str]


@router.post("/evaluate-full")
async def evaluate_full(payload: EvaluateFullRequest, _user: CurrentUser):
    service = InterviewService()
    result = await service.evaluate_full_interview(payload.questions, payload.answers)
    return result


@router.post("/transcribe")
async def transcribe_audio(_user: CurrentUser, file: UploadFile = File(...)) -> dict:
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
    ensure_affordable(user, COST_INTERVIEW_EVAL)

    service = InterviewService()
    try:
        result = await service.evaluate(payload)
    except InterviewServiceError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    await charge(
        db,
        user,
        COST_INTERVIEW_EVAL,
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


# ---------- Live voice interview (Gemini Live API) ----------

AUTH_TIMEOUT_SECONDS = 10
# Application close codes (4000-4999): 4400 bad handshake, 4401 auth, 4403 banned,
# 4409 a session is already open, 4429 daily limit reached, 4503 maintenance.
WS_BAD_REQUEST = 4400
WS_UNAUTHORIZED = 4401
WS_FORBIDDEN = 4403
WS_CONFLICT = 4409
WS_DAILY_LIMIT = 4429
WS_UNAVAILABLE = 4503


async def _authenticate_ws(token: object) -> int:
    """Validate the JWT from the first WS message. Returns user id or a close code < 0."""
    if not isinstance(token, str) or not token:
        return -WS_UNAUTHORIZED
    try:
        user_id = int(decode_token(token).get("sub") or 0)
    except (HTTPException, ValueError):
        return -WS_UNAUTHORIZED
    if not user_id:
        return -WS_UNAUTHORIZED
    # Short-lived DB session: never hold a connection for the whole voice call.
    async with AsyncSessionLocal() as db:
        user = await UserRepository(db).get_by_id(user_id)
    if user is None:
        return -WS_UNAUTHORIZED
    if user.is_banned:
        return -WS_FORBIDDEN
    if not is_admin(user.telegram_id) and await is_maintenance():
        return -WS_UNAVAILABLE
    return user_id


@router.websocket("/live")
async def live_interview(websocket: WebSocket) -> None:
    """Live spoken interview, proxied to Gemini Live.

    The first message must be JSON within 10 s:
    ``{"type": "auth", "token": "<JWT>", "persona": "friendly_officer" | "tough_tutor"
    | "ielts_examiner", "university": "...", "major": "..."}``.
    See app/services/live_interview_service.py for the rest of the protocol.
    """
    await websocket.accept()
    try:
        first = await asyncio.wait_for(websocket.receive_json(), AUTH_TIMEOUT_SECONDS)
    except (TimeoutError, ValueError, KeyError, WebSocketDisconnect):
        await _close_quietly(websocket, WS_BAD_REQUEST, "Expected auth message")
        return
    if not isinstance(first, dict) or first.get("type") != "auth":
        await _close_quietly(websocket, WS_BAD_REQUEST, "Expected auth message")
        return

    result = await _authenticate_ws(first.get("token"))
    if result < 0:
        await _close_quietly(websocket, -result, "Not allowed")
        return
    user_id = result

    persona = resolve_persona(first.get("persona"))
    university = clean_field(first.get("university")) or None
    major = clean_field(first.get("major")) or None
    if persona == "ielts_examiner":  # the IELTS test is not about a school
        university = major = None

    try:
        with claim_user_slot(user_id):
            # Quota check + row insert in one short transaction; the slot above
            # stops the same user from racing two connects past the limit.
            async with AsyncSessionLocal() as db, db.begin():
                quota = await get_quota(db, user_id)
                if quota.remaining <= 0:
                    await _close_quietly(websocket, WS_DAILY_LIMIT, "Daily limit reached")
                    return
                row = await SpeakingSessionRepository(db).create(
                    telegram_id=user_id,
                    persona=persona,
                    university=university,
                    major=major,
                    model=DEFAULT_LIVE_MODEL,
                )
                session_id = row.id
            used = quota.used + 1
            session = LiveInterviewSession(
                websocket,
                user_id=user_id,
                persona=persona,
                university=university or "",
                major=major or "",
                ready_info={
                    "session_id": session_id,
                    "quota": Quota(quota.limit, used, quota.resets_at).as_dict(),
                },
            )
            reason = "error"
            try:
                reason = await session.run()
            finally:
                # Always close the row, so a crash never leaves it "running".
                async with AsyncSessionLocal() as db, db.begin():
                    await SpeakingSessionRepository(db).finish(
                        session_id, end_reason=reason, transcript=session.transcript.as_list()
                    )
    except SessionBusyError:
        await _close_quietly(websocket, WS_CONFLICT, "Interview already in progress")
        return
    await _close_quietly(websocket, 1000, "Interview finished")


# Not under /live: LiteSpeed's `websocket /api/v1/interview/live` block
# prefix-matches and would 404 plain HTTP requests below that path.
@router.get("/speaking/quota")
async def live_quota(user: CurrentUser, db: DBSession) -> dict:
    """How many live voice sessions the user has left today."""
    return (await get_quota(db, user.telegram_id)).as_dict()


@router.get("/speaking/sessions")
async def live_sessions(user: CurrentUser, db: DBSession, limit: int = 20) -> dict:
    """The user's finished live voice sessions, newest first, with transcripts."""
    rows = await SpeakingSessionRepository(db).list_for_user(
        user.telegram_id, limit=max(1, min(limit, 50))
    )
    return {
        "sessions": [
            {
                "id": r.id,
                "persona": r.persona,
                "university": r.university,
                "major": r.major,
                "started_at": r.created_at.isoformat(),
                "duration_seconds": r.duration_seconds,
                "end_reason": r.end_reason,
                "transcript": r.transcript,
            }
            for r in rows
        ]
    }


async def _close_quietly(websocket: WebSocket, code: int, reason: str) -> None:
    with contextlib.suppress(Exception):
        await websocket.close(code=code, reason=reason)
