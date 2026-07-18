"""Notification-dispatch response handlers for
`shared/mocks/real_mock_server.py` - success, service-unavailable, and a
slow "queued" response, mirroring `payment_handler.py`'s three-variant shape.
"""

from __future__ import annotations

import time

from shared.mocks.real_mock_server import MockResponse


def notification_success_handler(headers: dict[str, str], body: bytes) -> MockResponse:
    return MockResponse(
        status=200,
        body={"messageId": f"msg_{int(time.time() * 1000)}", "status": "sent", "channel": "email"},
    )


def notification_failure_handler(headers: dict[str, str], body: bytes) -> MockResponse:
    return MockResponse(
        status=503,
        body={"error": "Notification service unavailable", "retryAfter": 60},
    )


def notification_delay_handler(headers: dict[str, str], body: bytes) -> MockResponse:
    return MockResponse(
        status=200,
        body={"messageId": f"msg_{int(time.time() * 1000)}", "status": "queued"},
        delay=2.0,
    )
