from __future__ import annotations

from datetime import timedelta

import httpx
import jsonschema
import pytest

from shared.assertions.response_assertions import (
    assert_has_keys,
    assert_matches_schema,
    assert_no_pii_leak,
    assert_response_time_under,
    assert_status,
)

pytestmark = pytest.mark.unit


def _response(status_code: int = 200, json: dict | None = None) -> httpx.Response:
    return httpx.Response(status_code, json=json or {})


def test_assert_status_passes_on_match():
    assert_status(_response(200), 200)


def test_assert_status_fails_on_mismatch():
    with pytest.raises(AssertionError, match="expected status 200"):
        assert_status(_response(404), 200)


def test_assert_has_keys_passes_when_all_present():
    assert_has_keys({"id": 1, "name": "x"}, ["id", "name"])


def test_assert_has_keys_fails_listing_missing_keys():
    with pytest.raises(AssertionError, match=r"\['email'\]"):
        assert_has_keys({"id": 1}, ["id", "email"])


def test_assert_matches_schema_passes_on_valid_body():
    schema = {"type": "object", "required": ["id"], "properties": {"id": {"type": "integer"}}}
    assert_matches_schema({"id": 1}, schema)


def test_assert_matches_schema_raises_on_invalid_body():
    schema = {"type": "object", "required": ["id"], "properties": {"id": {"type": "integer"}}}
    with pytest.raises(jsonschema.ValidationError):
        assert_matches_schema({"id": "not-an-int"}, schema)


def test_assert_response_time_under_passes_when_fast():
    response = _response()
    response.elapsed = timedelta(milliseconds=50)
    assert_response_time_under(response, max_ms=500)


def test_assert_response_time_under_fails_when_slow():
    response = _response()
    response.elapsed = timedelta(milliseconds=900)
    with pytest.raises(AssertionError, match="limit is 500ms"):
        assert_response_time_under(response, max_ms=500)


def test_assert_no_pii_leak_passes_when_clean():
    assert_no_pii_leak({"id": 1, "username": "alice"})


def test_assert_no_pii_leak_fails_on_default_forbidden_keys():
    with pytest.raises(AssertionError, match="password"):
        assert_no_pii_leak({"id": 1, "password": "hunter2"})


def test_assert_no_pii_leak_supports_custom_forbidden_keys():
    with pytest.raises(AssertionError, match="ssn"):
        assert_no_pii_leak({"ssn": "123-45-6789"}, forbidden_keys=("ssn",))
