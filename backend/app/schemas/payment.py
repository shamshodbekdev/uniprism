"""Pydantic schemas for manual payment requests."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PaymentRequestCreate(BaseModel):
    package_id: str = Field(
        ..., pattern="^(pack_10|pack_50|pack_100|premium_40k|vip_75k|premium_month)$"
    )
    receipt_url: str = Field(..., min_length=3, max_length=512)


class PaymentRequestPublic(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    package_id: str
    amount_som: int
    coins: int
    receipt_url: str
    status: str
    admin_note: str | None = None
    created_at: datetime
    updated_at: datetime


class PaymentRequestAdminList(BaseModel):
    items: list[PaymentRequestPublic]
    total: int
    limit: int
    offset: int


class PaymentApproveRequest(BaseModel):
    admin_note: str | None = None


class PaymentRejectRequest(BaseModel):
    admin_note: str = Field(..., min_length=3, max_length=512)
