from __future__ import annotations

import pytest

from shared.utils.retry import retry

pytestmark = pytest.mark.unit


def test_retry_succeeds_after_transient_failures():
    calls = []

    @retry(max_attempts=3, delay=0, backoff=1, exceptions=(ValueError,))
    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise ValueError("not yet")
        return "ok"

    assert flaky() == "ok"
    assert len(calls) == 3


def test_retry_raises_last_exception_after_exhausting_attempts():
    calls = []

    @retry(max_attempts=2, delay=0, backoff=1, exceptions=(ValueError,))
    def always_fails():
        calls.append(1)
        raise ValueError(f"attempt {len(calls)}")

    with pytest.raises(ValueError, match="attempt 2"):
        always_fails()
    assert len(calls) == 2


def test_retry_does_not_catch_unlisted_exceptions():
    @retry(max_attempts=3, delay=0, backoff=1, exceptions=(ValueError,))
    def raises_type_error():
        raise TypeError("not retryable")

    with pytest.raises(TypeError):
        raises_type_error()
