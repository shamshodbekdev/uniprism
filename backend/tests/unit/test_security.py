"""
Security utility tests — JWT + Telegram initData.
"""

import pytest

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
)


def test_create_and_decode_access_token():
    token = create_access_token(subject=12345)
    payload = decode_token(token)
    assert payload["sub"] == "12345"
    assert payload["type"] == "access"


def test_create_and_decode_refresh_token():
    token = create_refresh_token(subject=12345)
    payload = decode_token(token)
    assert payload["sub"] == "12345"
    assert payload["type"] == "refresh"


def test_decode_invalid_token():
    from fastapi import HTTPException

    with pytest.raises(HTTPException):
        decode_token("not-a-valid-jwt")
