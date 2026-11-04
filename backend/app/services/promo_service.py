"""Promo codes: admin CRUD and user redemption."""

import re
import secrets
import string

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.core.constants import TransactionReason
from app.db.session import AsyncSessionLocal
from app.models.promo import PromoCode, PromoRedemption
from app.models.transaction import CoinTransaction
from app.models.user import User

CODE_RE = re.compile(r"^[A-Z0-9_-]{3,32}$")
_ALPHABET = string.ascii_uppercase.replace("O", "").replace("I", "") + "23456789"


class PromoError(Exception):
    """User-facing promo problem; str(exc) is safe to show."""


def normalize_code(raw: str) -> str:
    return raw.strip().upper()


def generate_code(length: int = 8) -> str:
    return "UNI-" + "".join(secrets.choice(_ALPHABET) for _ in range(length))


async def create_promo(code: str, coins: int, max_uses: int | None, admin_id: int) -> PromoCode:
    code = normalize_code(code)
    if not CODE_RE.match(code):
        raise PromoError("Code must be 3 to 32 characters: letters, digits, '-' or '_'.")
    if coins <= 0 or coins > 100_000:
        raise PromoError("Coins must be between 1 and 100000.")
    if max_uses is not None and max_uses <= 0:
        raise PromoError("Max uses must be positive.")
    async with AsyncSessionLocal() as s:
        promo = PromoCode(code=code, coins=coins, max_uses=max_uses, created_by=admin_id)
        s.add(promo)
        try:
            await s.commit()
        except IntegrityError as exc:
            raise PromoError(f"Code {code} already exists.") from exc
        return promo


async def list_promos(limit: int = 20) -> list[PromoCode]:
    async with AsyncSessionLocal() as s:
        rows = await s.execute(
            select(PromoCode)
            .order_by(PromoCode.is_active.desc(), PromoCode.created_at.desc())
            .limit(limit)
        )
        return list(rows.scalars().all())


async def get_promo(promo_id: int) -> PromoCode | None:
    async with AsyncSessionLocal() as s:
        return await s.get(PromoCode, promo_id)


async def toggle_promo(promo_id: int) -> PromoCode | None:
    async with AsyncSessionLocal() as s:
        promo = await s.get(PromoCode, promo_id)
        if promo is None:
            return None
        promo.is_active = not promo.is_active
        await s.commit()
        return promo


async def delete_promo(promo_id: int) -> bool:
    async with AsyncSessionLocal() as s:
        result = await s.execute(delete(PromoCode).where(PromoCode.id == promo_id))
        await s.commit()
        return result.rowcount > 0


async def redeem(telegram_id: int, raw_code: str) -> tuple[PromoCode, int]:
    """Redeem a code. Returns (promo, new balance); raises PromoError."""
    from app.services.admin_service import NO_RELATIONS

    code = normalize_code(raw_code)
    if not CODE_RE.match(code):
        raise PromoError("That doesn't look like a valid promo code.")
    async with AsyncSessionLocal() as s:
        promo = (
            await s.execute(select(PromoCode).where(PromoCode.code == code).with_for_update())
        ).scalar_one_or_none()
        if promo is None or not promo.is_active:
            raise PromoError("This promo code is invalid or no longer active.")
        if promo.is_exhausted:
            raise PromoError("This promo code has reached its usage limit.")
        already = (
            await s.execute(
                select(PromoRedemption.id).where(
                    PromoRedemption.promo_id == promo.id,
                    PromoRedemption.telegram_id == telegram_id,
                )
            )
        ).first()
        if already:
            raise PromoError("You have already used this promo code.")
        user = (
            await s.execute(
                select(User)
                .options(*NO_RELATIONS)
                .where(User.telegram_id == telegram_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if user is None:
            raise PromoError("Open UniPrism once with /start, then try again.")

        promo.used_count += 1
        user.coin_balance += promo.coins
        s.add(PromoRedemption(promo_id=promo.id, telegram_id=telegram_id))
        s.add(
            CoinTransaction(
                telegram_id=telegram_id,
                amount=promo.coins,
                reason=TransactionReason.PROMO_CODE.value,
                external_id=f"promo_{promo.id}",
            )
        )
        try:
            await s.commit()
        except IntegrityError as exc:  # concurrent double-tap by the same user
            raise PromoError("You have already used this promo code.") from exc
        return promo, user.coin_balance
