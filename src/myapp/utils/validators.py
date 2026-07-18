from __future__ import annotations

import re

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,32}$")
_MIN_PASSWORD_LENGTH = 8
_MAX_PASSWORD_LENGTH = 128


class ValidationError(Exception):
    """Raised by the `validate_*` functions with a per-rule human message."""


def is_valid_email(value: str) -> bool:
    return bool(_EMAIL_RE.match(value))


def is_valid_username(value: str) -> bool:
    return bool(_USERNAME_RE.match(value))


def is_strong_password(value: str) -> bool:
    if len(value) < 8:
        return False
    has_letter = any(c.isalpha() for c in value)
    has_digit = any(c.isdigit() for c in value)
    return has_letter and has_digit


_SPECIAL_CHAR_RE = re.compile(r"[!@#$%^&*(),.?\":{}|<>]")


def password_strength(value: str) -> str:
    """6-point rubric: length>=8, length>=12, upper, lower, digit, special char."""
    score = 0
    if len(value) >= 8:
        score += 1
    if len(value) >= 12:
        score += 1
    if re.search(r"[A-Z]", value):
        score += 1
    if re.search(r"[a-z]", value):
        score += 1
    if re.search(r"\d", value):
        score += 1
    if _SPECIAL_CHAR_RE.search(value):
        score += 1

    if score <= 2:
        return "weak"
    if score <= 4:
        return "medium"
    return "strong"


def validate_password(value: str) -> None:
    """Raise `ValidationError` with a per-rule message on the first rule violated."""
    if not value:
        raise ValidationError("Password is required")
    if len(value) < _MIN_PASSWORD_LENGTH:
        raise ValidationError(f"Password must be at least {_MIN_PASSWORD_LENGTH} characters")
    if len(value) > _MAX_PASSWORD_LENGTH:
        raise ValidationError(f"Password must not exceed {_MAX_PASSWORD_LENGTH} characters")
    if not re.search(r"[A-Z]", value):
        raise ValidationError("Password must contain an uppercase letter")
    if not re.search(r"[a-z]", value):
        raise ValidationError("Password must contain a lowercase letter")
    if not re.search(r"\d", value):
        raise ValidationError("Password must contain a digit")


def validate_email(value: str) -> None:
    if not value:
        raise ValidationError("Email is required")
    if not is_valid_email(value):
        raise ValidationError("Invalid email format")
