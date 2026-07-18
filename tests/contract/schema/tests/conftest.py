from __future__ import annotations

import json
from pathlib import Path

import pytest
from src.contract_manager import ContractManager

CONTRACTS_DIR = Path(__file__).resolve().parent.parent / "contracts"

_coverage_data: list[dict] = []


def record_coverage(method: str, path: str, status_code: int) -> None:
    """Called from live schema tests to feed scripts/coverage_report.py."""
    _coverage_data.append({"method": method.upper(), "path": path, "status_code": str(status_code)})


@pytest.fixture(scope="session", autouse=True)
def save_coverage_data():
    yield
    if _coverage_data:
        Path("coverage_data.json").write_text(
            json.dumps(_coverage_data, indent=2), encoding="utf-8"
        )


@pytest.fixture
def contract_manager() -> ContractManager:
    return ContractManager(CONTRACTS_DIR)
