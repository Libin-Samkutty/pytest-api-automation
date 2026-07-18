from __future__ import annotations

import pytest
import respx

from shared.clients.dummyjson_client import DummyJSONClient
from shared.mocks.dummyjson_mock import BASE_URL, register_routes


@pytest.fixture
def mocked_dummyjson_client():
    """Virtualized DummyJSON - deterministic, offline, no rate limits."""
    with respx.mock(base_url=BASE_URL, assert_all_called=False) as router:
        register_routes(router)
        with DummyJSONClient(base_url=BASE_URL) as client:
            yield client
