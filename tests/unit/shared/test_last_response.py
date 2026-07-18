from __future__ import annotations

import pytest

from shared.utils import last_response

pytestmark = pytest.mark.unit


def test_record_and_get_roundtrip():
    last_response.record('{"example": true}')
    assert last_response.get() == '{"example": true}'


def test_get_reflects_the_most_recent_record():
    last_response.record("first")
    last_response.record("second")
    assert last_response.get() == "second"
