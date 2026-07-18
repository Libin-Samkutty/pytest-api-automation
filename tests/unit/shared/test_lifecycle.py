from __future__ import annotations

from dataclasses import dataclass

import pytest

from shared.fixtures.lifecycle import LifecycleManager

pytestmark = pytest.mark.unit


@dataclass
class _FakeResponse:
    _data: dict

    def json(self) -> dict:
        return self._data


def test_bulk_create_registers_and_returns_each_entity():
    manager = LifecycleManager()
    created_ids = []

    def factory_fn(**kwargs) -> dict:
        return {"name": "irrelevant"}

    def create_fn(payload: dict) -> _FakeResponse:
        new_id = len(created_ids) + 1
        created_ids.append(new_id)
        return _FakeResponse({"id": new_id, **payload})

    def cleanup_fn(entity_id) -> None:
        pass

    results = manager.bulk_create(
        factory_fn=factory_fn,
        create_fn=create_fn,
        count=3,
        entity_type="widget",
        cleanup_fn=cleanup_fn,
    )

    assert len(results) == 3
    assert [r["id"] for r in results] == [1, 2, 3]
    assert manager.pending == 3


def test_bulk_create_accepts_plain_dict_return_from_create_fn():
    manager = LifecycleManager()

    def factory_fn(**kwargs) -> dict:
        return {}

    def create_fn(payload: dict) -> dict:
        return {"id": 42}

    results = manager.bulk_create(factory_fn=factory_fn, create_fn=create_fn, count=1)
    assert results == [{"id": 42}]
    assert manager.pending == 0  # no cleanup_fn given, nothing registered


def test_bulk_create_without_cleanup_fn_does_not_register():
    manager = LifecycleManager()
    manager.bulk_create(factory_fn=lambda **kw: {}, create_fn=lambda payload: {"id": 1}, count=2)
    assert manager.pending == 0


def test_cleanup_all_tears_down_in_lifo_order():
    manager = LifecycleManager()
    order = []
    manager.register("user", 1, lambda entity_id: order.append(entity_id))
    manager.register("post", 2, lambda entity_id: order.append(entity_id))
    manager.register("comment", 3, lambda entity_id: order.append(entity_id))

    failures = manager.cleanup_all()

    assert order == [3, 2, 1]
    assert failures == []
    assert manager.pending == 0


def test_cleanup_all_retries_then_succeeds():
    manager = LifecycleManager(max_retries=3, retry_delay=0)
    attempts = []

    def flaky_cleanup(entity_id):
        attempts.append(entity_id)
        if len(attempts) < 2:
            raise RuntimeError("transient failure")

    manager.register("widget", 1, flaky_cleanup)
    failures = manager.cleanup_all()

    assert len(attempts) == 2
    assert failures == []


def test_cleanup_all_collects_failure_after_exhausting_retries():
    manager = LifecycleManager(max_retries=2, retry_delay=0)

    def always_fails(entity_id):
        raise RuntimeError("permanent failure")

    manager.register("widget", 99, always_fails)
    failures = manager.cleanup_all()

    assert len(failures) == 1
    entity_type, entity_id, error = failures[0]
    assert entity_type == "widget"
    assert entity_id == 99
    assert isinstance(error, RuntimeError)
    assert manager.pending == 0


def test_lifecycle_fixture_cleans_up_registered_entities(lifecycle):
    cleaned = []
    lifecycle.register("widget", 1, lambda entity_id: cleaned.append(entity_id))
    assert lifecycle.pending == 1
    # actual teardown/assertion happens after the test via the fixture's own cleanup_all()
