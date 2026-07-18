"""Consumer contract: HealthSaaSApp's expectations of DummyJSON's auth endpoints.

Provider-state strings and interactions are carried over 1:1 from the proven
TypeScript specs in `pact-contract-testing-framework` (translating
`like()/regex()` -> `match.like()/match.regex()`), per the API-note in the
spec: current pact-python (>=3.4) uses the top-level `pact` module, not the
deprecated `Consumer("x").has_pact_with(Provider("y"))` API.
"""

from __future__ import annotations

import httpx
import pytest
from pact import match

from tests.contract.pact.consumer.patterns import JSON_CONTENT_TYPE

pytestmark = pytest.mark.contract


def _json_content_type_header():
    """`match.regex()` matcher for a JSON `Content-Type`, applied to every
    response in this suite (allows a charset suffix, e.g. `; charset=utf-8`)."""
    return match.regex("application/json", regex=JSON_CONTENT_TYPE)


class TestLoginContract:
    def test_login_with_valid_credentials(self, pact):
        expected = {
            "id": match.integer(1),
            "username": match.string("emilys"),
            "email": match.string("emily.johnson@x.dummyjson.com"),
            "firstName": match.string("Emily"),
            "lastName": match.string("Johnson"),
            "gender": match.string("female"),
            "image": match.string("https://dummyjson.com/icon/emilys/128"),
            "accessToken": match.string("eyJhbGciOiJIUzI1NiJ9.mock.access"),
            "refreshToken": match.string("eyJhbGciOiJIUzI1NiJ9.mock.refresh"),
        }
        (
            pact.upon_receiving("a login request with valid credentials")
            .given("a user with username emilys exists")
            .with_request("POST", "/auth/login")
            .with_body(
                {"username": "emilys", "password": "emilyspass"}, content_type="application/json"
            )
            .will_respond_with(200)
            .with_header("Content-Type", _json_content_type_header(), part="Response")
            .with_body(expected, content_type="application/json")
        )

        with pact.serve() as srv:
            response = httpx.post(
                f"{srv.url}/auth/login", json={"username": "emilys", "password": "emilyspass"}
            )
            assert response.status_code == 200
            assert "accessToken" in response.json()

    def test_login_with_invalid_credentials(self, pact):
        (
            pact.upon_receiving("a login request with invalid credentials")
            .given("no user exists with given credentials")
            .with_request("POST", "/auth/login")
            .with_body(
                {"username": "nobody", "password": "wrong-password"},
                content_type="application/json",
            )
            .will_respond_with(400)
            .with_header("Content-Type", _json_content_type_header(), part="Response")
            .with_body(
                {"message": match.like("Invalid credentials")}, content_type="application/json"
            )
        )

        with pact.serve() as srv:
            response = httpx.post(
                f"{srv.url}/auth/login", json={"username": "nobody", "password": "wrong-password"}
            )
            assert response.status_code == 400


class TestGetMeContract:
    def test_get_me_with_valid_token(self, pact):
        expected = {
            "id": match.integer(1),
            "username": match.string("emilys"),
            "email": match.string("emily.johnson@x.dummyjson.com"),
        }
        (
            pact.upon_receiving("a request for the authenticated user's profile")
            .given("a valid access token exists")
            .with_request("GET", "/auth/me")
            .with_header(
                "Authorization", match.regex("Bearer placeholder-token", regex=r"Bearer .+")
            )
            .will_respond_with(200)
            .with_header("Content-Type", _json_content_type_header(), part="Response")
            .with_body(expected, content_type="application/json")
        )

        with pact.serve() as srv:
            response = httpx.get(
                f"{srv.url}/auth/me", headers={"Authorization": "Bearer placeholder-token"}
            )
            assert response.status_code == 200

    def test_get_me_with_invalid_token(self, pact):
        """Header *present* but garbage/expired - distinct from
        `test_get_me_without_token` (no header at all), which gets its own
        provider state and message."""
        (
            pact.upon_receiving("a request for authenticated user without valid token")
            .given("no valid access token is provided")
            .with_request("GET", "/auth/me")
            .with_header("Authorization", "Bearer invalid-or-expired-token")
            .will_respond_with(401)
            .with_header("Content-Type", _json_content_type_header(), part="Response")
            .with_body(
                {"message": match.like("Invalid/Expired Token!")}, content_type="application/json"
            )
        )

        with pact.serve() as srv:
            response = httpx.get(
                f"{srv.url}/auth/me", headers={"Authorization": "Bearer invalid-or-expired-token"}
            )
            assert response.status_code == 401

    def test_get_me_without_token(self, pact):
        (
            pact.upon_receiving("a request for the profile with no token provided")
            .given("authentication is required")
            .with_request("GET", "/auth/me")
            .will_respond_with(401)
            .with_header("Content-Type", _json_content_type_header(), part="Response")
            .with_body(
                {"message": match.like("Authentication required")}, content_type="application/json"
            )
        )

        with pact.serve() as srv:
            response = httpx.get(f"{srv.url}/auth/me")
            assert response.status_code == 401


class TestRefreshContract:
    def test_refresh_returns_new_tokens(self, pact):
        expected = {
            "accessToken": match.string("eyJhbGciOiJIUzI1NiJ9.new.access"),
            "refreshToken": match.string("eyJhbGciOiJIUzI1NiJ9.new.refresh"),
        }
        (
            pact.upon_receiving("a token refresh request")
            .given("a valid refresh token exists")
            .with_request("POST", "/auth/refresh")
            .with_body(
                {
                    "refreshToken": match.string("placeholder-refresh-token"),
                    "expiresInMins": match.integer(60),
                },
                content_type="application/json",
            )
            .will_respond_with(200)
            .with_header("Content-Type", _json_content_type_header(), part="Response")
            .with_body(expected, content_type="application/json")
        )

        with pact.serve() as srv:
            response = httpx.post(
                f"{srv.url}/auth/refresh",
                json={"refreshToken": "placeholder-refresh-token", "expiresInMins": 60},
            )
            assert response.status_code == 200
            assert "accessToken" in response.json()
