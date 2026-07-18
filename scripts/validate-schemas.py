#!/usr/bin/env python
"""CI helper: run the DummyJSON OpenAPI schema-drift check standalone (outside
pytest) and print a human-readable report.

Note: the two DummyJSON contract versions checked into this repo
(tests/contract/schema/contracts/dummyjson/v1.0.0.yaml and v1.1.0.yaml) contain
one *deliberate* breaking change, used to demonstrate the gate firing (see
tests/contract/schema/tests/test_schema_drift.py, which asserts the change IS
detected). Running this script against that exact pair will therefore always
report a breaking change and exit 1 - that's the point, not a bug. In
schema-validation.yml this runs as an informational step
(`continue-on-error: true`); the pass/fail gate that actually blocks CI is the
pytest suite, which is green because it correctly asserts the break is caught.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = REPO_ROOT / "tests" / "contract" / "schema"
sys.path.insert(0, str(SCHEMA_DIR))

from src.contract_manager import ContractManager  # noqa: E402
from src.diff_engine import DiffEngine  # noqa: E402


def main() -> int:
    manager = ContractManager(SCHEMA_DIR / "contracts")
    api_name = "dummyjson"
    versions = manager.list_versions(api_name)

    if len(versions) < 2:
        print(f"Need at least 2 versions of '{api_name}' to diff, found: {versions}")
        return 0

    old_version, new_version = versions[-2], versions[-1]
    old_spec = manager.load_spec(api_name, old_version)
    new_spec = manager.load_spec(api_name, new_version)

    report = DiffEngine().diff(old_spec, new_spec)
    print(f"Comparing {api_name} {old_version} -> {new_version}")
    print(report.summary())

    if report.is_breaking:
        print("\nBREAKING CHANGES DETECTED.")
        return 1

    print("\nNo breaking changes detected.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
