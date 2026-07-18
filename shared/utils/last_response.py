"""Tiny shared holder for the most recent HTTP response body seen by any
client that opts in (see `shared.clients.jsonplaceholder_client.JSONPlaceholderClient`).

A `pytest_runtest_logreport` hook can't reach fixture instances directly, so
clients push here and the hook reads from here - this is the module-level
registry the source repo's single-client version achieved with a plain
module-global, generalized to work across this repo's multiple clients.
"""

from __future__ import annotations

_last_body: str | None = None


def record(body: str) -> None:
    global _last_body
    _last_body = body


def get() -> str | None:
    return _last_body
