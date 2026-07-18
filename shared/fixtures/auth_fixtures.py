from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from myapp.main import create_app
from shared.clients.dummyjson_client import DummyJSONClient
from shared.clients.jsonplaceholder_client import JSONPlaceholderClient

# DummyJSON's documented always-valid demo user (see https://dummyjson.com/docs/auth)
DUMMYJSON_VALID_CREDENTIALS = {"username": "emilys", "password": "emilyspass"}


# --- DummyJSON (external provider) fixtures -----------------------------------------


@pytest.fixture(scope="session")
def dummyjson_client():
    with DummyJSONClient() as client:
        yield client


@pytest.fixture(scope="session")
def jsonplaceholder_client():
    with JSONPlaceholderClient() as client:
        yield client


@pytest.fixture
def dummyjson_valid_credentials() -> dict:
    return dict(DUMMYJSON_VALID_CREDENTIALS)


@pytest.fixture
def dummyjson_tokens(dummyjson_client, dummyjson_valid_credentials) -> dict:
    response = dummyjson_client.login(**dummyjson_valid_credentials)
    response.raise_for_status()
    return response.json()


# --- HealthSaaS app (consumer under test) fixtures ----------------------------------


@pytest.fixture
def app_client():
    """A fresh HealthSaaS app instance per test - repositories/auth state start empty."""
    with TestClient(create_app()) as client:
        yield client


@pytest.fixture
def register_app_user(app_client):
    def _register(username: str, email: str, password: str) -> dict:
        response = app_client.post(
            "/auth/register",
            json={"username": username, "email": email, "password": password},
        )
        response.raise_for_status()
        return response.json()

    return _register


@pytest.fixture
def login_app_user(app_client):
    def _login(username: str, password: str) -> dict:
        response = app_client.post("/auth/login", json={"username": username, "password": password})
        response.raise_for_status()
        return response.json()

    return _login


@pytest.fixture
def authenticated_app_user(app_client, register_app_user, login_app_user):
    """Registers a fresh user and logs in, returning the user payload + token pair."""
    username, email, password = "e2e_user", "e2e_user@example.com", "Password123"
    user = register_app_user(username, email, password)
    tokens = login_app_user(username, password)
    return {"user": user, "tokens": tokens, "password": password}
