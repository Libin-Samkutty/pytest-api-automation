"""Response-shape snapshot baselines with diff-on-change.

Complements the OpenAPI schema-drift detector with lighter-weight structural
snapshots of individual response shapes.
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_DEFAULT_DIR = Path(__file__).resolve().parent / "data"


class SnapshotManager:
    def __init__(self, snapshot_dir: str | Path | None = None) -> None:
        self.snapshot_dir = Path(snapshot_dir or os.getenv("SNAPSHOT_DIR") or _DEFAULT_DIR)
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)

    def save(self, name: str, data: Any) -> Path:
        envelope = {
            "_snapshot_meta": {
                "name": name,
                "created_utc": datetime.now(UTC).isoformat(),
            },
            "data": data,
        }
        path = self._path(name)
        path.write_text(json.dumps(envelope, indent=2, default=str), encoding="utf-8")
        return path

    def load(self, name: str) -> Any:
        path = self._path(name)
        if not path.exists():
            raise FileNotFoundError(f"no snapshot named '{name}' at {path}")
        return json.loads(path.read_text(encoding="utf-8"))["data"]

    def exists(self, name: str) -> bool:
        return self._path(name).exists()

    def delete(self, name: str) -> None:
        self._path(name).unlink(missing_ok=True)

    def list_snapshots(self) -> list[str]:
        return sorted(p.stem for p in self.snapshot_dir.glob("*.json"))

    def diff(self, name: str, current: Any) -> dict | None:
        """Diff `current` against the saved baseline. Returns None if there's
        no baseline yet, or if there's no difference."""
        if not self.exists(name):
            return None
        from deepdiff import DeepDiff

        result = DeepDiff(self.load(name), current, ignore_order=True)
        return dict(result) if result else None

    def _path(self, name: str) -> Path:
        return self.snapshot_dir / f"{name}.json"
