from __future__ import annotations

import logging

import pytest

from myapp.config import get_settings
from shared.utils import last_response

pytest_plugins = [
    "shared.fixtures.auth_fixtures",
    "shared.fixtures.lifecycle",
    "shared.fixtures.mock_fixtures",
    "shared.fixtures.gorest_fixtures",
]


def pytest_collection_modifyitems(config, items):
    """Auto-tag tests by directory so `-m unit` / `-m integration` / etc. work
    even on files that forgot an explicit `pytestmark`."""
    root_marker_by_dir = {
        "unit": "unit",
        "integration": "integration",
        "e2e": "e2e",
        "performance": "performance",
    }
    for item in items:
        path_parts = item.fspath.strpath.replace("\\", "/").split("/tests/", 1)[-1].split("/")
        for directory, marker in root_marker_by_dir.items():
            if directory in path_parts and not item.get_closest_marker(marker):
                item.add_marker(getattr(pytest.mark, marker))

        # Reruns are scoped to integration/live-hitting-a-real-external-API
        # tests only (pytest-rerunfailures' flaky marker, not a global
        # --reruns flag) so a genuinely-broken unit test never gets masked by
        # a retry, while transient network flakiness against DummyJSON/
        # GoREST/JSONPlaceholder/GitHub-hosted Pact broker does.
        if (item.get_closest_marker("live") or item.get_closest_marker("gorest")) and not (
            item.get_closest_marker("flaky")
        ):
            item.add_marker(pytest.mark.flaky(reruns=2, reruns_delay=1))


def pytest_runtest_logreport(report):
    """Attach the last-seen API response body to a failed test's report."""
    if report.when == "call" and report.failed:
        body = last_response.get()
        if body:
            report.sections.append(("Last API response body", body))


@pytest.fixture(scope="session")
def base_url() -> str:
    return get_settings().base_url


@pytest.fixture(scope="session")
def dummyjson_url() -> str:
    return get_settings().dummyjson_url


class LogCapture:
    """`caplog`-based log-assertion helper."""

    def __init__(self, records_source) -> None:
        self._caplog = records_source

    def has_message(self, message: str, level: str | None = None) -> bool:
        for record in self._caplog.records:
            if message in record.message:
                if level is None or record.levelname == level:
                    return True
        return False

    def get_messages(self, level: str | None = None) -> list[str]:
        return [
            record.message
            for record in self._caplog.records
            if level is None or record.levelname == level
        ]


@pytest.fixture
def capture_logs(caplog):
    caplog.set_level(logging.DEBUG)
    return LogCapture(caplog)
