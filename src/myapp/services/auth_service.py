from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from jose import ExpiredSignatureError, JWTError, jwt
from passlib.context import CryptContext

from myapp.database.repositories import UserRepository
from myapp.models.user import User, UserRole
from myapp.services.exceptions import (
    ExpiredTokenError,
    InvalidCredentialsError,
    InvalidTokenError,
    RefreshTokenReuseError,
)

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


@dataclass
class TokenPair:
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


@dataclass
class _RefreshRecord:
    user_id: int
    family_id: str
    expires_at: datetime
    used: bool = False
    revoked: bool = False


class AuthService:
    """Real JWT access+refresh chain.

    - Access tokens are short-lived, HS256-signed, carrying `sub`/`role`/`exp`/`iat`/`jti`.
    - Refresh tokens are longer-lived, tracked server-side by `jti` within a `family`.
      Refreshing rotates the token (old `jti` is marked used); replaying an already-used
      or revoked refresh token revokes the entire family (reuse detection).
    """

    def __init__(
        self,
        user_repository: UserRepository,
        secret_key: str,
        algorithm: str = "HS256",
        access_token_expire_minutes: int = 15,
        refresh_token_expire_days: int = 7,
    ) -> None:
        self.user_repository = user_repository
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.access_token_expire = timedelta(minutes=access_token_expire_minutes)
        self.refresh_token_expire = timedelta(days=refresh_token_expire_days)
        self._refresh_store: dict[str, _RefreshRecord] = {}

    # --- registration / credential management ---------------------------------

    def register_user(
        self, username: str, email: str, password: str, role: UserRole = UserRole.CUSTOMER
    ) -> User:
        if self.user_repository.find_by_username(username) is not None:
            raise ValueError(f"username '{username}' already taken")
        if self.user_repository.find_by_email(email) is not None:
            raise ValueError(f"email '{email}' already registered")
        user = User(
            username=username,
            email=email,
            password_hash=self._hash_password(password),
            role=role,
        )
        return self.user_repository.save(user)

    def change_password(self, user_id: int, old_password: str, new_password: str) -> bool:
        user = self.user_repository.find_by_id(user_id)
        if user is None or not self._verify_password(old_password, user.password_hash):
            return False
        user.password_hash = self._hash_password(new_password)
        self.user_repository.save(user)
        return True

    # --- login / token issuance --------------------------------------------------

    def authenticate(self, username: str, password: str) -> TokenPair:
        user = self.user_repository.find_by_username(
            username
        ) or self.user_repository.find_by_email(username)
        if (
            user is None
            or not user.is_active
            or not self._verify_password(password, user.password_hash)
        ):
            raise InvalidCredentialsError("invalid username or password")
        family_id = secrets.token_hex(8)
        return self._issue_token_pair(user, family_id)

    def refresh(self, refresh_token: str) -> TokenPair:
        claims = self._decode(refresh_token, expected_type="refresh")
        jti = claims["jti"]
        family_id = claims["family"]
        record = self._refresh_store.get(jti)

        if record is None:
            raise InvalidTokenError("unknown refresh token")

        if record.used or record.revoked:
            self._revoke_family(family_id)
            raise RefreshTokenReuseError("refresh token reuse detected - token family revoked")

        if record.expires_at < datetime.now(UTC):
            raise ExpiredTokenError("refresh token expired")

        record.used = True
        user = self.user_repository.find_by_id(record.user_id)
        if user is None or not user.is_active:
            raise InvalidTokenError("user no longer exists or is inactive")

        return self._issue_token_pair(user, family_id)

    def revoke(self, refresh_token: str) -> None:
        """Logout: revoke the entire family this refresh token belongs to."""
        claims = self._decode(refresh_token, expected_type="refresh", verify_exp=False)
        self._revoke_family(claims["family"])

    def verify_access_token(self, token: str) -> User:
        claims = self._decode(token, expected_type="access")
        user = self.user_repository.find_by_id(int(claims["sub"]))
        if user is None or not user.is_active:
            raise InvalidTokenError("user no longer exists or is inactive")
        return user

    # --- internals -----------------------------------------------------------

    def _issue_token_pair(self, user: User, family_id: str) -> TokenPair:
        access_token = self._create_access_token(user)
        refresh_token, jti, expires_at = self._create_refresh_token(user, family_id)
        self._refresh_store[jti] = _RefreshRecord(
            user_id=user.id, family_id=family_id, expires_at=expires_at
        )
        return TokenPair(access_token=access_token, refresh_token=refresh_token)

    def _create_access_token(self, user: User) -> str:
        now = datetime.now(UTC)
        claims = {
            "sub": str(user.id),
            "role": user.role.value,
            "type": "access",
            "iat": now,
            "exp": now + self.access_token_expire,
            "jti": secrets.token_hex(8),
        }
        return jwt.encode(claims, self.secret_key, algorithm=self.algorithm)

    def _create_refresh_token(self, user: User, family_id: str) -> tuple[str, str, datetime]:
        now = datetime.now(UTC)
        expires_at = now + self.refresh_token_expire
        jti = secrets.token_hex(16)
        claims = {
            "sub": str(user.id),
            "type": "refresh",
            "family": family_id,
            "iat": now,
            "exp": expires_at,
            "jti": jti,
        }
        token = jwt.encode(claims, self.secret_key, algorithm=self.algorithm)
        return token, jti, expires_at

    def _decode(self, token: str, expected_type: str, verify_exp: bool = True) -> dict:
        try:
            claims = jwt.decode(
                token,
                self.secret_key,
                algorithms=[self.algorithm],
                options={"verify_exp": verify_exp},
            )
        except ExpiredSignatureError as exc:
            raise ExpiredTokenError(f"{expected_type} token expired") from exc
        except JWTError as exc:
            raise InvalidTokenError(f"invalid {expected_type} token") from exc

        if claims.get("type") != expected_type:
            raise InvalidTokenError(f"expected a {expected_type} token")
        return claims

    def _revoke_family(self, family_id: str) -> None:
        for record in self._refresh_store.values():
            if record.family_id == family_id:
                record.revoked = True

    @staticmethod
    def _hash_password(password: str) -> str:
        return _pwd_context.hash(password)

    @staticmethod
    def _verify_password(password: str, password_hash: str) -> bool:
        return _pwd_context.verify(password, password_hash)
