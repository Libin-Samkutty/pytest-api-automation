from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum


class UserRole(StrEnum):
    CUSTOMER = "customer"
    ADMIN = "admin"
    STAFF = "staff"


@dataclass
class User:
    username: str
    email: str
    password_hash: str
    role: UserRole = UserRole.CUSTOMER
    is_active: bool = True
    id: int | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime | None = None
    following: set[int] = field(default_factory=set)
    followers: set[int] = field(default_factory=set)

    def __post_init__(self) -> None:
        if len(self.username) < 3:
            raise ValueError("username must be at least 3 characters")
        if "@" not in self.email:
            raise ValueError("email must contain '@'")
        if not self.password_hash:
            raise ValueError("password_hash is required")

    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    def is_staff(self) -> bool:
        return self.role in (UserRole.ADMIN, UserRole.STAFF)

    def deactivate(self) -> None:
        self.is_active = False
        self.updated_at = datetime.now(UTC)

    def activate(self) -> None:
        self.is_active = True
        self.updated_at = datetime.now(UTC)
