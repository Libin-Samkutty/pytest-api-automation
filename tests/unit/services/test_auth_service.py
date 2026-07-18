from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from jose import jwt

from myapp.services.exceptions import (
    ExpiredTokenError,
    InvalidCredentialsError,
    InvalidTokenError,
    RefreshTokenReuseError,
)
from tests.unit.conftest import TEST_SECRET_KEY

pytestmark = pytest.mark.unit


class TestRegistration:
    def test_register_hashes_password_not_plaintext(self, auth_service, user_factory):
        data = user_factory()
        user = auth_service.register_user(data["username"], data["email"], data["password"])
        assert user.password_hash != data["password"]
        assert user.id is not None

    def test_register_duplicate_username_raises(self, auth_service, user_factory):
        data = user_factory()
        auth_service.register_user(data["username"], data["email"], data["password"])
        with pytest.raises(ValueError, match="already taken"):
            auth_service.register_user(data["username"], "other@example.com", "Password123")

    def test_register_duplicate_email_raises(self, auth_service, user_factory):
        data = user_factory()
        auth_service.register_user(data["username"], data["email"], data["password"])
        with pytest.raises(ValueError, match="already registered"):
            auth_service.register_user("otheruser", data["email"], "Password123")


class TestAuthenticateAndSign:
    def test_authenticate_returns_token_pair(self, auth_service, registered_user):
        user, password = registered_user
        pair = auth_service.authenticate(user.username, password)
        assert pair.access_token and pair.refresh_token
        assert pair.token_type == "bearer"

    def test_authenticate_wrong_password_raises(self, auth_service, registered_user):
        user, _ = registered_user
        with pytest.raises(InvalidCredentialsError):
            auth_service.authenticate(user.username, "wrong-password")

    def test_authenticate_unknown_user_raises(self, auth_service):
        with pytest.raises(InvalidCredentialsError):
            auth_service.authenticate("nobody", "whatever")

    def test_access_token_claims(self, auth_service, registered_user):
        user, password = registered_user
        pair = auth_service.authenticate(user.username, password)
        claims = jwt.decode(pair.access_token, TEST_SECRET_KEY, algorithms=["HS256"])
        assert claims["sub"] == str(user.id)
        assert claims["role"] == user.role.value
        assert claims["type"] == "access"
        assert "jti" in claims and "iat" in claims and "exp" in claims

    def test_refresh_token_claims_carry_family(self, auth_service, registered_user):
        user, password = registered_user
        pair = auth_service.authenticate(user.username, password)
        claims = jwt.decode(pair.refresh_token, TEST_SECRET_KEY, algorithms=["HS256"])
        assert claims["type"] == "refresh"
        assert "family" in claims and "jti" in claims


class TestVerifyAccessToken:
    def test_verify_returns_user(self, auth_service, registered_user):
        user, password = registered_user
        pair = auth_service.authenticate(user.username, password)
        verified = auth_service.verify_access_token(pair.access_token)
        assert verified.id == user.id

    def test_verify_rejects_tampered_signature(self, auth_service, registered_user):
        user, password = registered_user
        pair = auth_service.authenticate(user.username, password)
        tampered = pair.access_token[:-4] + ("abcd" if pair.access_token[-4:] != "abcd" else "wxyz")
        with pytest.raises(InvalidTokenError):
            auth_service.verify_access_token(tampered)

    def test_verify_rejects_expired_access_token(self, auth_service, registered_user):
        user, _ = registered_user
        now = datetime.now(UTC)
        expired_claims = {
            "sub": str(user.id),
            "role": user.role.value,
            "type": "access",
            "iat": now - timedelta(minutes=30),
            "exp": now - timedelta(minutes=15),
            "jti": "expired-jti",
        }
        expired_token = jwt.encode(expired_claims, TEST_SECRET_KEY, algorithm="HS256")
        with pytest.raises(ExpiredTokenError):
            auth_service.verify_access_token(expired_token)

    def test_verify_rejects_refresh_token_used_as_access(self, auth_service, registered_user):
        user, password = registered_user
        pair = auth_service.authenticate(user.username, password)
        with pytest.raises(InvalidTokenError):
            auth_service.verify_access_token(pair.refresh_token)


class TestRefreshRotationAndReuseDetection:
    def test_refresh_rotates_to_a_new_pair(self, auth_service, registered_user):
        user, password = registered_user
        original = auth_service.authenticate(user.username, password)
        rotated = auth_service.refresh(original.refresh_token)
        assert rotated.refresh_token != original.refresh_token
        assert rotated.access_token != original.access_token

    def test_rotated_access_token_verifies(self, auth_service, registered_user):
        user, password = registered_user
        original = auth_service.authenticate(user.username, password)
        rotated = auth_service.refresh(original.refresh_token)
        verified = auth_service.verify_access_token(rotated.access_token)
        assert verified.id == user.id

    def test_replaying_a_rotated_refresh_token_raises_reuse_error(
        self, auth_service, registered_user
    ):
        user, password = registered_user
        original = auth_service.authenticate(user.username, password)
        auth_service.refresh(original.refresh_token)  # rotates; original.refresh_token now "used"

        with pytest.raises(RefreshTokenReuseError):
            auth_service.refresh(original.refresh_token)

    def test_reuse_detection_revokes_the_whole_family(self, auth_service, registered_user):
        user, password = registered_user
        original = auth_service.authenticate(user.username, password)
        rotated = auth_service.refresh(original.refresh_token)

        with pytest.raises(RefreshTokenReuseError):
            auth_service.refresh(original.refresh_token)  # trigger family revocation

        # the legitimately-rotated token is now also dead, since its whole family was revoked
        with pytest.raises(RefreshTokenReuseError):
            auth_service.refresh(rotated.refresh_token)

    def test_refresh_with_unknown_token_raises_invalid_token_error(self, auth_service):
        now = datetime.now(UTC)
        bogus_claims = {
            "sub": "1",
            "type": "refresh",
            "family": "unknown-family",
            "iat": now,
            "exp": now + timedelta(days=7),
            "jti": "never-issued-jti",
        }
        bogus_token = jwt.encode(bogus_claims, TEST_SECRET_KEY, algorithm="HS256")
        with pytest.raises(InvalidTokenError):
            auth_service.refresh(bogus_token)

    def test_expired_refresh_token_raises_expired_token_error(self, auth_service, registered_user):
        user, password = registered_user
        pair = auth_service.authenticate(user.username, password)
        claims = jwt.decode(
            pair.refresh_token, TEST_SECRET_KEY, algorithms=["HS256"], options={"verify_exp": False}
        )
        jti = claims["jti"]
        # simulate time passing server-side without needing to sleep or re-sign the JWT
        auth_service._refresh_store[jti].expires_at = datetime.now(UTC) - timedelta(seconds=1)
        with pytest.raises(ExpiredTokenError):
            auth_service.refresh(pair.refresh_token)


class TestRevokeLogout:
    def test_revoke_invalidates_the_refresh_token(self, auth_service, registered_user):
        user, password = registered_user
        pair = auth_service.authenticate(user.username, password)
        auth_service.revoke(pair.refresh_token)
        with pytest.raises(RefreshTokenReuseError):
            auth_service.refresh(pair.refresh_token)

    def test_revoke_does_not_affect_other_login_sessions(self, auth_service, registered_user):
        user, password = registered_user
        session_a = auth_service.authenticate(user.username, password)
        session_b = auth_service.authenticate(user.username, password)

        auth_service.revoke(session_a.refresh_token)

        rotated_b = auth_service.refresh(session_b.refresh_token)
        assert rotated_b.access_token


class TestChangePassword:
    def test_change_password_success(self, auth_service, registered_user):
        user, password = registered_user
        assert auth_service.change_password(user.id, password, "NewPassword123") is True
        assert auth_service.authenticate(user.username, "NewPassword123")

    def test_change_password_wrong_old_password_fails(self, auth_service, registered_user):
        user, _ = registered_user
        assert auth_service.change_password(user.id, "wrong", "NewPassword123") is False
