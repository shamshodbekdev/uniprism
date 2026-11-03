"""
Social repository — friendships, direct messages and post-call ratings.
"""

from collections.abc import Iterable
from datetime import UTC, datetime

from sqlalchemy import Float, and_, case, cast, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import noload

from app.models.social import DirectMessage, Friendship, FriendshipStatus, UserRating
from app.models.user import User


def _pair(a: int, b: int):
    """WHERE clause matching a friendship row for the unordered pair (a, b)."""
    return or_(
        and_(Friendship.user_id == a, Friendship.friend_id == b),
        and_(Friendship.user_id == b, Friendship.friend_id == a),
    )


def _conversation(a: int, b: int):
    """WHERE clause matching all messages between a and b."""
    return or_(
        and_(DirectMessage.sender_id == a, DirectMessage.receiver_id == b),
        and_(DirectMessage.sender_id == b, DirectMessage.receiver_id == a),
    )


def friendship_state(me: int, f: Friendship | None) -> str:
    if f is None:
        return "none"
    if f.status == FriendshipStatus.ACCEPTED:
        return "friends"
    return "pending_outgoing" if f.user_id == me else "pending_incoming"


class SocialRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    # ------------------------------------------------------------------ users
    async def get_user(self, telegram_id: int) -> User | None:
        stmt = (
            select(User)
            .where(User.telegram_id == telegram_id)
            .options(noload(User.transactions), noload(User.leads))
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def users_by_ids(self, ids: Iterable[int]) -> dict[int, User]:
        ids = set(ids)
        if not ids:
            return {}
        stmt = (
            select(User)
            .where(User.telegram_id.in_(ids))
            .options(noload(User.transactions), noload(User.leads))
        )
        return {u.telegram_id: u for u in (await self.db.execute(stmt)).scalars()}

    # ---------------------------------------------------------------- ratings
    async def get_my_rating(self, rater_id: int, rated_id: int) -> int | None:
        stmt = select(UserRating.score).where(
            UserRating.rater_id == rater_id, UserRating.rated_id == rated_id
        )
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def rate(self, rater_id: int, rated_id: int, score: int) -> User:
        """Insert or update the rater's score, then recompute the target's average."""
        upsert = (
            pg_insert(UserRating)
            .values(rater_id=rater_id, rated_id=rated_id, score=score)
            .on_conflict_do_update(
                constraint="uq_user_ratings_pair",
                set_={"score": score, "updated_at": func.now()},
            )
        )
        await self.db.execute(upsert)

        # Recompute from source of truth in one statement (race-safe, idempotent).
        avg_q = (
            select(func.coalesce(func.round(func.avg(UserRating.score), 2), 0))
            .where(UserRating.rated_id == rated_id)
            .scalar_subquery()
        )
        cnt_q = (
            select(func.count()).where(UserRating.rated_id == rated_id).scalar_subquery()
        )
        await self.db.execute(
            update(User)
            .where(User.telegram_id == rated_id)
            .values(rating_average=cast(avg_q, Float), rating_count=cnt_q)
            .execution_options(synchronize_session=False)
        )
        await self.db.flush()

        user = await self.get_user(rated_id)
        assert user is not None
        await self.db.refresh(user, ["rating_average", "rating_count"])
        return user

    # ------------------------------------------------------------ friendships
    async def get_friendship(self, a: int, b: int) -> Friendship | None:
        stmt = select(Friendship).where(_pair(a, b))
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def request_friend(self, me: int, other: int) -> Friendship:
        """
        Send a friend request. If `other` already asked `me`, accept instead
        (both sides clicked "Add to Friends" — they're friends now).
        """
        f = await self.get_friendship(me, other)
        if f is None:
            f = Friendship(user_id=me, friend_id=other, status=FriendshipStatus.PENDING)
            try:
                async with self.db.begin_nested():
                    self.db.add(f)
            except IntegrityError:
                # Concurrent request from the other side won the race.
                f = await self.get_friendship(me, other)
                assert f is not None
            else:
                return f

        if f.status == FriendshipStatus.PENDING and f.friend_id == me:
            await self._accept(f)
        return f

    async def accept(self, me: int, other: int) -> Friendship | None:
        f = await self.get_friendship(me, other)
        if f is None or f.status != FriendshipStatus.PENDING or f.friend_id != me:
            return None
        await self._accept(f)
        return f

    async def _accept(self, f: Friendship) -> None:
        f.status = FriendshipStatus.ACCEPTED
        f.accepted_at = datetime.now(UTC)
        await self.db.flush()

    async def remove(self, me: int, other: int) -> bool:
        """Unfriend, cancel an outgoing request, or decline an incoming one."""
        result = await self.db.execute(delete(Friendship).where(_pair(me, other)))
        return (result.rowcount or 0) > 0

    async def list_friends(self, me: int) -> list[Friendship]:
        stmt = (
            select(Friendship)
            .where(
                Friendship.status == FriendshipStatus.ACCEPTED,
                or_(Friendship.user_id == me, Friendship.friend_id == me),
            )
            .order_by(Friendship.accepted_at.desc().nulls_last())
        )
        return list((await self.db.execute(stmt)).scalars())

    async def friend_ids_among(self, me: int, others: Iterable[int]) -> set[int]:
        others = set(others)
        if not others:
            return set()
        stmt = select(Friendship.user_id, Friendship.friend_id).where(
            Friendship.status == FriendshipStatus.ACCEPTED,
            or_(
                and_(Friendship.user_id == me, Friendship.friend_id.in_(others)),
                and_(Friendship.friend_id == me, Friendship.user_id.in_(others)),
            ),
        )
        return {
            (b if a == me else a) for a, b in (await self.db.execute(stmt)).all()
        }

    async def list_requests(self, me: int) -> tuple[list[Friendship], list[Friendship]]:
        stmt = (
            select(Friendship)
            .where(
                Friendship.status == FriendshipStatus.PENDING,
                or_(Friendship.user_id == me, Friendship.friend_id == me),
            )
            .order_by(Friendship.created_at.desc())
        )
        rows = list((await self.db.execute(stmt)).scalars())
        incoming = [f for f in rows if f.friend_id == me]
        outgoing = [f for f in rows if f.user_id == me]
        return incoming, outgoing

    async def count_incoming_requests(self, me: int) -> int:
        stmt = select(func.count()).where(
            Friendship.status == FriendshipStatus.PENDING, Friendship.friend_id == me
        )
        return (await self.db.execute(stmt)).scalar_one()

    # -------------------------------------------------------- direct messages
    async def send_message(self, sender_id: int, receiver_id: int, text: str) -> DirectMessage:
        msg = DirectMessage(sender_id=sender_id, receiver_id=receiver_id, text=text)
        self.db.add(msg)
        await self.db.flush()
        await self.db.refresh(msg)
        return msg

    async def get_thread(
        self, me: int, other: int, limit: int, before_id: int | None = None
    ) -> tuple[list[DirectMessage], bool]:
        """Newest `limit` messages (optionally older than `before_id`), oldest first."""
        stmt = select(DirectMessage).where(_conversation(me, other))
        if before_id is not None:
            stmt = stmt.where(DirectMessage.id < before_id)
        stmt = stmt.order_by(DirectMessage.id.desc()).limit(limit + 1)
        rows = list((await self.db.execute(stmt)).scalars())
        has_more = len(rows) > limit
        rows = rows[:limit]
        rows.reverse()
        return rows, has_more

    async def mark_read(self, me: int, other: int) -> int:
        """Mark everything `other` sent to `me` as read."""
        result = await self.db.execute(
            update(DirectMessage)
            .where(
                DirectMessage.sender_id == other,
                DirectMessage.receiver_id == me,
                DirectMessage.is_read.is_(False),
            )
            .values(is_read=True, read_at=func.now())
            .execution_options(synchronize_session=False)
        )
        return result.rowcount or 0

    async def unread_by_sender(self, me: int) -> dict[int, int]:
        stmt = (
            select(DirectMessage.sender_id, func.count())
            .where(DirectMessage.receiver_id == me, DirectMessage.is_read.is_(False))
            .group_by(DirectMessage.sender_id)
        )
        return dict((await self.db.execute(stmt)).all())  # type: ignore[arg-type]

    async def count_unread(self, me: int) -> int:
        stmt = select(func.count()).where(
            DirectMessage.receiver_id == me, DirectMessage.is_read.is_(False)
        )
        return (await self.db.execute(stmt)).scalar_one()

    async def list_conversations(
        self, me: int, limit: int = 50
    ) -> list[tuple[DirectMessage, int]]:
        """One entry per conversation partner: (last message, unread count), newest first."""
        other = case(
            (DirectMessage.sender_id == me, DirectMessage.receiver_id),
            else_=DirectMessage.sender_id,
        ).label("other_id")
        unread = func.sum(
            case(
                (and_(DirectMessage.receiver_id == me, DirectMessage.is_read.is_(False)), 1),
                else_=0,
            )
        ).label("unread")
        grouped = (
            select(other, func.max(DirectMessage.id).label("last_id"), unread)
            .where(or_(DirectMessage.sender_id == me, DirectMessage.receiver_id == me))
            .group_by(other)
            .order_by(func.max(DirectMessage.id).desc())
            .limit(limit)
        )
        rows = (await self.db.execute(grouped)).all()
        if not rows:
            return []

        last_ids = [r.last_id for r in rows]
        msgs = {
            m.id: m
            for m in (
                await self.db.execute(select(DirectMessage).where(DirectMessage.id.in_(last_ids)))
            ).scalars()
        }
        return [(msgs[r.last_id], int(r.unread or 0)) for r in rows if r.last_id in msgs]
