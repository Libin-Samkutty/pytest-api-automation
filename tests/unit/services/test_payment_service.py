from __future__ import annotations

from decimal import Decimal
from unittest.mock import MagicMock

import httpx
import pytest

from myapp.services.payment_service import (
    GatewayPaymentResult,
    HttpPaymentService,
    PaymentGatewayError,
    PaymentService,
    PaymentStatus,
)

pytestmark = pytest.mark.unit


def test_charge_success():
    result = PaymentService().charge(Decimal("19.99"), "tok_visa")
    assert result.success is True
    assert result.transaction_id.startswith("txn_")
    assert result.error is None


def test_charge_zero_amount_fails():
    result = PaymentService().charge(Decimal("0"), "tok_visa")
    assert result.success is False
    assert "positive" in result.error


def test_charge_missing_card_token_fails():
    result = PaymentService().charge(Decimal("19.99"), "")
    assert result.success is False
    assert "card_token" in result.error


def test_refund_success():
    result = PaymentService().refund("txn_abc123", Decimal("19.99"))
    assert result.success is True
    assert result.transaction_id == "txn_abc123"


def test_refund_missing_transaction_id_fails():
    result = PaymentService().refund("", Decimal("19.99"))
    assert result.success is False


@pytest.fixture
def mock_httpx_client():
    client = MagicMock()
    success_response = MagicMock()
    success_response.status_code = 200
    success_response.json.return_value = {"status": "success"}
    client.get.return_value = success_response
    client.post.return_value = success_response
    client.close = MagicMock()
    return client


@pytest.fixture
def gateway_service(mock_httpx_client) -> HttpPaymentService:
    service = HttpPaymentService(gateway_url="https://gateway.example.com", api_key="test_api_key")
    service.client = mock_httpx_client
    return service


class TestProcessPayment:
    def test_validates_positive_amount(self, gateway_service):
        with pytest.raises(ValueError, match="positive"):
            gateway_service.process_payment(Decimal("0"), "usd", "tok", "key_1")

    def test_validates_card_token_required(self, gateway_service):
        with pytest.raises(ValueError, match="Card token"):
            gateway_service.process_payment(Decimal("10"), "usd", "", "key_1")

    def test_success_returns_completed_result(self, gateway_service, mock_httpx_client):
        mock_httpx_client.post.return_value.json.return_value = {"id": "ch_123"}

        result = gateway_service.process_payment(Decimal("19.99"), "usd", "tok_visa", "key_123")

        assert result.status == PaymentStatus.COMPLETED
        assert result.transaction_id == "ch_123"
        call = mock_httpx_client.post.call_args
        assert "charges" in call.args[0]
        assert call.kwargs["headers"]["Authorization"] == "Bearer test_api_key"
        assert call.kwargs["headers"]["Idempotency-Key"] == "key_123"

    @pytest.mark.parametrize(
        "amount,expected_cents",
        [
            (Decimal("0.01"), 1),
            (Decimal("1.00"), 100),
            (Decimal("99.99"), 9999),
            (Decimal("100.00"), 10000),
            (Decimal("1000.50"), 100050),
        ],
    )
    def test_amount_converted_to_cents(
        self, gateway_service, mock_httpx_client, amount, expected_cents
    ):
        mock_httpx_client.post.return_value.json.return_value = {"id": "ch_1"}
        gateway_service.process_payment(amount, "usd", "tok_visa", "key_1")
        assert mock_httpx_client.post.call_args.kwargs["json"]["amount"] == expected_cents

    @pytest.mark.parametrize("currency", ["usd", "eur", "gbp", "jpy", "cad"])
    def test_currency_passed_through(self, gateway_service, mock_httpx_client, currency):
        mock_httpx_client.post.return_value.json.return_value = {"id": "ch_1"}
        gateway_service.process_payment(Decimal("10"), currency, "tok_visa", "key_1")
        assert mock_httpx_client.post.call_args.kwargs["json"]["currency"] == currency

    def test_declined_payment_returns_failed_result(self, gateway_service, mock_httpx_client):
        mock_httpx_client.post.return_value.status_code = 402
        mock_httpx_client.post.return_value.json.return_value = {
            "id": "ch_declined",
            "error": {"message": "Card declined"},
        }

        result = gateway_service.process_payment(Decimal("10"), "usd", "tok_visa", "key_1")

        assert result.status == PaymentStatus.FAILED
        assert result.error_message == "Card declined"

    def test_unexpected_status_raises_gateway_error(self, gateway_service, mock_httpx_client):
        mock_httpx_client.post.return_value.status_code = 500
        with pytest.raises(PaymentGatewayError, match="Gateway error: 500"):
            gateway_service.process_payment(Decimal("10"), "usd", "tok_visa", "key_1")

    def test_timeout_raises_gateway_error(self, gateway_service, mock_httpx_client):
        mock_httpx_client.post.side_effect = httpx.TimeoutException("Timeout")
        with pytest.raises(PaymentGatewayError, match="timeout"):
            gateway_service.process_payment(Decimal("10"), "usd", "tok_visa", "key_1")

    def test_connect_error_raises_gateway_error(self, gateway_service, mock_httpx_client):
        mock_httpx_client.post.side_effect = httpx.ConnectError("Connection refused")
        with pytest.raises(PaymentGatewayError, match="Network error"):
            gateway_service.process_payment(Decimal("10"), "usd", "tok_visa", "key_1")


class TestRefundPayment:
    def test_success_returns_refunded_result(self, gateway_service, mock_httpx_client):
        mock_httpx_client.post.return_value.json.return_value = {"amount": 1999, "currency": "usd"}

        result = gateway_service.refund_payment("ch_123", Decimal("19.99"))

        assert result.status == PaymentStatus.REFUNDED
        assert result.amount == Decimal("19.99")

    def test_failure_raises_gateway_error(self, gateway_service, mock_httpx_client):
        mock_httpx_client.post.return_value.status_code = 500
        with pytest.raises(PaymentGatewayError, match="Refund failed"):
            gateway_service.refund_payment("ch_123")


class TestGetPaymentStatus:
    def test_success_returns_result(self, gateway_service, mock_httpx_client):
        mock_httpx_client.get.return_value.json.return_value = {
            "status": "completed",
            "amount": 1999,
            "currency": "usd",
            "created": "2024-01-01T00:00:00",
        }
        result = gateway_service.get_payment_status("ch_123")
        assert result.status == PaymentStatus.COMPLETED
        assert isinstance(result, GatewayPaymentResult)

    def test_not_found_raises_gateway_error(self, gateway_service, mock_httpx_client):
        mock_httpx_client.get.return_value.status_code = 404
        with pytest.raises(PaymentGatewayError, match="not found"):
            gateway_service.get_payment_status("ch_missing")
