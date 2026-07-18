"""Integration: cross-kernel checks that don't belong to one resource -
proof-of-liveness, multi-env config resolution, and snapshot baselines.
"""

from __future__ import annotations

from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import pytest

from shared.assertions.response_assertions import assert_status
from shared.config.env_manager import EnvManager
from shared.snapshots.manager import SnapshotManager

pytestmark = pytest.mark.integration


class TestProvablyLive:
    @pytest.mark.live
    def test_response_carries_a_real_server_clock(self, dummyjson_client):
        """A would-fail-if-mocked assertion: a real HTTP server sets a `Date`
        response header reflecting its current wall clock. Our in-process
        virtualized mock (shared/mocks/) does not set one, so this test can
        only pass against the live provider - proving `tests/integration/`
        isn't silently running against a local stand-in.
        """
        response = dummyjson_client.get_product(1)
        assert_status(response, 200)

        date_header = response.headers.get("date")
        assert date_header, "expected a `Date` header from a real HTTP server"

        server_time = parsedate_to_datetime(date_header)
        drift_seconds = abs((datetime.now(UTC) - server_time).total_seconds())
        assert drift_seconds < 300, "server Date header should track the real wall clock"


class TestMultiEnvConfig:
    """Multi-environment config resolution."""

    def test_local_env_resolves_dummyjson_base_url(self):
        manager = EnvManager(env_name="local")
        config = manager.get_service_config("dummyjson")
        assert config["base_url"] == "https://dummyjson.com"

    def test_unknown_env_raises(self):
        with pytest.raises(KeyError):
            EnvManager(env_name="nonexistent")

    def test_unknown_service_raises(self):
        manager = EnvManager(env_name="local")
        with pytest.raises(KeyError, match="goerst"):
            manager.get_service_config("goerst")

    def test_defaults_are_exposed(self):
        manager = EnvManager(env_name="local")
        assert manager.retry_attempts == 3
        assert manager.timeout == 30


class TestSnapshotBaseline:
    """Response-shape snapshot testing, complementary to schema-diff."""

    @pytest.mark.mocked
    def test_snapshot_round_trip(self, mocked_dummyjson_client, tmp_path):
        manager = SnapshotManager(snapshot_dir=tmp_path)
        body = mocked_dummyjson_client.get_product(1).json()

        manager.save("product_1_shape", body)
        assert manager.diff("product_1_shape", body) is None  # unchanged -> no diff

        drifted = {**body, "price": "not-a-number-anymore"}
        diff = manager.diff("product_1_shape", drifted)
        assert diff is not None
