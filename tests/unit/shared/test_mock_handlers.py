from __future__ import annotations

import pytest

from shared.mocks.handlers.notification_handler import (
    notification_delay_handler,
    notification_failure_handler,
    notification_success_handler,
)
from shared.mocks.handlers.payment_handler import (
    payment_delay_handler,
    payment_failure_handler,
    payment_success_handler,
)

pytestmark = pytest.mark.unit


def test_payment_success_handler_returns_completed_charge():
    response = payment_success_handler({}, b"{}")
    assert response.status == 200
    assert response.body["status"] == "completed"
    assert response.body["amount"] == 2999
    assert response.body["id"].startswith("txn_")


def test_payment_failure_handler_returns_gateway_error():
    response = payment_failure_handler({}, b"{}")
    assert response.status == 502
    assert response.body["code"] == "GATEWAY_TIMEOUT"


def test_payment_delay_handler_returns_pending_with_delay():
    response = payment_delay_handler({}, b"{}")
    assert response.status == 200
    assert response.body["status"] == "pending"
    assert response.delay == 3.0


def test_notification_success_handler_returns_sent():
    response = notification_success_handler({}, b"{}")
    assert response.status == 200
    assert response.body["status"] == "sent"
    assert response.body["channel"] == "email"
    assert response.body["messageId"].startswith("msg_")


def test_notification_failure_handler_returns_service_unavailable():
    response = notification_failure_handler({}, b"{}")
    assert response.status == 503
    assert response.body["retryAfter"] == 60


def test_notification_delay_handler_returns_queued_with_delay():
    response = notification_delay_handler({}, b"{}")
    assert response.status == 200
    assert response.body["status"] == "queued"
    assert response.delay == 2.0
