"""Consumer contract: HealthSaaSApp's expectations of DummyJSON's user endpoints."""

from __future__ import annotations

import httpx
import pytest
from pact import match

from tests.contract.pact.consumer.patterns import JSON_CONTENT_TYPE

pytestmark = pytest.mark.contract


def _json_content_type_header():
    return match.regex("application/json", regex=JSON_CONTENT_TYPE)


class TestGetUserContract:
    def test_get_nonexistent_user(self, pact):
        (
            pact.upon_receiving("a request for a user that doesn't exist")
            .given("no user with id 99999 exists")
            .with_request("GET", "/users/99999")
            .will_respond_with(404)
            .with_header("Content-Type", _json_content_type_header(), part="Response")
            .with_body(
                {"message": match.like("User with id '99999' not found")},
                content_type="application/json",
            )
        )

        with pact.serve() as srv:
            response = httpx.get(f"{srv.url}/users/99999")
            assert response.status_code == 404
