"""Points `HttpPaymentService` (a real `httpx.Client`) at the real
socket-based `MockServer` (Phase 7) rather than a mocked `httpx` client
(contrast `tests/unit/services/test_payment_service.py`). This is the one
place these two ports genuinely intersect: it proves the service's own
`timeout` parameter fires under real network latency, which a mocked
`httpx.Client` can't demonstrate since there's no real socket for a delay to
occur on.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from myapp.services.payment_service import (
    HttpPaymentService,
    PaymentGatewayError,
    PaymentStatus,
)
from shared.mocks.handlers.payment_handler import (
    payment_delay_handler,
    payment_failure_handler,
    payment_success_handler,
)
from shared.mocks.real_mock_server import MockServer

pytestmark = pytest.mark.integration


@pytest.fixture
def mock_server():
    server = MockServer()
    server.start(port=0)
    yield server
    server.stop()


class TestHttpPaymentServiceAgainstRealSocket:
    def test_process_payment_succeeds_over_real_network(self, mock_server):
        mock_server.register("POST", "/charges", payment_success_handler)
        service = HttpPaymentService(gateway_url=mock_server.base_url, api_key="test-key")

        result = service.process_payment(
            amount=Decimal("29.99"),
            currency="usd",
            card_token="tok_visa",
            idempotency_key="idem-1",
        )

        assert result.status == PaymentStatus.COMPLETED
        assert result.transaction_id.startswith("txn_")

    def test_process_payment_raises_on_gateway_failure(self, mock_server):
        mock_server.register("POST", "/charges", payment_failure_handler)
        service = HttpPaymentService(gateway_url=mock_server.base_url, api_key="test-key")

        with pytest.raises(PaymentGatewayError, match="Gateway error: 502"):
            service.process_payment(
                amount=Decimal("10.00"),
                currency="usd",
                card_token="tok_visa",
                idempotency_key="idem-2",
            )

    def test_process_payment_timeout_fires_under_real_delay(self, mock_server):
        """The mock delays 3s; the client's own 1s timeout must fire first -
        this can only be proven against a real socket, not a mocked client."""
        mock_server.register("POST", "/charges", payment_delay_handler)
        service = HttpPaymentService(
            gateway_url=mock_server.base_url, api_key="test-key", timeout=1
        )

        with pytest.raises(PaymentGatewayError, match="Gateway timeout"):
            service.process_payment(
                amount=Decimal("10.00"),
                currency="usd",
                card_token="tok_visa",
                idempotency_key="idem-3",
            )

    def test_process_payment_succeeds_when_timeout_exceeds_delay(self, mock_server):
        """Same delayed handler, but a generous timeout lets it through -
        proves the previous test's failure is genuinely about the timeout
        value, not the mock itself."""
        mock_server.register("POST", "/charges", payment_delay_handler)
        service = HttpPaymentService(
            gateway_url=mock_server.base_url, api_key="test-key", timeout=5
        )

        result = service.process_payment(
            amount=Decimal("10.00"),
            currency="usd",
            card_token="tok_visa",
            idempotency_key="idem-4",
        )

        # A 200 status always maps to COMPLETED regardless of the response
        # body's own "pending" field - this proves the call got through
        # (didn't time out), not that the service inspects the body status.
        assert result.status == PaymentStatus.COMPLETED
        assert result.transaction_id.startswith("txn_")
