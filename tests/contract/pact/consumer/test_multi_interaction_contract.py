"""Consumer contract: multi-step user flows, chaining several interactions
into one test (login -> /me -> refresh; browse -> detail), rather than each
interaction being verified in isolation like every other file in this suite.

Each chained step uses distinct placeholder token strings (`flow-*`) so its
interactions don't clash with the standalone auth tests' `mock-*`/
`placeholder-*` tokens when merged into the same pact file. Each step also
gets its own `Pact` object (see `pact_factory` in conftest.py) since
pact-python's mock server can only be `.serve()`d once per handle.
"""

from __future__ import annotations

import httpx
import pytest
from pact import match

pytestmark = pytest.mark.contract


class TestAuthFlow:
    def test_login_then_me_then_refresh(self, pact_factory):
        login_pact = pact_factory()
        (
            login_pact.upon_receiving("auth flow: login request")
            .given("a user with username emilys exists")
            .with_request("POST", "/auth/login")
            .with_body(
                {"username": "emilys", "password": "emilyspass"}, content_type="application/json"
            )
            .will_respond_with(200)
            .with_body(
                {
                    "id": match.integer(1),
                    "username": match.string("emilys"),
                    "accessToken": match.string("flow-access-token"),
                    "refreshToken": match.string("flow-refresh-token"),
                },
                content_type="application/json",
            )
        )
        with login_pact.serve() as srv:
            response = httpx.post(
                f"{srv.url}/auth/login", json={"username": "emilys", "password": "emilyspass"}
            )
            assert response.status_code == 200

        me_pact = pact_factory()
        (
            me_pact.upon_receiving("auth flow: get user profile")
            .given("a valid access token exists")
            .with_request("GET", "/auth/me")
            .with_header("Authorization", "Bearer flow-access-token")
            .will_respond_with(200)
            .with_body(
                {"id": match.integer(1), "username": match.string("emilys")},
                content_type="application/json",
            )
        )
        with me_pact.serve() as srv:
            response = httpx.get(
                f"{srv.url}/auth/me", headers={"Authorization": "Bearer flow-access-token"}
            )
            assert response.status_code == 200

        refresh_pact = pact_factory()
        (
            refresh_pact.upon_receiving("auth flow: refresh token")
            .given("a valid refresh token exists")
            .with_request("POST", "/auth/refresh")
            .with_body({"refreshToken": "flow-refresh-token"}, content_type="application/json")
            .will_respond_with(200)
            .with_body(
                {
                    "accessToken": match.string("new-access-token"),
                    "refreshToken": match.string("new-refresh-token"),
                },
                content_type="application/json",
            )
        )
        with refresh_pact.serve() as srv:
            response = httpx.post(
                f"{srv.url}/auth/refresh", json={"refreshToken": "flow-refresh-token"}
            )
            assert response.status_code == 200
            assert "accessToken" in response.json()


class TestEcommerceFlow:
    def test_browse_then_detail(self, pact_factory):
        list_pact = pact_factory()
        (
            list_pact.upon_receiving("browse flow: list products")
            .given("products exist")
            .with_request("GET", "/products")
            .with_query_parameters({"limit": "5"})
            .will_respond_with(200)
            .with_body(
                {
                    "products": match.each_like({"id": match.integer(1)}),
                    "total": match.integer(194),
                    "skip": match.integer(0),
                    "limit": match.integer(5),
                },
                content_type="application/json",
            )
        )
        with list_pact.serve() as srv:
            response = httpx.get(f"{srv.url}/products", params={"limit": 5})
            assert response.status_code == 200
            assert response.json()["products"]

        detail_pact = pact_factory()
        (
            detail_pact.upon_receiving("browse flow: get product detail")
            .given("a product with id 1 exists")
            .with_request("GET", "/products/1")
            .will_respond_with(200)
            .with_body(
                {"id": match.integer(1), "title": match.string("iPhone 9")},
                content_type="application/json",
            )
        )
        with detail_pact.serve() as srv:
            response = httpx.get(f"{srv.url}/products/1")
            assert response.status_code == 200
