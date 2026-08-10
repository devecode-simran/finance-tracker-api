"""Unit tests for JWT and password helpers."""

import uuid

from app.core.security import create_access_token, hash_password, verify_password


def test_hash_and_verify_password() -> None:
    hashed = hash_password("SecurePass1!")
    assert hashed != "SecurePass1!"
    assert verify_password("SecurePass1!", hashed)
    assert not verify_password("WrongPass1!", hashed)


def test_create_access_token_is_jwt_string() -> None:
    token = create_access_token(uuid.uuid4())
    assert isinstance(token, str)
    assert len(token.split(".")) == 3
