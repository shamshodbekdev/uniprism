"""
Typed callback data for every inline button.

Kept in one module (with no aiogram Bot/handler imports) so the API process
can build the same buttons — e.g. Approve/Reject on a new-payment alert.
Packed strings must stay under Telegram's 64-byte callback_data limit.
"""

from aiogram.filters.callback_data import CallbackData


class Nav(CallbackData, prefix="nav"):
    """User-facing navigation: menu, help, subscription check."""

    to: str


class Src(CallbackData, prefix="src"):
    """ "How did you find us?" answer; v is a key of user_alerts.REFERRAL_SOURCES."""

    v: str


class Adm(CallbackData, prefix="adm"):
    """Admin panel sections: home, stats, pay, users, bc, promo, set, maint, close."""

    s: str


class Pay(CallbackData, prefix="pay"):
    """Payment review. a: view | ok | no | rsn | custom; src: p = panel, n = alert."""

    a: str
    id: int = 0
    i: int = 0
    r: int = 0
    src: str = "p"


class Usr(CallbackData, prefix="usr"):
    """User management. a: card | add | sub | amt | custom | ban | ban_ok | unban | msg | recent."""

    a: str
    id: int = 0
    v: int = 0


class Prm(CallbackData, prefix="prm"):
    """Promo codes. a: list | view | toggle | del | del_ok | new | coins | uses | code | regen | create."""

    a: str
    id: int = 0
    v: int = 0


class Bc(CallbackData, prefix="bc"):
    """Broadcast. a: btn | send | cancel | stop."""

    a: str
