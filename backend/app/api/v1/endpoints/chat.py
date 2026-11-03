"""AI Chat endpoint."""

from datetime import UTC, datetime

import structlog
from fastapi import APIRouter, HTTPException, Request, status

from app.api.v1.deps import CurrentUser
from app.core.rate_limit import client_key, rate_limit
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import ChatService

logger = structlog.get_logger(__name__)

router = APIRouter()


@router.post(
    "/message",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Send a message to UniPrism AI",
)
async def send_message(
    payload: ChatRequest,
    user: CurrentUser,
    request: Request,
) -> ChatResponse:
    """Send a message. Rate-limited to 20/min per IP."""
    await rate_limit(client_key(request, "chat"), max_requests=20, window_seconds=60)

    service = ChatService()
    try:
        reply, refused = await service.reply(payload)
    except Exception as exc:
        logger.error("chat_endpoint_failed", error=str(exc), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="UniPrism AI is temporarily unavailable. Please try again.",
        ) from exc

    return ChatResponse(
        reply=reply,
        refused=refused,
        created_at=datetime.now(UTC),
    )
