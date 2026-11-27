"""Interview Simulator endpoints."""

import asyncio
import contextlib
import dataclasses
import tempfile
from pathlib import Path

import structlog
from fastapi import APIRouter, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel

from app.api.v1.deps import CurrentUser, DBSession
from app.core.app_state import is_admin, is_maintenance
from app.core.constants import COST_INTERVIEW_EVAL
from app.core.security import decode_token
from app.db.session import AsyncSessionLocal
from app.integrations.gemini.live import DEFAULT_LIVE_MODEL
from app.integrations.gemini.prompts.unispeak import (
    MODES,
    Scenario,
    resolve_gender,
    resolve_scenario,
)
from app.models.speaking import SpeakingSession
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
    SessionBusyError,
    claim_user_slot,
    clean_field,
    get_quota,
    is_counted,
    mentor_notes,
    stored_end_reason,
)
from app.services.premium import PLAN_VIP, is_premium
from app.services.unispeak_scoring import (
    MIN_WORDS_TO_SCORE,
    ScoringError,
    score_session,
    user_word_count,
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


# ---------- UniSpeak: live voice sessions (Gemini Live API) ----------

AUTH_TIMEOUT_SECONDS = 10
# Application close codes (4000-4999): 4400 bad handshake, 4401 auth, 4402 VIP-only
# scenario, 4403 banned, 4409 a session is already open, 4429 daily limit reached,
# 4503 maintenance.
WS_BAD_REQUEST = 4400
WS_UNAUTHORIZED = 4401
WS_VIP_ONLY = 4402
WS_FORBIDDEN = 4403
WS_CONFLICT = 4409
WS_DAILY_LIMIT = 4429
WS_UNAVAILABLE = 4503

# Scoring jobs in flight (single uvicorn worker). "Get my score" on the history
# screen joins a running job instead of scoring the same session twice.
_scoring: dict[int, asyncio.Future[dict]] = {}
# The history endpoint must answer before the proxy's 60 s timeout.
HTTP_SCORING_WAIT_SECONDS = 50

# "Priority AI": free-plan scoring jobs share this many slots and queue when
# they are full; Premium and VIP jobs never wait for a slot.
FREE_SCORING_SLOTS = 3
_free_scoring = asyncio.Semaphore(FREE_SCORING_SLOTS)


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
    """UniSpeak live session, proxied to Gemini Live, then scored.

    The first message must be JSON within 10 s:
    ``{"type": "auth", "token": "<JWT>", "scenario": "ielts_part2", "voice": "female" |
    "male", "uzbek": true, "university": "...", "major": "..."}`` (school fields only
    for admissions scenarios; ``uzbek`` lets the AI help in Uzbek, default on). See app/services/live_interview_service.py for the rest.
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

    # "persona" is the first release's field name (old cached clients).
    scenario = resolve_scenario(first.get("scenario") or first.get("persona"))
    gender = resolve_gender(first.get("voice"))
    uzbek = first.get("uzbek") is not False
    university = major = None
    if scenario.needs_school:
        university = clean_field(first.get("university")) or None
        major = clean_field(first.get("major")) or None

    session: LiveInterviewSession | None = None
    reason = "error"
    try:
        with claim_user_slot(user_id):
            # Quota check + row insert in one short transaction; the slot above
            # stops the same user from racing two connects past the limit.
            async with AsyncSessionLocal() as db, db.begin():
                quota = await get_quota(db, user_id)
                if scenario.vip_only and quota.plan != PLAN_VIP:
                    await _close_quietly(websocket, WS_VIP_ONLY, "VIP only")
                    return
                if quota.remaining <= 0:
                    await _close_quietly(websocket, WS_DAILY_LIMIT, "Daily limit reached")
                    return
                notes = await mentor_notes(db, user_id) if scenario.vip_only else ""
                row = await SpeakingSessionRepository(db).create(
                    telegram_id=user_id,
                    mode=scenario.mode,
                    persona=scenario.key,
                    voice=gender,
                    university=university,
                    major=major,
                    model=DEFAULT_LIVE_MODEL,
                )
                session_id = row.id
            session = LiveInterviewSession(
                websocket,
                user_id=user_id,
                scenario=scenario,
                gender=gender,
                university=university or "",
                major=major or "",
                uzbek=uzbek,
                notes=notes,
                ready_info={
                    "session_id": session_id,
                    "quota": dataclasses.replace(quota, used=quota.used + 1).as_dict(),
                },
            )
            try:
                reason = await session.run()
            finally:
                # Always close the row, so a crash never leaves it "running".
                turns = session.transcript.as_list()
                async with AsyncSessionLocal() as db, db.begin():
                    await SpeakingSessionRepository(db).finish(
                        session_id,
                        end_reason=stored_end_reason(reason, turns),
                        transcript=turns,
                    )
    except SessionBusyError:
        await _close_quietly(websocket, WS_CONFLICT, "Session already in progress")
        return

    # Scored outside the slot, so the user can start another session meanwhile.
    # A user who closed the app still gets the score saved to their history.
    if reason != "connect_failed":
        await _score_live_session(
            websocket,
            session_id,
            session,
            connected=reason != "client_disconnected",
            university=university,
            major=major,
            priority=quota.unlimited,
        )
    await _close_quietly(websocket, 1000, "Session finished")


async def _score_live_session(
    websocket: WebSocket,
    session_id: int,
    session: LiveInterviewSession,
    *,
    connected: bool,
    university: str | None,
    major: str | None,
    priority: bool = False,
) -> None:
    async def send(payload: dict) -> None:
        if connected:
            with contextlib.suppress(Exception):
                await websocket.send_json(payload)

    turns = session.transcript.as_list()
    if user_word_count(turns) < MIN_WORDS_TO_SCORE:
        await send({"type": "evaluation_unavailable", "reason": "too_short"})
        return
    await send({"type": "evaluating"})
    try:
        result = await _score_once(
            session_id,
            session.scenario,
            turns,
            audio_wav=session.recorder.wav(),
            university=university,
            major=major,
            priority=priority,
        )
    except ScoringError as exc:
        await send({"type": "evaluation_unavailable", "reason": exc.reason})
        return
    await send({"type": "evaluation", "session_id": session_id, "result": result})


async def _score_once(
    session_id: int,
    scenario: Scenario,
    turns: list[dict[str, str]],
    *,
    audio_wav: bytes | None,
    university: str | None,
    major: str | None,
    priority: bool = False,
) -> dict:
    """Score and save a session, or join the job already scoring it.
    Paid plans (``priority``) skip the free-plan scoring queue."""
    running = _scoring.get(session_id)
    if running is not None:
        return await asyncio.shield(running)

    async def job() -> dict:
        async with contextlib.nullcontext() if priority else _free_scoring:
            result = await score_session(
                scenario, turns, audio_wav=audio_wav, university=university, major=major
            )
        async with AsyncSessionLocal() as db, db.begin():
            await SpeakingSessionRepository(db).save_evaluation(session_id, result)
        return result

    task = asyncio.ensure_future(job())
    _scoring[session_id] = task
    task.add_done_callback(lambda _t: _scoring.pop(session_id, None))
    # Shielded: a client that leaves mid-way never cancels the saved score.
    return await asyncio.shield(task)


# Not under /live: LiteSpeed's `websocket /api/v1/interview/live` block
# prefix-matches and would 404 plain HTTP requests below that path.
@router.get("/speaking/quota")
async def live_quota(user: CurrentUser, db: DBSession) -> dict:
    """How many live voice sessions the user has left today."""
    return (await get_quota(db, user.telegram_id)).as_dict()


def _session_summary(row: SpeakingSession) -> dict:
    scenario = resolve_scenario(row.persona)
    return {
        "id": row.id,
        "mode": row.mode,
        "scenario": row.persona,
        "title": scenario.title,
        "persona_name": scenario.persona_name(row.voice or "female"),
        "voice": row.voice,
        "university": row.university,
        "major": row.major,
        "started_at": row.created_at,
        "duration_seconds": row.duration_seconds,
        "end_reason": row.end_reason,
        "turn_count": row.turn_count,
        "score": row.score,
        "score_label": row.score_label,
        "evaluated": row.evaluation is not None,
        "counted": is_counted(row.end_reason or ""),
    }


def _session_detail(row: SpeakingSession) -> dict:
    words = user_word_count(row.transcript or [])
    return {
        **_session_summary(row),
        "transcript": row.transcript,
        "evaluation": row.evaluation,
        "user_words": words,
        "scorable": words >= MIN_WORDS_TO_SCORE,
    }


@router.get("/speaking/sessions")
async def live_sessions(
    user: CurrentUser, db: DBSession, limit: int = 20, mode: str | None = None
) -> dict:
    """The user's finished UniSpeak sessions, newest first (no transcripts)."""
    rows = await SpeakingSessionRepository(db).list_for_user(
        user.telegram_id,
        limit=max(1, min(limit, 50)),
        mode=mode if mode in MODES else None,
    )
    return jsonable_encoder({"sessions": [_session_summary(r) for r in rows]})


@router.get("/speaking/sessions/{session_id}")
async def live_session_detail(session_id: int, user: CurrentUser, db: DBSession) -> dict:
    """One session with its transcript and score report."""
    row = await SpeakingSessionRepository(db).get_for_user(session_id, user.telegram_id)
    if row is None or row.end_reason is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return jsonable_encoder(_session_detail(row))


@router.post("/speaking/sessions/{session_id}/evaluate")
async def evaluate_live_session(session_id: int, user: CurrentUser, db: DBSession) -> dict:
    """Score a finished session that has no report yet (transcript only, no audio).

    Used when live scoring failed or the user left before it finished.
    Idempotent: an already-scored session is returned as is.
    """
    repo = SpeakingSessionRepository(db)
    row = await repo.get_for_user(session_id, user.telegram_id)
    if row is None or row.end_reason is None:
        raise HTTPException(status_code=404, detail="Session not found")
    if row.evaluation is not None:
        return jsonable_encoder(_session_detail(row))
    if user_word_count(row.transcript) < MIN_WORDS_TO_SCORE:
        raise HTTPException(
            status_code=422, detail="You didn't speak enough in this session to score it."
        )
    try:
        result = await asyncio.wait_for(
            _score_once(
                session_id,
                resolve_scenario(row.persona),
                row.transcript,
                audio_wav=None,
                university=row.university,
                major=row.major,
                priority=is_premium(user),
            ),
            HTTP_SCORING_WAIT_SECONDS,
        )
    except ScoringError as exc:
        raise HTTPException(
            status_code=503, detail="Scoring is busy right now. Please try again in a minute."
        ) from exc
    except TimeoutError as exc:  # the job keeps running and saves the score
        raise HTTPException(
            status_code=503,
            detail="Scoring is taking longer than usual. Open this session again in a minute.",
        ) from exc
    return jsonable_encoder(
        {
            **_session_detail(row),
            "evaluation": result,
            "score": result["headline"]["value"],
            "score_label": result["headline"]["label"],
            "evaluated": True,
        }
    )


async def _close_quietly(websocket: WebSocket, code: int, reason: str) -> None:
    with contextlib.suppress(Exception):
        await websocket.close(code=code, reason=reason)
