from __future__ import annotations

import pytest

from shared.snapshots.manager import SnapshotManager

pytestmark = pytest.mark.unit


@pytest.fixture
def manager(tmp_path):
    return SnapshotManager(snapshot_dir=tmp_path)


def test_save_creates_file_and_returns_path(manager, tmp_path):
    path = manager.save("widget", {"id": 1, "name": "thing"})
    assert path == tmp_path / "widget.json"
    assert path.exists()


def test_load_returns_saved_data(manager):
    manager.save("widget", {"id": 1, "name": "thing"})
    assert manager.load("widget") == {"id": 1, "name": "thing"}


def test_load_raises_file_not_found_for_missing_snapshot(manager):
    with pytest.raises(FileNotFoundError, match="no snapshot named 'missing'"):
        manager.load("missing")


def test_exists_reflects_presence(manager):
    assert manager.exists("widget") is False
    manager.save("widget", {"id": 1})
    assert manager.exists("widget") is True


def test_delete_removes_snapshot(manager):
    manager.save("widget", {"id": 1})
    manager.delete("widget")
    assert manager.exists("widget") is False


def test_delete_is_a_no_op_when_snapshot_missing(manager):
    manager.delete("never-existed")  # must not raise


def test_list_snapshots_returns_sorted_names(manager):
    manager.save("zeta", {"a": 1})
    manager.save("alpha", {"b": 2})
    assert manager.list_snapshots() == ["alpha", "zeta"]


def test_diff_returns_none_when_no_baseline(manager):
    assert manager.diff("widget", {"id": 1}) is None


def test_diff_returns_none_when_identical(manager):
    manager.save("widget", {"id": 1, "name": "thing"})
    assert manager.diff("widget", {"id": 1, "name": "thing"}) is None


def test_diff_returns_dict_when_changed(manager):
    manager.save("widget", {"id": 1, "name": "thing"})
    result = manager.diff("widget", {"id": 1, "name": "other"})
    assert result is not None
    assert "values_changed" in result


def test_uses_snapshot_dir_env_var_when_no_explicit_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("SNAPSHOT_DIR", str(tmp_path))
    manager = SnapshotManager()
    manager.save("widget", {"id": 1})
    assert (tmp_path / "widget.json").exists()
