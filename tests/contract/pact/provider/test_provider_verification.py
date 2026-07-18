"""Provider verification: does DummyJSON honour HealthSaaSApp's consumer contract?

Two source modes, selected by whether `PACT_BROKER_BASE_URL` is set:

- Unset (local dev, no Docker): verifies straight from the local pact file via
  `Verifier.add_source()` - no broker needed. This is the path exercised and
  proven in this environment (see README's Docker caveat - no Docker install
  available here).
- Set (CI, via docker-compose's pact-broker service): verifies via
  `Verifier.broker_source()` and publishes results with
  `set_publish_options()`, exactly the flagship flow `contract.yml` runs. This
  path is written against pact-python 3.4's real, confirmed method signatures
  but has not been exercised end-to-end locally, since Docker isn't installed
  on this dev machine - the same caveat the spec calls out for the
  broker/can-i-deploy flow generally.
"""

from __future__ import annotations

import os
import re

import pytest
from pact import Verifier

from tests.contract.pact.provider.conftest import DUMMYJSON_HOST, DUMMYJSON_URL, PACT_FILE

pytestmark = pytest.mark.contract

PACT_BROKER_BASE_URL = os.getenv("PACT_BROKER_BASE_URL")
GIT_COMMIT = os.getenv("GIT_COMMIT", "local")
GIT_BRANCH = os.getenv("GIT_BRANCH", "master")

# Excluded entirely: pact-python's Rust-FFI verifier can inject a static custom
# *header* at verification time (see `live_access_token` in conftest.py) but has no
# equivalent hook to rewrite a request *body* - and DummyJSON's real /auth/refresh
# rejects the pact's placeholder refresh-token string with 403. This is the same
# class of limitation the spec documents for headers, just one level deeper for a
# request body. The consumer-side contract test for it
# (test_refresh_returns_new_tokens) still runs and passes against Pact's own mock
# server, documenting HealthSaaS's expected shape - it's just excluded here.
UNAUTHENTICATED_INTERACTIONS = [
    "a login request with valid credentials",
    "a login request with invalid credentials",
    "a request for the profile with no token provided",
    "a request for authenticated user without valid token",
    "a request for the product list",
    "a request for products with pagination",
    "a request for product 1",
    "a request for a product that doesn't exist",
    "a request to add a product",
    "a request for a user that doesn't exist",
]

# The one interaction that needs the live-minted Authorization header. Verified
# separately: a Verifier's custom header applies to *every* request in a run, so
# mixing it with `UNAUTHENTICATED_INTERACTIONS` would wrongly authenticate the
# "no token provided" case too.
AUTHENTICATED_INTERACTIONS = ["a request for the authenticated user's profile"]

STATE_HANDLERS = {
    "a user with username emilys exists": lambda: None,
    "no user exists with given credentials": lambda: None,
    "a valid access token exists": lambda: None,
    "no valid access token is provided": lambda: None,
    "authentication is required": lambda: None,
    "products exist": lambda: None,
    "a product with id 1 exists": lambda: None,
    "no product with id 99999 exists": lambda: None,
    "product creation is enabled": lambda: None,
    "no user with id 99999 exists": lambda: None,
}


def _description_pattern(descriptions: list[str]) -> str:
    return f"^({'|'.join(re.escape(d) for d in descriptions)})$"


def _base_verifier() -> Verifier:
    verifier = Verifier("DummyJSON", host=DUMMYJSON_HOST).add_transport(url=DUMMYJSON_URL)
    if PACT_BROKER_BASE_URL:
        return verifier.broker_source(PACT_BROKER_BASE_URL).set_publish_options(
            version=GIT_COMMIT, branch=GIT_BRANCH
        )
    return verifier.add_source(PACT_FILE)


@pytest.mark.live
def test_provider_honours_consumer_contracts(live_access_token):
    if not PACT_BROKER_BASE_URL and not PACT_FILE.exists():
        pytest.skip(
            f"no pact file at {PACT_FILE} - run `pytest tests/contract/pact/consumer/` first "
            "to generate it"
        )

    unauthenticated_verifier = (
        _base_verifier()
        .filter(description=_description_pattern(UNAUTHENTICATED_INTERACTIONS))
        .state_handler(STATE_HANDLERS)
    )
    unauthenticated_verifier.verify()

    authenticated_verifier = (
        _base_verifier()
        .filter(description=_description_pattern(AUTHENTICATED_INTERACTIONS))
        .add_custom_header("Authorization", f"Bearer {live_access_token}")
        .state_handler(STATE_HANDLERS)
    )
    authenticated_verifier.verify()
