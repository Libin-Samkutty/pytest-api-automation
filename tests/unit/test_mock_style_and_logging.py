"""Two additive testing techniques not otherwise demonstrated in this repo:

1. Classic mock-object style (`MagicMock` + `side_effect`, `mocker.spy()`) -
   distinct from the real-lightweight-object repository fixtures used
   everywhere else (`user_repository`/`product_repository`).
2. `caplog`-based log assertions, via the `capture_logs` fixture.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from myapp.models.user import User
from myapp.services.payment_service import HttpPaymentService

pytestmark = pytest.mark.unit


class TestMockObjectRepositoryStyle:
    def test_save_assigns_id_and_can_be_asserted_on(self, mock_user_repository):
        user = User(username="alice", email="alice@example.com", password_hash="hash")

        saved = mock_user_repository.save(user)

        assert saved.id == 1
        mock_user_repository.save.assert_called_once_with(user)

    def test_find_by_email_uses_stateful_side_effect(self, mock_user_repository):
        user = User(username="bob", email="bob@example.com", password_hash="hash")
        mock_user_repository.save(user)

        found = mock_user_repository.find_by_email("bob@example.com")

        assert found is user
        mock_user_repository.find_by_email.assert_called_once_with("bob@example.com")

    def test_delete_returns_false_for_unknown_id(self, mock_user_repository):
        assert mock_user_repository.delete(999) is False

    def test_product_repository_find_all_reflects_saved_products(self, mock_product_repository):
        from myapp.models.product import Product

        mock_product_repository.save(
            Product(name="Widget", price=Decimal("9.99"), sku="SKU-1", category_id=1)
        )

        assert len(mock_product_repository.find_all()) == 1

    def test_mocker_spy_tracks_calls_to_a_real_repository_method(self, user_repository, mocker):
        """`mocker.spy()` wraps a *real* object's method, tracking calls while
        still executing the real implementation - complementary to the
        fully-mocked `mock_user_repository` above."""
        spy = mocker.spy(user_repository, "save")
        user = User(username="carol", email="carol@example.com", password_hash="hash")

        saved = user_repository.save(user)

        assert saved.id == 1  # real implementation actually ran
        spy.assert_called_once_with(user)


class TestCaptureLogsFixture:
    def test_captures_payment_service_success_log(self, capture_logs, mocker):
        from unittest.mock import MagicMock

        service = HttpPaymentService(gateway_url="https://gateway.example.com", api_key="key")
        mock_client = MagicMock()
        mock_client.post.return_value.status_code = 200
        mock_client.post.return_value.json.return_value = {"id": "ch_123"}
        service.client = mock_client

        service.process_payment(Decimal("10"), "usd", "tok_visa", "key_1")

        assert capture_logs.has_message("Payment completed", level="INFO")

    def test_get_messages_filters_by_level(self, capture_logs, mocker):
        from unittest.mock import MagicMock

        service = HttpPaymentService(gateway_url="https://gateway.example.com", api_key="key")
        mock_client = MagicMock()
        mock_client.post.return_value.status_code = 402
        mock_client.post.return_value.json.return_value = {
            "id": "ch_declined",
            "error": {"message": "Card declined"},
        }
        service.client = mock_client

        service.process_payment(Decimal("10"), "usd", "tok_visa", "key_1")

        warnings = capture_logs.get_messages(level="WARNING")
        assert any("declined" in msg.lower() for msg in warnings)
