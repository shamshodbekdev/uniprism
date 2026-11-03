"""
Pydantic schemas for wallet endpoints.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class TransactionPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    amount: int
    reason: str
    external_id: str | None = None
    created_at: datetime


class WalletSummary(BaseModel):
    coin_balance: int
    total_earned: int
    total_spent: int
    transaction_count: int


class TransactionListResponse(BaseModel):
    items: list[TransactionPublic]
    total: int
    limit: int
    offset: int
