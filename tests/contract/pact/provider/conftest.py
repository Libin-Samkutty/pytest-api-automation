from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlparse

import pytest

from shared.clients.dummyjson_client import DummyJSONClient
from shared.fixtures.auth_fixtures import DUMMYJSON_VALID_CREDENTIALS

PACT_FILE = Path(__file__).resolve().parents[4] / "pacts" / "HealthSaaSApp-DummyJSON.json"
# Overridable so provider verification can target the offline `dummyjson`
# container from docker-compose.yml instead of the live API.
DUMMYJSON_URL = os.getenv("DUMMYJSON_URL", "https://dummyjson.com")
DUMMYJSON_HOST = urlparse(DUMMYJSON_URL).hostname or "dummyjson.com"


@pytest.fixture(scope="session")
def live_access_token() -> str:
    """Mints a real DummyJSON access token once for the whole verification run.

    pact-python's Rust-FFI core has no per-request `requestFilter` (unlike the
    JS implementation), so the workaround is to mint one live token up front
    and inject it as a static custom header. DummyJSON tokens last ~60
    minutes by default, comfortably covering a full verification run.
    """
    with DummyJSONClient(base_url=DUMMYJSON_URL) as client:
        response = client.login(**DUMMYJSON_VALID_CREDENTIALS)
        response.raise_for_status()
        return response.json()["accessToken"]
