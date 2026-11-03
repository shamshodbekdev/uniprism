"""User presentation helpers shared across endpoints."""

from urllib.parse import urlparse

from app.models.user import User

_PHOTO_URL_MAX = 512


def display_name(user: User) -> str:
    """Public name: full name, else @username, else a stable fallback."""
    if user.full_name and user.full_name.strip():
        return user.full_name.strip()[:64]
    if user.username:
        return f"@{user.username}"
    return f"User #{user.telegram_id}"


def clean_photo_url(raw: object) -> str | None:
    """Accept only a reasonably sized absolute https URL (Telegram userpic)."""
    if not isinstance(raw, str):
        return None
    url = raw.strip()
    if not url or len(url) > _PHOTO_URL_MAX:
        return None
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        return None
    return url
