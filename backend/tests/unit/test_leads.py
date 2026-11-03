"""
Lead endpoint tests.
"""

import pytest


@pytest.mark.asyncio
async def test_create_lead_requires_auth(client):
    """POST /leads without token must return 401."""
    response = await client.post(
        "/api/v1/leads",
        json={
            "interest_type": "ESSAY_MENTOR",
            "full_name": "Test User",
            "phone": "+998901234567",
        },
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_list_leads_requires_auth(client):
    """GET /leads without token must return 401."""
    response = await client.get("/api/v1/leads")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_create_lead_missing_interest_type(client):
    """POST /leads without interest_type must return 422 (after auth)."""
    from app.core.security import create_access_token

    token = create_access_token(subject=123456)
    response = await client.post(
        "/api/v1/leads",
        json={"full_name": "Test"},
        headers={"Authorization": f"Bearer {token}"},
    )
    # 422 (validation) OR 404 (user not found)
    assert response.status_code in (422, 404)
