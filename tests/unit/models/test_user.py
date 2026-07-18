from __future__ import annotations

import pytest

from myapp.models.user import User, UserRole

pytestmark = pytest.mark.unit


def _user(**overrides) -> User:
    defaults = dict(username="alice", email="alice@example.com", password_hash="hashed")
    defaults.update(overrides)
    return User(**defaults)


def test_defaults():
    user = _user()
    assert user.role == UserRole.CUSTOMER
    assert user.is_active is True
    assert user.id is None


@pytest.mark.parametrize("username", ["", "a", "ab"])
def test_username_too_short_raises(username):
    with pytest.raises(ValueError, match="username"):
        _user(username=username)


def test_email_without_at_raises():
    with pytest.raises(ValueError, match="email"):
        _user(email="not-an-email")


def test_empty_password_hash_raises():
    with pytest.raises(ValueError, match="password_hash"):
        _user(password_hash="")


def test_is_admin_and_is_staff():
    assert _user(role=UserRole.ADMIN).is_admin()
    assert _user(role=UserRole.ADMIN).is_staff()
    assert _user(role=UserRole.STAFF).is_staff()
    assert not _user(role=UserRole.STAFF).is_admin()
    assert not _user(role=UserRole.CUSTOMER).is_staff()


def test_activate_deactivate():
    user = _user()
    user.deactivate()
    assert user.is_active is False
    assert user.updated_at is not None
    user.activate()
    assert user.is_active is True
