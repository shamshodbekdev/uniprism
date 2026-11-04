"""Admin panel keyboards (inline only). Colours use the Bot API button `style`."""

from aiogram.types import InlineKeyboardMarkup

from app.bot.callbacks import Adm, Bc, Pay, Prm, Usr
from app.bot.keyboards.main import btn, kb
from app.models.promo import PromoCode
from app.models.user import User

REJECT_REASONS: tuple[str, ...] = (
    "Payment was not received",
    "Amount doesn't match the package",
    "Receipt is unclear or incomplete",
    "Duplicate or reused receipt",
)

COIN_PRESETS: tuple[int, ...] = (10, 25, 50, 100, 250, 500)
PROMO_COIN_PRESETS: tuple[int, ...] = (10, 25, 50, 100, 250, 500)
PROMO_USE_PRESETS: tuple[int, ...] = (1, 10, 50, 100, 500)


def _home() -> str:
    return Adm(s="home").pack()


def back_home_button():
    return btn("⬅️ Back to panel", cb=_home())


def panel_home(pending: int, maintenance: bool) -> InlineKeyboardMarkup:
    pay_label = f"💳 Payments · {pending}" if pending else "💳 Payments"
    return kb(
        [
            btn("📊 Statistics", cb=Adm(s="stats").pack(), style="primary"),
            btn(pay_label, cb=Adm(s="pay").pack(), style="success" if pending else "primary"),
        ],
        [
            btn("👥 Users", cb=Adm(s="users").pack(), style="primary"),
            btn("📢 Broadcast", cb=Adm(s="bc").pack(), style="primary"),
        ],
        [
            btn("🎁 Promo codes", cb=Prm(a="list").pack(), style="primary"),
            btn(
                "⚙️ Settings · 🛠" if maintenance else "⚙️ Settings",
                cb=Adm(s="set").pack(),
                style="danger" if maintenance else "primary",
            ),
        ],
        [btn("✖️ Close", cb=Adm(s="close").pack())],
    )


def refresh_back(section: str) -> InlineKeyboardMarkup:
    return kb([btn("🔄 Refresh", cb=Adm(s=section).pack()), back_home_button()])


def back_only() -> InlineKeyboardMarkup:
    return kb([back_home_button()])


# ---------------------------------------------------------------- payments


def payment_review(payment_id: int, index: int, total: int, src: str = "p") -> InlineKeyboardMarkup:
    rows = [
        [
            btn(
                "✅ Approve",
                cb=Pay(a="ok", id=payment_id, i=index, src=src).pack(),
                style="success",
            ),
            btn(
                "❌ Reject", cb=Pay(a="no", id=payment_id, i=index, src=src).pack(), style="danger"
            ),
        ]
    ]
    if src == "p":
        nav = []
        if index > 0:
            nav.append(btn("◀️", cb=Pay(a="view", i=index - 1).pack()))
        nav.append(btn(f"{index + 1} / {total}", cb=Pay(a="view", i=index).pack()))
        if index < total - 1:
            nav.append(btn("▶️", cb=Pay(a="view", i=index + 1).pack()))
        rows.append(nav)
        rows.append([back_home_button()])
    return kb(*rows)


def reject_reasons(payment_id: int, index: int, src: str) -> InlineKeyboardMarkup:
    rows = [
        [btn(reason, cb=Pay(a="rsn", id=payment_id, i=index, r=n, src=src).pack())]
        for n, reason in enumerate(REJECT_REASONS)
    ]
    rows.append(
        [btn("✍️ Write a custom reason", cb=Pay(a="custom", id=payment_id, i=index, src=src).pack())]
    )
    rows.append([btn("⬅️ Cancel", cb=Pay(a="back", id=payment_id, i=index, src=src).pack())])
    return kb(*rows)


def payments_empty() -> InlineKeyboardMarkup:
    return kb([btn("🔄 Refresh", cb=Adm(s="pay").pack()), back_home_button()])


# ---------------------------------------------------------------- users


def users_home() -> InlineKeyboardMarkup:
    return kb(
        [btn("🆕 Recent sign-ups", cb=Usr(a="recent").pack(), style="primary")],
        [back_home_button()],
    )


def user_list(users: list[User]) -> InlineKeyboardMarkup:
    rows = []
    for u in users:
        label = u.full_name or (f"@{u.username}" if u.username else str(u.telegram_id))
        if u.username and u.full_name:
            label = f"{u.full_name} · @{u.username}"
        mark = "🚫 " if u.is_banned else ""
        rows.append([btn(f"{mark}{label}"[:60], cb=Usr(a="card", id=u.telegram_id).pack())])
    rows.append([btn("🔎 New search", cb=Adm(s="users").pack()), back_home_button()])
    return kb(*rows)


def user_card(user: User, is_admin_user: bool) -> InlineKeyboardMarkup:
    uid = user.telegram_id
    if is_admin_user:
        ban_btn = btn("🛡 Admin", cb=Usr(a="card", id=uid).pack())
    elif user.is_banned:
        ban_btn = btn("✅ Unban", cb=Usr(a="unban", id=uid).pack(), style="success")
    else:
        ban_btn = btn("🚫 Ban", cb=Usr(a="ban", id=uid).pack(), style="danger")
    return kb(
        [
            btn("➕ Add coins", cb=Usr(a="add", id=uid).pack(), style="success"),
            btn("➖ Remove coins", cb=Usr(a="sub", id=uid).pack(), style="danger"),
        ],
        [ban_btn, btn("✉️ Message", cb=Usr(a="msg", id=uid).pack(), style="primary")],
        [
            btn("🔄 Refresh", cb=Usr(a="card", id=uid).pack()),
            btn("⬅️ Users", cb=Adm(s="users").pack()),
        ],
    )


def coin_amounts(uid: int, sign: int) -> InlineKeyboardMarkup:
    prefix = "+" if sign > 0 else "−"
    buttons = [
        btn(
            f"{prefix}{v}",
            cb=Usr(a="amt", id=uid, v=v * sign).pack(),
            style="success" if sign > 0 else "danger",
        )
        for v in COIN_PRESETS
    ]
    return kb(
        buttons[:3],
        buttons[3:],
        [btn("✍️ Custom amount", cb=Usr(a="custom", id=uid, v=sign).pack())],
        [btn("⬅️ Back to user", cb=Usr(a="card", id=uid).pack())],
    )


def ban_confirm(uid: int) -> InlineKeyboardMarkup:
    return kb(
        [
            btn("🚫 Yes, ban", cb=Usr(a="ban_ok", id=uid).pack(), style="danger"),
            btn("Cancel", cb=Usr(a="card", id=uid).pack()),
        ]
    )


def back_to_user(uid: int) -> InlineKeyboardMarkup:
    return kb([btn("⬅️ Back to user", cb=Usr(a="card", id=uid).pack())])


# ---------------------------------------------------------------- broadcast


def broadcast_prompt() -> InlineKeyboardMarkup:
    return kb([btn("✖️ Cancel", cb=Bc(a="cancel").pack())])


def broadcast_confirm(with_button: bool) -> InlineKeyboardMarkup:
    return kb(
        [
            btn(
                "🔘 'Open UniPrism' button: ON"
                if with_button
                else "🔘 'Open UniPrism' button: OFF",
                cb=Bc(a="btn").pack(),
            )
        ],
        [
            btn("✅ Send to everyone", cb=Bc(a="send").pack(), style="success"),
            btn("✖️ Cancel", cb=Bc(a="cancel").pack(), style="danger"),
        ],
    )


def broadcast_running() -> InlineKeyboardMarkup:
    return kb([btn("⏹ Stop broadcast", cb=Bc(a="stop").pack(), style="danger")])


# ---------------------------------------------------------------- promo codes


def promo_list(promos: list[PromoCode]) -> InlineKeyboardMarkup:
    rows = []
    for p in promos[:10]:
        dot = "🟢" if p.is_active and not p.is_exhausted else "⚪️"
        uses = f"{p.used_count}/{p.max_uses}" if p.max_uses else f"{p.used_count}/∞"
        rows.append(
            [btn(f"{dot} {p.code} · {p.coins}🪙 · {uses}", cb=Prm(a="view", id=p.id).pack())]
        )
    rows.append([btn("➕ New promo code", cb=Prm(a="new").pack(), style="success")])
    rows.append([back_home_button()])
    return kb(*rows)


def promo_detail(promo: PromoCode) -> InlineKeyboardMarkup:
    return kb(
        [
            btn(
                "⏸ Deactivate" if promo.is_active else "▶️ Activate",
                cb=Prm(a="toggle", id=promo.id).pack(),
                style="primary",
            ),
            btn("🗑 Delete", cb=Prm(a="del", id=promo.id).pack(), style="danger"),
        ],
        [btn("⬅️ Promo codes", cb=Prm(a="list").pack())],
    )


def promo_delete_confirm(promo_id: int) -> InlineKeyboardMarkup:
    return kb(
        [
            btn("🗑 Yes, delete", cb=Prm(a="del_ok", id=promo_id).pack(), style="danger"),
            btn("Cancel", cb=Prm(a="view", id=promo_id).pack()),
        ]
    )


def promo_coins() -> InlineKeyboardMarkup:
    b = [btn(f"{v} 🪙", cb=Prm(a="coins", v=v).pack(), style="primary") for v in PROMO_COIN_PRESETS]
    return kb(b[:3], b[3:], [btn("⬅️ Cancel", cb=Prm(a="list").pack())])


def promo_uses() -> InlineKeyboardMarkup:
    b = [btn(f"{v}×", cb=Prm(a="uses", v=v).pack(), style="primary") for v in PROMO_USE_PRESETS]
    return kb(
        b[:3],
        [*b[3:], btn("♾ Unlimited", cb=Prm(a="uses", v=0).pack(), style="primary")],
        [btn("⬅️ Cancel", cb=Prm(a="list").pack())],
    )


def promo_review() -> InlineKeyboardMarkup:
    return kb(
        [btn("✅ Create code", cb=Prm(a="create").pack(), style="success")],
        [
            btn("🎲 New random code", cb=Prm(a="regen").pack()),
            btn("✍️ Type my own", cb=Prm(a="code").pack()),
        ],
        [btn("⬅️ Cancel", cb=Prm(a="list").pack())],
    )


def wizard_cancel(to: str = "list") -> InlineKeyboardMarkup:
    return kb([btn("⬅️ Cancel", cb=Prm(a=to).pack())])


# ---------------------------------------------------------------- settings


def settings_kb(maintenance: bool) -> InlineKeyboardMarkup:
    return kb(
        [
            btn(
                "🟢 Turn maintenance OFF" if maintenance else "🛠 Turn maintenance ON",
                cb=Adm(s="maint").pack(),
                style="success" if maintenance else "danger",
            )
        ],
        [btn("🔄 Refresh", cb=Adm(s="set").pack()), back_home_button()],
    )
