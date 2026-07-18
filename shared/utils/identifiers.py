"""Reusable unique-ID/email/prefix helpers, importable from anywhere in the suite.

`DataFactory`'s own `_prefix()` and future factories should build on these
instead of duplicating UUID logic inline.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime


def generate_unique_id(length: int = 12) -> str:
    return uuid.uuid4().hex[:length]


def generate_test_prefix() -> str:
    timestamp = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    short = uuid.uuid4().hex[:6]
    return f"pyapi_{timestamp}_{short}"


def generate_unique_email(prefix: str | None = None) -> str:
    prefix = prefix or "pyapi"
    return f"{prefix}_{uuid.uuid4().hex[:8]}@test.pyapi.example"
