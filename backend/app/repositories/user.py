"""
User repository — data access layer for the User model.
"""

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User


class UserRepository:
    """All DB operations on the User entity."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, telegram_id: int) -> User | None:
        stmt = select(User).where(User.telegram_id == telegram_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        stmt = select(User).where(User.username == username)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self,
        telegram_id: int,
        username: str | None = None,
        full_name: str | None = None,
        language_code: str | None = None,
        referred_by: int | None = None,
        photo_url: str | None = None,
    ) -> User:
        user = User(
            telegram_id=telegram_id,
            username=username,
            full_name=full_name,
            language_code=language_code,
            photo_url=photo_url,
            referred_by=referred_by,
            coin_balance=0,
            streak_count=0,
            rating_average=0.0,
            rating_count=0,
        )
        self.db.add(user)
        await self.db.flush()
        return user

    async def update_profile(
        self,
        user: User,
        username: str | None = None,
        full_name: str | None = None,
        language_code: str | None = None,
        phone_number: str | None = None,
        photo_url: str | None = None,
        clear_photo: bool = False,
    ) -> User:
        if username is not None:
            user.username = username
        if full_name is not None:
            user.full_name = full_name
        if language_code is not None:
            user.language_code = language_code
        if phone_number is not None:
            user.phone_number = phone_number
        if photo_url is not None or clear_photo:
            user.photo_url = photo_url
        await self.db.flush()
        return user

    async def update_settings(
        self,
        user: User,
        *,
        full_name: str | None = None,
        notify_push: bool | None = None,
        notify_deadlines: bool | None = None,
        notify_email: bool | None = None,
    ) -> User:
        """Apply Settings-page changes. `None` means "leave unchanged"."""
        if full_name is not None:
            user.full_name = full_name
            user.full_name_customized = True
        if notify_push is not None:
            user.notify_push = notify_push
        if notify_deadlines is not None:
            user.notify_deadlines = notify_deadlines
        if notify_email is not None:
            user.notify_email = notify_email
        await self.db.flush()
        await self.db.refresh(user)
        return user

    async def delete_account(self, telegram_id: int) -> None:
        """
        Permanently delete a user and everything tied to them.

        Every table referencing users.telegram_id has ON DELETE CASCADE
        (transactions, leads, essays, quiz attempts, payments, friendships,
        messages, ratings, referrals). `users.referred_by` is a plain column,
        so invitees of this user are detached explicitly.
        """
        await self.db.execute(
            update(User)
            .where(User.referred_by == telegram_id)
            .values(referred_by=None)
            .execution_options(synchronize_session=False)
        )
        await self.db.execute(
            delete(User)
            .where(User.telegram_id == telegram_id)
            .execution_options(synchronize_session=False)
        )
        await self.db.flush()
        # Drop any stale identity-map copies (e.g. the CurrentUser instance).
        self.db.expunge_all()

    async def add_coins(self, user: User, amount: int) -> User:
        """Atomically adjust the user's coin balance."""
        user.coin_balance += amount
        await self.db.flush()
        return user

    async def get_or_create(
        self,
        telegram_id: int,
        **defaults,
    ) -> tuple[User, bool]:
        """
        Fetch existing user or create a new one.

        Returns:
            (user, created) — created=True if user was newly created.
        """
        user = await self.get_by_id(telegram_id)
        if user:
            return user, False

        user = await self.create(telegram_id=telegram_id, **defaults)
        return user, True
