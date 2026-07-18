from __future__ import annotations

import logging
import secrets
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

import httpx

logger = logging.getLogger(__name__)


@dataclass
class PaymentResult:
    success: bool
    transaction_id: str
    amount: Decimal
    error: str | None = None


class PaymentService:
    """In-memory payment-gateway stub - no network code. Tests exercise this
    directly, not a live gateway."""

    def charge(self, amount: Decimal, card_token: str) -> PaymentResult:
        if amount <= 0:
            return PaymentResult(
                success=False, transaction_id="", amount=amount, error="amount must be positive"
            )
        if not card_token:
            return PaymentResult(
                success=False, transaction_id="", amount=amount, error="card_token is required"
            )
        return PaymentResult(
            success=True, transaction_id=f"txn_{secrets.token_hex(8)}", amount=amount
        )

    def refund(self, transaction_id: str, amount: Decimal) -> PaymentResult:
        if not transaction_id:
            return PaymentResult(
                success=False, transaction_id="", amount=amount, error="transaction_id is required"
            )
        return PaymentResult(success=True, transaction_id=transaction_id, amount=amount)


class PaymentStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


@dataclass
class GatewayPaymentResult:
    transaction_id: str
    status: PaymentStatus
    amount: Decimal
    currency: str
    timestamp: datetime
    error_message: str | None = None


class PaymentGatewayError(Exception):
    pass


class HttpPaymentService:
    """Real HTTP payment gateway over `httpx` - idempotency keys,
    timeout/network-error handling, multi-currency cents conversion. Tested
    by mocking the `httpx.Client` instance directly (see
    `tests/unit/services/test_payment_service.py`).

    Preserves the exact per-method exception-handling shape this pattern is
    meant to demonstrate: `process_payment`/`refund_payment` wrap network
    errors into `PaymentGatewayError`, but `get_payment_status` does not -
    a real-world inconsistency worth keeping faithful rather than "fixing".
    """

    def __init__(self, gateway_url: str, api_key: str, timeout: int = 30) -> None:
        self.gateway_url = gateway_url
        self.api_key = api_key
        self.client = httpx.Client(timeout=timeout)

    def process_payment(
        self, amount: Decimal, currency: str, card_token: str, idempotency_key: str
    ) -> GatewayPaymentResult:
        if amount <= 0:
            raise ValueError("Amount must be positive")
        if not card_token:
            raise ValueError("Card token is required")

        try:
            response = self.client.post(
                f"{self.gateway_url}/charges",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Idempotency-Key": idempotency_key,
                },
                json={"amount": int(amount * 100), "currency": currency, "source": card_token},
            )
        except httpx.TimeoutException as exc:
            raise PaymentGatewayError("Gateway timeout") from exc
        except httpx.RequestError as exc:
            raise PaymentGatewayError(f"Network error: {exc!s}") from exc

        if response.status_code == 200:
            data = response.json()
            logger.info("Payment completed: %s", data["id"])
            return GatewayPaymentResult(
                transaction_id=data["id"],
                status=PaymentStatus.COMPLETED,
                amount=amount,
                currency=currency,
                timestamp=datetime.now(),
            )
        if response.status_code == 402:
            data = response.json()
            logger.warning("Payment declined: %s", data.get("id", ""))
            return GatewayPaymentResult(
                transaction_id=data.get("id", ""),
                status=PaymentStatus.FAILED,
                amount=amount,
                currency=currency,
                timestamp=datetime.now(),
                error_message=data.get("error", {}).get("message", "Payment declined"),
            )
        raise PaymentGatewayError(f"Gateway error: {response.status_code}")

    def refund_payment(
        self, transaction_id: str, amount: Decimal | None = None
    ) -> GatewayPaymentResult:
        payload: dict = {"charge": transaction_id}
        if amount:
            payload["amount"] = int(amount * 100)

        try:
            response = self.client.post(
                f"{self.gateway_url}/refunds",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
            )
        except httpx.RequestError as exc:
            raise PaymentGatewayError(f"Network error: {exc!s}") from exc

        if response.status_code == 200:
            data = response.json()
            return GatewayPaymentResult(
                transaction_id=transaction_id,
                status=PaymentStatus.REFUNDED,
                amount=Decimal(data["amount"]) / 100,
                currency=data["currency"],
                timestamp=datetime.now(),
            )
        raise PaymentGatewayError(f"Refund failed: {response.status_code}")

    def get_payment_status(self, transaction_id: str) -> GatewayPaymentResult:
        response = self.client.get(
            f"{self.gateway_url}/charges/{transaction_id}",
            headers={"Authorization": f"Bearer {self.api_key}"},
        )
        if response.status_code == 200:
            data = response.json()
            return GatewayPaymentResult(
                transaction_id=transaction_id,
                status=PaymentStatus(data["status"]),
                amount=Decimal(data["amount"]) / 100,
                currency=data["currency"],
                timestamp=datetime.fromisoformat(data["created"]),
            )
        if response.status_code == 404:
            raise PaymentGatewayError("Transaction not found")
        raise PaymentGatewayError(f"Gateway error: {response.status_code}")

    def __del__(self) -> None:
        if hasattr(self, "client"):
            self.client.close()
