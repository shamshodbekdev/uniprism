"""
Pydantic schemas for lead endpoints.
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class LeadCreateRequest(BaseModel):
    """Payload to create a B2B lead."""

    full_name: str | None = Field(None, max_length=128)
    phone: str | None = Field(None, max_length=32)
    interest_type: str = Field(..., max_length=64)
    source: str | None = Field(None, max_length=64)


class LeadPublic(BaseModel):
    """Public lead data returned to the client."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str | None = None
    phone: str | None = None
    interest_type: str
    status: str
    source: str | None = None
    created_at: datetime


class LeadListResponse(BaseModel):
    items: list[LeadPublic]
    total: int
