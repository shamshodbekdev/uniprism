"""
Wallet endpoint tests.
"""

import pytest


@pytest.mark.asyncio
async def test_wallet_requires_auth(client):
    """GET /wallet without token must return 401."""
    response = await client.get("/api/v1/wallet")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_wallet_transactions_requires_auth(client):
    """GET /wallet/transactions without token must return 401."""
    response = await client.get("/api/v1/wallet/transactions")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_wallet_summary_with_invalid_token(client):
    """GET /wallet with malformed token must return 401."""
    response = await client.get(
        "/api/v1/wallet",
        headers={"Authorization": "Bearer not-a-valid-token"},
    )
    assert response.status_code == 401
