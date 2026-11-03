"""
Pydantic schemas for authentication endpoints.
"""

from pydantic import BaseModel, Field

from app.schemas.user import UserPublic


class TelegramLoginRequest(BaseModel):
    init_data: str = Field(..., description="Telegram WebApp initData string")


class TelegramLoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserPublic
