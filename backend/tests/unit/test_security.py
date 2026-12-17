from datetime import timedelta

from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_token,
    verify_password,
)


def test_password_hashing_and_verification() -> None:
    raw = "StrongPass123!"
    hashed = hash_password(raw)

    assert hashed != raw
    assert hashed.startswith("$argon2")
    assert verify_password(raw, hashed) is True
    assert verify_password("WrongPass123!", hashed) is False


def test_access_token_roundtrip_and_expiry() -> None:
    token = create_access_token("user-123", extra_claims={"role": "recruiter"})
    payload = decode_access_token(token)

    assert payload is not None
    assert payload["sub"] == "user-123"
    assert payload["role"] == "recruiter"
    assert decode_access_token(f"{token}tampered") is None

    expired = create_access_token("user-123", expires_delta=timedelta(seconds=-1))
    assert decode_access_token(expired) is None


def test_refresh_token_hashing_is_deterministic_and_opaque() -> None:
    raw = generate_refresh_token()
    assert len(raw) > 32
    assert hash_token(raw) == hash_token(raw)
    assert hash_token(raw) != raw
