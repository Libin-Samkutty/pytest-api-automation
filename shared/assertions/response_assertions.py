from __future__ import annotations

from collections.abc import Iterable
from typing import Any

import httpx
import jsonschema


def assert_status(response: httpx.Response, expected: int) -> None:
    assert (
        response.status_code == expected
    ), f"expected status {expected}, got {response.status_code}: {response.text[:500]}"


def assert_has_keys(body: dict, keys: Iterable[str]) -> None:
    missing = [k for k in keys if k not in body]
    assert not missing, f"response body missing expected keys: {missing} (body={body})"


def assert_matches_schema(body: Any, schema: dict) -> None:
    jsonschema.validate(instance=body, schema=schema)


def assert_response_time_under(response: httpx.Response, max_ms: float) -> None:
    elapsed_ms = response.elapsed.total_seconds() * 1000
    assert elapsed_ms < max_ms, f"response took {elapsed_ms:.0f}ms, limit is {max_ms:.0f}ms"


def assert_no_pii_leak(body: dict, forbidden_keys: Iterable[str] = ("password", "ssn")) -> None:
    leaked = [k for k in forbidden_keys if k in body]
    assert not leaked, f"response leaked sensitive fields: {leaked}"
