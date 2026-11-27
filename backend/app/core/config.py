"""
Application configuration using Pydantic Settings.
Loads from .env file and environment variables.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---------- App ----------
    app_name: str = "UniPrism"
    app_env: Literal["development", "staging", "production"] = "development"
    app_debug: bool = True
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_secret_key: str = Field(
        default="change-me-in-production",
        min_length=16,
    )

    # ---------- CORS ----------
    cors_origins: str = "http://localhost:5173,https://uniprism.site,https://uniprism.hosfer.com"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    # ---------- Database ----------
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "uniprism"
    postgres_password: str = "uniprism_dev_password"
    postgres_db: str = "uniprism"
    database_url: str | None = None

    @property
    def sqlalchemy_dsn(self) -> str:
        """Async SQLAlchemy DSN."""
        if self.database_url:
            return self.database_url
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # ---------- Redis ----------
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str = ""
    redis_url: str | None = None

    @property
    def redis_dsn(self) -> str:
        """Redis DSN."""
        if self.redis_url:
            return self.redis_url
        auth = f":{self.redis_password}@" if self.redis_password else ""
        return f"redis://{auth}{self.redis_host}:{self.redis_port}/{self.redis_db}"

    # ---------- Telegram Bot ----------
    telegram_bot_token: str = ""
    telegram_bot_username: str = "UniPrismBot"
    telegram_webhook_secret: str = "change-me"
    admin_ids: str = ""
    # Public channel users must join (bot gate + referral qualification)
    telegram_channel_username: str = "@Uni_Prism"
    telegram_channel_url: str = "https://t.me/uni_prism"
    # VIP 1-on-1 support: the admin / mentor chat VIP users are sent to.
    vip_support_url: str = "https://t.me/uniprism_support"

    @property
    def admin_ids_list(self) -> list[int]:
        return [int(x.strip()) for x in self.admin_ids.split(",") if x.strip().isdigit()]

    # Chat(s) that get "new subscriber" / "user left" alerts (comma-separated).
    user_alert_chat_ids: str = "1237002760"

    @property
    def user_alert_chat_ids_list(self) -> list[int]:
        return [int(x.strip()) for x in self.user_alert_chat_ids.split(",") if x.strip().isdigit()]

    # ---------- Telegram Mini App ----------
    twa_url: str = "https://uniprism.site/app"
    twa_init_data_max_age: int = 86400  # 24 hours

    # ---------- Referrals ----------
    # The inviter is rewarded only after the invitee joins the channel
    # (verified via Bot API getChatMember). Disable only for local development.
    referral_require_channel_subscription: bool = True

    # ---------- JWT ----------
    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60
    jwt_refresh_token_expire_days: int = 30

    # ---------- LiveKit ----------
    livekit_api_key: str = "devkey"
    livekit_api_secret: str = "secret"
    # Public URL the BROWSER connects to (must be wss:// on an https site)
    livekit_public_url: str = "wss://uniprism.site/livekit"
    livekit_room: str = "uniprism-live"
    # Server-side RoomService (create/list rooms). Docker gateway → host:7880.
    livekit_api_url: str = "http://172.18.0.1:7880"
    livekit_token_ttl_minutes: int = 120

    # ---------- Gemini AI ----------
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_max_tokens: int = 4096
    gemini_timeout_seconds: int = 60

    # ---------- Payments ----------
    click_merchant_id: str = ""
    click_service_id: str = ""
    click_secret_key: str = ""

    payme_merchant_id: str = ""
    payme_secret_key: str = ""

    # ---------- Misc ----------
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
