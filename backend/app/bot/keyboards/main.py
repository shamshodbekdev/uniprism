"""User-facing keyboards: main menu, per-command WebApp shortcuts, subscription gate."""

from urllib.parse import quote, urlencode

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from app.bot.callbacks import Nav, Src
from app.core.config import settings
from app.core.constants import PREMIUM_PRICE_SOM, VIP_PRICE_SOM


def webapp_url(path: str = "/") -> str:
    base = settings.twa_url.rstrip("/")
    return base if path in ("", "/") else f"{base}{path}"


def btn(
    text: str,
    *,
    cb: str | None = None,
    url: str | None = None,
    web: str | None = None,
    style: str | None = None,
) -> InlineKeyboardButton:
    """Button factory. `web` is a Mini App path ("/wallet"); `style` is a Bot API colour."""
    kwargs: dict = {"text": text}
    if cb is not None:
        kwargs["callback_data"] = cb
    elif url is not None:
        kwargs["url"] = url
    elif web is not None:
        kwargs["web_app"] = WebAppInfo(url=webapp_url(web))
    if style:
        kwargs["style"] = style
    return InlineKeyboardButton(**kwargs)


def kb(*rows: list[InlineKeyboardButton]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[list(r) for r in rows if r])


def main_menu_keyboard(ref_code: str | None = None) -> InlineKeyboardMarkup:
    """
    Main menu. `ref_code` (e.g. "ref_123") is forwarded to the Mini App as
    `?ref=` so it can confirm the applied invite to the new user.
    """
    open_path = f"/?{urlencode({'ref': ref_code})}" if ref_code else "/"
    return kb(
        [btn("🚀 Open UniPrism", web=open_path, style="primary")],
        [
            btn("📝 Essay Audit", web="/essay-audit"),
            btn("🎯 Match Rate", web="/match-rate"),
        ],
        [
            btn("🎓 Scholarships", web="/scholarships"),
            btn("🧪 Faculty Connect", web="/faculty-connect"),
        ],
        [
            btn("💬 Ask AI", web="/ai-chat"),
            btn("🎤 Interview Prep", web="/interview"),
        ],
        [
            btn("👛 Wallet", web="/wallet", style="success"),
            btn("🎁 Invite Friends", web="/referral", style="success"),
        ],
        [
            btn("⭐ Premium", cb=Nav(to="premium").pack(), style="primary"),
            btn("❓ Help", cb=Nav(to="help").pack()),
        ],
    )


# (value, button text) for the "How did you find us?" survey, in display order.
REFERRAL_SOURCE_BUTTONS: tuple[tuple[str, str], ...] = (
    ("instagram", "📸 Instagram"),
    ("friends", "👥 Friends / Family"),
    ("telegram", "✈️ Telegram"),
    ("google", "🔍 Google"),
    ("youtube", "▶️ YouTube"),
    ("other", "🌐 Other"),
)


def referral_source_keyboard() -> InlineKeyboardMarkup:
    b = [btn(text, cb=Src(v=value).pack()) for value, text in REFERRAL_SOURCE_BUTTONS]
    return kb(b[0:2], b[2:4], b[4:6])


# Mini App Shop opens that plan's checkout straight away with ?plan=premium|vip.
PREMIUM_CHECKOUT_PATH = "/shop?plan=premium"
VIP_CHECKOUT_PATH = "/shop?plan=vip"


def premium_keyboard(plan: str = "free") -> InlineKeyboardMarkup:
    """/premium: one button per tier, each opening the Shop with that package."""
    premium_label = f"⭐ Premium - {PREMIUM_PRICE_SOM:,} UZS/month"
    vip_label = f"👑 VIP - {VIP_PRICE_SOM:,} UZS/month"
    if plan == "premium":
        premium_label = f"⭐ Extend Premium - {PREMIUM_PRICE_SOM:,} UZS"
        vip_label = f"👑 Upgrade to VIP - {VIP_PRICE_SOM:,} UZS"
    elif plan == "vip":
        vip_label = f"👑 Extend VIP - {VIP_PRICE_SOM:,} UZS"
    rows = [[btn(premium_label, web=PREMIUM_CHECKOUT_PATH, style="primary")]]
    if plan == "vip":  # VIP already includes Premium
        rows = []
    rows.append([btn(vip_label, web=VIP_CHECKOUT_PATH, style="success")])
    if plan == "vip":
        rows.append([btn("👑 Open VIP Club", web="/vip")])
    rows.append([btn("🎤 Open UniSpeak", web="/unispeak")])
    rows.append([btn("🏠 Main menu", cb=Nav(to="menu").pack())])
    return kb(*rows)


def open_page_keyboard(label: str, path: str) -> InlineKeyboardMarkup:
    """Single WebApp shortcut used by /profile, /wallet, /live_chat."""
    return kb(
        [btn(label, web=path, style="primary")],
        [btn("🏠 Main menu", cb=Nav(to="menu").pack())],
    )


def add_friend_keyboard(label: str, telegram_id: int) -> InlineKeyboardMarkup:
    """Opens the Mini App's add-friend page for a scanned QR code."""
    return kb(
        [btn(label, web=f"/add-friend/{telegram_id}", style="primary")],
        [btn("🏠 Main menu", cb=Nav(to="menu").pack())],
    )


def invite_keyboard(link: str) -> InlineKeyboardMarkup:
    share = (
        "https://t.me/share/url?url="
        + quote(link, safe="")
        + "&text="
        + quote("Join me on UniPrism — your AI admissions assistant 🎓", safe="")
    )
    return kb(
        [btn("📤 Share invite link", url=share, style="primary")],
        [btn("👥 My referrals", web="/referral", style="success")],
        [btn("🏠 Main menu", cb=Nav(to="menu").pack())],
    )


def back_to_menu_keyboard() -> InlineKeyboardMarkup:
    return kb([btn("⬅️ Back to menu", cb=Nav(to="menu").pack())])


def subscription_required_keyboard() -> InlineKeyboardMarkup:
    return kb(
        [
            btn(
                f"📢 Join {settings.telegram_channel_username}",
                url=settings.telegram_channel_url,
                style="primary",
            )
        ],
        [btn("✅ I've joined — check", cb=Nav(to="check_sub").pack(), style="success")],
    )
