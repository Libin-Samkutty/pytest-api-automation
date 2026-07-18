from __future__ import annotations

from decimal import Decimal

import pytest

from myapp.utils.helpers import format_price, mask_email, round_currency, slugify, truncate_text

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "value,expected",
    [
        ("Hello World", "hello-world"),
        ("  Multi   Space  ", "multi-space"),
        ("already-lower", "already-lower"),
    ],
)
def test_slugify(value, expected):
    assert slugify(value) == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (Decimal("9.995"), Decimal("10.00")),
        (Decimal("9.994"), Decimal("9.99")),
        (Decimal("10"), Decimal("10.00")),
    ],
)
def test_round_currency(value, expected):
    assert round_currency(value) == expected


@pytest.mark.parametrize(
    "email,expected",
    [
        ("alice@example.com", "a***e@example.com"),
        ("ab@example.com", "a*@example.com"),
        ("no-domain", "no-domain"),
    ],
)
def test_mask_email(email, expected):
    assert mask_email(email) == expected


@pytest.mark.parametrize(
    "amount,currency,expected",
    [
        (Decimal("9.99"), "USD", "$9.99"),
        (Decimal("9.99"), "EUR", "€9.99"),
        (Decimal("9.99"), "GBP", "£9.99"),
        (Decimal("9.99"), "JPY", "¥9.99"),
        (Decimal("9.99"), "AUD", "AUD9.99"),
    ],
)
def test_format_price(amount, currency, expected):
    assert format_price(amount, currency) == expected


@pytest.mark.parametrize(
    "text,max_length,suffix,expected",
    [
        ("short", 10, "...", "short"),
        ("exactly ten", 11, "...", "exactly ten"),
        ("this is too long", 10, "...", "this is..."),
        ("this is too long", 10, "…", "this is t…"),
    ],
)
def test_truncate_text(text, max_length, suffix, expected):
    assert truncate_text(text, max_length, suffix) == expected
