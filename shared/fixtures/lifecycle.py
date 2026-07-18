from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import pytest


@dataclass
class _Entity:
    entity_type: str
    entity_id: Any
    cleanup_fn: Callable[[Any], Any]


class LifecycleManager:
    """Tracks entities created during a test and tears them down in LIFO order,
    so dependents (e.g. a cart referencing a user) are cleaned up before what
    they depend on. Cleanup failures are collected, not raised, so one failed
    teardown doesn't stop the rest from running.
    """

    def __init__(self, max_retries: int = 3, retry_delay: float = 0.5) -> None:
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self._registry: list[_Entity] = []

    def register(self, entity_type: str, entity_id: Any, cleanup_fn: Callable[[Any], Any]) -> None:
        self._registry.append(_Entity(entity_type, entity_id, cleanup_fn))

    def bulk_create(
        self,
        factory_fn: Callable[..., dict],
        create_fn: Callable[[dict], Any],
        count: int,
        entity_type: str = "entity",
        cleanup_fn: Callable[[Any], Any] | None = None,
        id_key: str = "id",
        **factory_kwargs: Any,
    ) -> list[dict]:
        """Create *count* entities via `factory_fn`/`create_fn`, registering each
        for cleanup, and return the created entities' data.

        `create_fn`'s return value may be an `httpx.Response` (its `.json()` is
        used) or a plain dict, so this works against both real HTTP clients and
        in-process fakes.
        """
        results: list[dict] = []
        for _ in range(count):
            payload = factory_fn(**factory_kwargs)
            response = create_fn(payload)
            data = response.json() if hasattr(response, "json") else response
            entity_id = data.get(id_key)
            if cleanup_fn is not None and entity_id is not None:
                self.register(entity_type, entity_id, cleanup_fn)
            results.append(data)
        return results

    @property
    def pending(self) -> int:
        return len(self._registry)

    def cleanup_all(self) -> list[tuple[str, Any, Exception]]:
        failures: list[tuple[str, Any, Exception]] = []
        for entity in reversed(self._registry):
            last_error: Exception | None = None
            for attempt in range(1, self.max_retries + 1):
                try:
                    entity.cleanup_fn(entity.entity_id)
                    last_error = None
                    break
                except Exception as exc:  # noqa: BLE001 - collected, not fatal
                    last_error = exc
                    if attempt < self.max_retries:
                        time.sleep(self.retry_delay * attempt)
            if last_error is not None:
                failures.append((entity.entity_type, entity.entity_id, last_error))
        self._registry.clear()
        return failures


@pytest.fixture
def lifecycle():
    manager = LifecycleManager()
    yield manager
    manager.cleanup_all()
