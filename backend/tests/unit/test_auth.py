"""
Auth endpoint tests.
"""

import pytest


@pytest.mark.asyncio
async def test_telegram_login_invalid_init_data(client):
    """Invalid initData (no hash) must be rejected with 401."""
    response = await client.post(
        "/api/v1/auth/telegram",
        json={"init_data": "invalid"},
    )
    assert response.status_code == 401
    assert "initData" in response.json()["detail"]


@pytest.mark.asyncio
async def test_telegram_login_missing_init_data(client):
    """Missing init_data field must trigger validation error (422)."""
    response = await client.post("/api/v1/auth/telegram", json={})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_telegram_login_bad_signature(client):
    """initData with fake hash must be rejected with 401."""
    # Build a fake initData with a hash that will not verify
    fake = "user=%7B%22id%22%3A1%7D&auth_date=9999999999&hash=deadbeef"
    response = await client.post(
        "/api/v1/auth/telegram",
        json={"init_data": fake},
    )
    assert response.status_code == 401
