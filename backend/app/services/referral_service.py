"""
Referral service — the single place where referral rules live.

Used by the HTTP API (POST /referral/apply, login) and the Telegram bot
(/start ref_<id>), so both entry points enforce identical anti-fraud rules.

Flow
----
1. **Bind** (`apply`): the invitee arrives through `ref_<inviter_id>`. A
   `pending` Referral row is created and `users.referred_by` is set.
   Rules: valid code, not yourself, inviter exists, no A→B→A loops, the invitee
   is a *new* account (created within REFERRAL_APPLY_WINDOW_HOURS) and was never
   referred before (UNIQUE invitee_id).
2. **Qualify** (`try_complete`): the inviter is paid only once the invitee has
   joined the official channel (verified via Bot API). The pending → completed
   flip is an atomic conditional UPDATE, so the reward is paid at most once.
   A per-inviter daily cap limits damage from fake-account farms; capped
   referrals stay pending and are paid on a later check.
"""

import html
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import (
    REFERRAL_APPLY_WINDOW_HOURS,
    REFERRAL_DAILY_REWARD_CAP,
    REWARD_REFERRAL,
)
from app.integrations import telegram as telegram_api
from app.models.referral import Referral, ReferralSource, ReferralStatus
from app.models.user import User
from app.repositories.referral import ReferralRepository
from app.utils.users import display_name

logger = structlog.get_logger(__name__)

REFERRAL_CODE_PREFIX = "ref_"
_CODE_RE = re.compile(r"^ref_(\d{1,20})$")


# ---------------------------------------------------------------- helpers


def referral_code_for(telegram_id: int) -> str:
    return f"{REFERRAL_CODE_PREFIX}{telegram_id}"


def referral_link_for(telegram_id: int) -> str:
    return f"https://t.me/{settings.telegram_bot_username}?start={referral_code_for(telegram_id)}"


FRIEND_CODE_PREFIX = "friend_"
_FRIEND_RE = re.compile(r"^friend_(\d{1,20})$")


def friend_link_for(telegram_id: int) -> str:
    """Deep link encoded in a user's add-friend QR code. Works from any camera app."""
    return f"https://t.me/{settings.telegram_bot_username}?start={FRIEND_CODE_PREFIX}{telegram_id}"


def parse_friend_code(raw: str) -> int | None:
    """telegram_id from a `friend_<id>` /start payload, or None."""
    match = _FRIEND_RE.match((raw or "").strip())
    if not match:
        return None
    tid = int(match.group(1))
    return tid if tid > 0 else None


def parse_referral_code(raw: str) -> int:
    """Return the inviter's telegram_id encoded in `ref_<id>`."""
    match = _CODE_RE.match((raw or "").strip())
    if not match:
        raise ReferralError("invalid_code", "This referral code is not valid.", 400)
    inviter_id = int(match.group(1))
    if inviter_id <= 0:
        raise ReferralError("invalid_code", "This referral code is not valid.", 400)
    return inviter_id


class ReferralError(Exception):
    """A referral rule was violated. `message` is safe to show to end users."""

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


@dataclass(slots=True)
class ApplyResult:
    referral: Referral
    inviter: User
    # False when the same code was already applied earlier (idempotent repeat)
    created: bool


@dataclass(slots=True)
class CompletionResult:
    referral_id: int
    inviter_id: int
    invitee_id: int
    invitee_name: str
    reward: int


# ---------------------------------------------------------------- service


class ReferralService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ReferralRepository(db)

    # ----- bind -----

    async def apply(
        self,
        invitee: User,
        code: str,
        source: str = ReferralSource.WEBAPP,
    ) -> ApplyResult:
        inviter_id = parse_referral_code(code)

        if inviter_id == invitee.telegram_id:
            raise ReferralError("self_referral", "You can't use your own referral link.", 400)

        existing = await self.repo.get_by_invitee(invitee.telegram_id)
        if existing is not None:
            return await self._resolve_existing(existing, inviter_id)

        if invitee.referred_by is not None:
            # Legacy binding without a referrals row — still counts as "referred once".
            raise ReferralError(
                "already_referred", "You have already joined with a referral link.", 409
            )

        if await self.repo.was_rewarded_before(invitee.telegram_id):
            # This Telegram account already earned someone a referral reward,
            # then deleted its UniPrism account and came back. The referral
            # row is gone (cascade) but the inviter's coin transaction is not.
            raise ReferralError(
                "already_referred", "You have already joined with a referral link.", 409
            )

        if not self._is_new_account(invitee):
            raise ReferralError(
                "not_new_user",
                "Referral links only work for new UniPrism users.",
                403,
            )

        inviter = await self.repo.get_user(inviter_id)
        if inviter is None:
            raise ReferralError("inviter_not_found", "This referral link is no longer valid.", 404)

        if inviter.referred_by == invitee.telegram_id:
            raise ReferralError(
                "circular_referral", "You can't use the link of someone you invited.", 400
            )

        referral = await self.repo.create_pending(inviter_id, invitee.telegram_id, source)
        if referral is None:
            # Lost a race with a concurrent apply for the same invitee.
            existing = await self.repo.get_by_invitee(invitee.telegram_id)
            if existing is None:  # pragma: no cover - defensive
                raise ReferralError("conflict", "Please try again.", 409)
            return await self._resolve_existing(existing, inviter_id)

        invitee.referred_by = inviter_id
        await self.db.flush()

        logger.info(
            "referral_bound",
            inviter_id=inviter_id,
            invitee_id=invitee.telegram_id,
            source=source,
        )
        return ApplyResult(referral=referral, inviter=inviter, created=True)

    async def _resolve_existing(self, existing: Referral, inviter_id: int) -> ApplyResult:
        if existing.inviter_id != inviter_id:
            raise ReferralError(
                "already_referred", "You have already joined with a referral link.", 409
            )
        inviter = await self.repo.get_user(inviter_id)
        if inviter is None:  # pragma: no cover - FK cascade makes this impossible
            raise ReferralError("inviter_not_found", "This referral link is no longer valid.", 404)
        return ApplyResult(referral=existing, inviter=inviter, created=False)

    @staticmethod
    def _is_new_account(user: User) -> bool:
        created_at = user.created_at
        if created_at is None:  # just inserted in this transaction
            return True
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=UTC)
        return datetime.now(UTC) - created_at <= timedelta(hours=REFERRAL_APPLY_WINDOW_HOURS)

    # ----- qualify -----

    async def try_complete(
        self,
        invitee_id: int,
        *,
        subscribed: bool | None = None,
    ) -> CompletionResult | None:
        """
        Pay the inviter if the invitee has a pending referral and qualifies.

        `subscribed` lets the bot pass a membership result it already has;
        otherwise the Bot API is queried. Returns the payout, or None.
        """
        referral = await self.repo.get_by_invitee(invitee_id)
        if referral is None or referral.status != ReferralStatus.PENDING:
            return None

        if subscribed is None:
            subscribed = await self._check_subscription(invitee_id)
        if not subscribed:
            return None

        rewarded_today = await self.repo.count_rewarded_last_24h(referral.inviter_id)
        if rewarded_today >= REFERRAL_DAILY_REWARD_CAP:
            logger.warning(
                "referral_daily_cap_reached",
                inviter_id=referral.inviter_id,
                invitee_id=invitee_id,
                cap=REFERRAL_DAILY_REWARD_CAP,
            )
            return None

        if not await self.repo.claim_completion(referral.id, REWARD_REFERRAL):
            return None  # someone else completed it concurrently

        await self.repo.credit_inviter(referral.inviter_id, invitee_id, REWARD_REFERRAL)

        invitee = await self.repo.get_user(invitee_id)
        name = display_name(invitee) if invitee else "Your friend"
        logger.info(
            "referral_completed",
            inviter_id=referral.inviter_id,
            invitee_id=invitee_id,
            reward=REWARD_REFERRAL,
        )
        return CompletionResult(
            referral_id=referral.id,
            inviter_id=referral.inviter_id,
            invitee_id=invitee_id,
            invitee_name=name,
            reward=REWARD_REFERRAL,
        )

    async def has_pending(self, invitee_id: int) -> bool:
        return await self.repo.has_pending_as_invitee(invitee_id)

    @staticmethod
    async def _check_subscription(invitee_id: int) -> bool:
        if not settings.referral_require_channel_subscription:
            return True
        return await telegram_api.is_channel_member(invitee_id)


# ---------------------------------------------------------------- side effects


async def notify_inviter(result: CompletionResult) -> None:
    """Tell the inviter they were paid. Best-effort; never raises."""
    text = (
        f"🎉 <b>{html.escape(result.invitee_name)}</b> joined UniPrism with your invite link!\n\n"
        f"<b>+{result.reward} coins</b> have been added to your wallet."
    )
    markup = {
        "inline_keyboard": [
            [
                {
                    "text": "👥 View my referrals",
                    "web_app": {"url": f"{settings.twa_url.rstrip('/')}/referral"},
                }
            ]
        ]
    }
    try:
        await telegram_api.send_message(result.inviter_id, text, reply_markup=markup)
    except Exception as exc:  # pragma: no cover - client already swallows errors
        logger.warning("referral_notify_failed", inviter_id=result.inviter_id, error=str(exc))


async def complete_pending_referral(invitee_id: int, *, subscribed: bool | None = None) -> bool:
    """
    Standalone unit of work (own session + commit + notification).

    Used from background tasks and the bot, where no request session exists.
    """
    from app.db.session import AsyncSessionLocal

    result: CompletionResult | None = None
    try:
        async with AsyncSessionLocal() as session:
            service = ReferralService(session)
            if not await service.has_pending(invitee_id):
                return False
            result = await service.try_complete(invitee_id, subscribed=subscribed)
            await session.commit()
    except Exception as exc:
        logger.exception("referral_completion_failed", invitee_id=invitee_id, error=str(exc))
        return False

    if result is not None:
        await notify_inviter(result)
        return True
    return False
