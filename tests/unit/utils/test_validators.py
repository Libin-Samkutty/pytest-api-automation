from __future__ import annotations

import pytest

from myapp.utils.validators import (
    ValidationError,
    is_strong_password,
    is_valid_email,
    is_valid_username,
    password_strength,
    validate_email,
    validate_password,
)

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "email,expected",
    [
        ("alice@example.com", True),
        ("alice.b+tag@example.co.uk", True),
        ("not-an-email", False),
        ("missing-domain@", False),
        ("@missing-local.com", False),
        ("has spaces@example.com", False),
    ],
)
def test_is_valid_email(email, expected):
    assert is_valid_email(email) is expected


@pytest.mark.parametrize(
    "username,expected",
    [
        ("alice", True),
        ("alice_123", True),
        ("ab", False),
        ("a" * 33, False),
        ("has space", False),
        ("has-dash", False),
    ],
)
def test_is_valid_username(username, expected):
    assert is_valid_username(username) is expected


@pytest.mark.parametrize(
    "password,expected",
    [
        ("Password123", True),
        ("short1", False),
        ("nodigitshere", False),
        ("12345678", False),
    ],
)
def test_is_strong_password(password, expected):
    assert is_strong_password(password) is expected


@pytest.mark.parametrize(
    "password,expected",
    [
        ("abc", "weak"),
        ("abcdefgh", "weak"),
        ("abcdefgH1", "medium"),
        ("abcdefghijkl", "medium"),
        ("Abcdefghijkl1", "strong"),
        ("Abcdefghijkl1!", "strong"),
    ],
)
def test_password_strength(password, expected):
    assert password_strength(password) == expected


@pytest.mark.parametrize(
    "password,expected_message",
    [
        ("", "Password is required"),
        ("Ab1", "at least 8 characters"),
        ("a" * 129, "not exceed 128 characters"),
        ("lowercase123", "uppercase letter"),
        ("UPPERCASE123", "lowercase letter"),
        ("NoDigitsHere", "digit"),
    ],
)
def test_validate_password_raises_per_rule_message(password, expected_message):
    with pytest.raises(ValidationError, match=expected_message):
        validate_password(password)


def test_validate_password_accepts_valid_password():
    validate_password("Password123")  # does not raise


@pytest.mark.parametrize(
    "email,expected_message",
    [
        ("", "Email is required"),
        ("not-an-email", "Invalid email format"),
    ],
)
def test_validate_email_raises_per_rule_message(email, expected_message):
    with pytest.raises(ValidationError, match=expected_message):
        validate_email(email)


def test_validate_email_accepts_valid_email():
    validate_email("alice@example.com")  # does not raise
