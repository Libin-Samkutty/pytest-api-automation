from __future__ import annotations

from pathlib import Path

import pytest
from pact import Pact

# Pact files land in the repo-root `pacts/` dir (gitignored - see scripts/publish-pacts.sh),
# matching the convention carried over from pact-contract-testing-framework.
PACTS_DIR = Path(__file__).resolve().parents[4] / "pacts"


@pytest.fixture
def pact():
    p = Pact("HealthSaaSApp", "DummyJSON").with_specification("V4")
    yield p
    # overwrite=False (default) merges into the existing pact file instead of
    # clobbering it, so interactions from every consumer test accumulate into
    # one HealthSaaSApp-DummyJSON.json.
    p.write_file(PACTS_DIR)


@pytest.fixture
def pact_factory():
    """Yields a callable that mints a fresh `Pact` per call.

    pact-python's Rust-FFI mock server can only be `.serve()`d once per `Pact`
    handle - a second `upon_receiving()`/`.serve()` on the same handle fails
    with "the provider state could not be specified". Multi-step flow tests
    that chain several interactions in one test therefore need one `Pact`
    object per step; all of them still merge into the same pact file since
    `write_file(..., overwrite=False)` accumulates.
    """
    created: list[Pact] = []

    def _make() -> Pact:
        p = Pact("HealthSaaSApp", "DummyJSON").with_specification("V4")
        created.append(p)
        return p

    yield _make

    for p in created:
        p.write_file(PACTS_DIR)
