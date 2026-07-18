"""Integration: DummyJSONClient auth endpoints, over real HTTP.

Each scenario runs twice: once against the live provider (`@pytest.mark.live`)
and once against the virtualized mock (`@pytest.mark.mocked`, see
shared/mocks/dummyjson_mock.py) so CI can run deterministically offline while
nightly still proves the client works against the real API.
"""

from __future__ import annotations

import httpx
import pytest

from shared.assertions.response_assertions import assert_has_keys, assert_status
from shared.fixtures.auth_fixtures import DUMMYJSON_VALID_CREDENTIALS

pytestmark = pytest.mark.integration


class TestLogin:
    @pytest.mark.live
    def test_login_with_valid_credentials_live(self, dummyjson_client):
        response = dummyjson_client.login(**DUMMYJSON_VALID_CREDENTIALS)
        assert_status(response, 200)
        assert_has_keys(response.json(), ["accessToken", "refreshToken", "username", "id"])

    @pytest.mark.mocked
    def test_login_with_valid_credentials_mocked(self, mocked_dummyjson_client):
        response = mocked_dummyjson_client.login(**DUMMYJSON_VALID_CREDENTIALS)
        assert_status(response, 200)
        assert_has_keys(response.json(), ["accessToken", "refreshToken", "username", "id"])

    @pytest.mark.live
    def test_login_with_invalid_credentials_live(self, dummyjson_client):
        response = dummyjson_client.login(username="emilys", password="wrong-password")
        assert response.status_code in (400, 401)


class TestGetMe:
    @pytest.mark.live
    def test_get_me_with_valid_token_live(self, dummyjson_client):
        login = dummyjson_client.login(**DUMMYJSON_VALID_CREDENTIALS).json()
        response = dummyjson_client.get_me(login["accessToken"])
        assert_status(response, 200)
        assert response.json()["username"] == DUMMYJSON_VALID_CREDENTIALS["username"]

    @pytest.mark.mocked
    def test_get_me_with_valid_token_mocked(self, mocked_dummyjson_client):
        login = mocked_dummyjson_client.login(**DUMMYJSON_VALID_CREDENTIALS).json()
        response = mocked_dummyjson_client.get_me(login["accessToken"])
        assert_status(response, 200)
        assert response.json()["username"] == DUMMYJSON_VALID_CREDENTIALS["username"]

    @pytest.mark.live
    def test_get_me_without_token_live(self):
        # no Authorization header at all - DummyJSONClient.get_me() always
        # sends one, so this hits the raw endpoint directly for this case.
        response = httpx.get("https://dummyjson.com/auth/me")
        assert response.status_code == 401


class TestRefresh:
    @pytest.mark.live
    def test_refresh_returns_new_tokens_live(self, dummyjson_client):
        login = dummyjson_client.login(**DUMMYJSON_VALID_CREDENTIALS).json()
        response = dummyjson_client.refresh(login["refreshToken"])
        assert_status(response, 200)
        assert_has_keys(response.json(), ["accessToken", "refreshToken"])

    @pytest.mark.mocked
    def test_refresh_returns_new_tokens_mocked(self, mocked_dummyjson_client):
        login = mocked_dummyjson_client.login(**DUMMYJSON_VALID_CREDENTIALS).json()
        response = mocked_dummyjson_client.refresh(login["refreshToken"])
        assert_status(response, 200)
        assert_has_keys(response.json(), ["accessToken", "refreshToken"])
