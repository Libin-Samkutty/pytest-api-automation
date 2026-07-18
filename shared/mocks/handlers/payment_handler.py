"""Payment-gateway response handlers for `shared/mocks/real_mock_server.py`.

Three variants of a charge response - success, gateway failure, and a slow
response that stays pending - used to exercise `HttpPaymentService` under
real (not mocked) network conditions.
"""

from __future__ import annotations

import time

from shared.mocks.real_mock_server import MockResponse


def payment_success_handler(headers: dict[str, str], body: bytes) -> MockResponse:
    return MockResponse(
        status=200,
        body={"id": f"txn_{int(time.time() * 1000)}", "status": "completed", "amount": 2999},
    )


def payment_failure_handler(headers: dict[str, str], body: bytes) -> MockResponse:
    return MockResponse(
        status=502,
        body={"error": "Payment gateway unavailable", "code": "GATEWAY_TIMEOUT"},
    )


def payment_delay_handler(headers: dict[str, str], body: bytes) -> MockResponse:
    """Responds successfully, but only after a 3s delay - long enough to blow
    past a short client-side `timeout` and prove it actually fires."""
    return MockResponse(
        status=200,
        body={"id": f"txn_{int(time.time() * 1000)}", "status": "pending"},
        delay=3.0,
    )
