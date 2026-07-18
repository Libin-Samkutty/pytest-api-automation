from __future__ import annotations

import os

import pytest

from shared.clients.gorest_client import GoRESTClient
from shared.config.env_manager import EnvManager


@pytest.fixture(scope="session")
def gorest_client() -> GoRESTClient:
    """Real-persistence GoREST client, skipped entirely when no token is
    configured so CI never fails on a missing secret for this optional,
    rate-limited public API."""
    token = os.getenv("GOREST_TOKEN", "")
    if not token:
        pytest.skip("GOREST_TOKEN environment variable not set - skipping GoREST tests")

    manager = EnvManager()
    config = manager.get_service_config("gorest")
    client = GoRESTClient(
        base_url=config["base_url"], token=token, timeout=config.get("timeout", 30)
    )
    yield client
    client.close()
