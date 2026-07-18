# Pending API Automation Work

Tracks capabilities that exist in six repos being considered for retirement, but
are **not yet represented** in `pytest-api-automation`. Each item below survived
a full side-by-side audit (agent-driven, reading both repos' actual source) —
these are genuine gaps, not stylistic differences. Each entry points at the
exact source location so the code is easy to find if/when it gets ported.

Repos audited: `pytest-demo-framework`, `pact-contract-testing-framework`,
`contract-testing-playwright`, `test-data-management`, `jsonplaceholder-api-tests`,
`api-testing-framework`.

Suggested workflow: pick an item, port it into the relevant spot in
`pytest-api-automation` (paths suggested per item), then strike it from this
list. Once a repo's section is empty, it's safe to archive with nothing lost.

---

## `pytest-demo-framework`

- [x] **SMTP-based email service + mocked `smtplib.SMTP`.** Real MIME/TLS
  email-sending code, tested by mocking `smtplib.SMTP` end-to-end.
  Source: `src/myapp/services/email_service.py`,
  `tests/unit/services/test_email_service.py`.
  → Ported as `SmtpEmailService` in
  `pytest-api-automation/src/myapp/services/email_service.py`, added
  alongside the existing stub (renamed to `InMemoryEmailService`); tested in
  `tests/unit/services/test_email_service.py`.

- [x] **HTTP payment-gateway service.** Idempotency keys, timeout/network-error
  branches, multi-currency cents conversion, tested via a mocked `httpx`
  client.
  Source: `src/myapp/services/payment_service.py`,
  `tests/unit/services/test_payment_service.py`.
  → Ported as `HttpPaymentService` in
  `pytest-api-automation/src/myapp/services/payment_service.py`, added
  alongside the existing `PaymentService` stub; tested in
  `tests/unit/services/test_payment_service.py`.

- [x] **Password strength scoring** (weak/medium/strong, 6-point rubric) and
  per-rule `ValidationError` messages.
  Source: `src/myapp/utils/validators.py` (`PasswordValidator.get_strength()`).
  → Ported as `password_strength()` (function, not class) plus
  `validate_password`/`validate_email` raising `ValidationError` with per-rule
  messages, in `pytest-api-automation/src/myapp/utils/validators.py`.

- [x] **`format_price`** (currency-symbol lookup table) and **`truncate_text`**
  helpers.
  Source: `src/myapp/utils/helpers.py`.
  → Ported to `pytest-api-automation/src/myapp/utils/helpers.py`.

- [x] **Classic mock-object unit-testing style** — `MagicMock` + `side_effect`
  repo stubs, `mocker.spy()`.
  Source: `tests/conftest.py` (`mock_user_repository`, `mock_product_repository`
  fixtures).
  → Ported `mock_user_repository`/`mock_product_repository` fixtures to
  `pytest-api-automation/tests/unit/conftest.py`; `pytest-mock` added to
  `requirements-dev.txt`; demonstrated (incl. `mocker.spy()` on a real
  `user_repository`) in `tests/unit/test_mock_style_and_logging.py`. Kept
  alongside the existing real-lightweight-object fixture convention.

- [x] **`caplog`-based log assertion pattern.**
  Source: `tests/conftest.py` (`capture_logs` fixture, `LogCapture` helper).
  → Ported `LogCapture`/`capture_logs` to
  `pytest-api-automation/tests/conftest.py` (root conftest); exercised against
  real `logger.info`/`logger.warning` calls added to `SmtpEmailService`/
  `HttpPaymentService` in `tests/unit/test_mock_style_and_logging.py`.

- [x] **SQLAlchemy engine/session connection management.**
  Source: `src/myapp/database/connection.py` (`DatabaseConnection`).
  → Ported as `DatabaseConnection` in
  `pytest-api-automation/src/myapp/database/connection.py`, kept isolated
  alongside `InMemoryConnection` (not wired into the repositories); tested in
  `tests/unit/test_database_connection.py`. `sqlalchemy>=2.0.0` added to
  `requirements.txt`.

- [x] **Enforced coverage threshold** (`fail_under = 80`).
  Source: `pyproject.toml` (`[tool.coverage.report]`, line ~61).
  → Added `[tool.coverage.run]`/`[tool.coverage.report]`
  (`fail_under = 80`)/`[tool.coverage.html]` to
  `pytest-api-automation/pyproject.toml`. The gate initially regressed to
  74.76% as later phases (GoREST client, social domain, mock server, etc.)
  added unit-untested modules; closed by adding direct unit tests for
  `shared/clients/*`, `response_assertions.py`, `jsonplaceholder_schemas.py`,
  `snapshots/manager.py`, `mocks/handlers/*`, `env_manager.py`, the remaining
  `data_factory`/`lifecycle` builders, and `api/handlers.py` (all via
  `tox -e coverage`'s exact `pytest tests/unit --cov=src --cov=shared`
  scope). Re-verified: 90.66% (296 unit tests, all green; `ruff`/`black`/
  `isort` clean).

- [x] **`tox.ini` multi-env matrix** (lint/coverage/integration/e2e/performance
  as separate one-command envs) and **black/isort** formatter config.
  Source: `tox.ini`, `pyproject.toml`.
  → Added `pytest-api-automation/tox.ini`
  (`py{311,312}`/`lint`/`coverage`/`integration`/`contract`/`e2e`/`performance`
  envs) and `[tool.black]`/`[tool.isort]` to `pyproject.toml`;
  `black`/`isort`/`tox` added to `requirements-dev.txt`. Ran `isort`+`black`
  across `src shared tests` once to clear pre-existing formatting debt so the
  new lint gate passes cleanly; also fixed pre-existing `ruff`/`mypy` issues
  surfaced by the stricter gate (converted `UserRole`/`PaymentStatus`/
  `ChangeCategory` to `StrEnum` via `--unsafe-fixes`).

---

## `pact-contract-testing-framework`

- [x] **Multi-interaction / user-flow contract tests** — chains
  login→`/me`→refresh (and browse→detail) into one test, using distinct
  placeholder tokens per flow to avoid clashing with standalone tests.
  Source: `consumer/tests/pact/multiInteraction.pact.spec.ts`.
  → Ported to
  `pytest-api-automation/tests/contract/pact/consumer/test_multi_interaction_contract.py`
  (a `pact_factory` fixture mints one `Pact` per chained step, since
  pact-python's mock server can only be `.serve()`d once per handle).

- [x] **Query-parameter Pact matching** (`?limit=&skip=`, string-vs-number
  gotcha).
  Source: `consumer/tests/pact/products.pact.spec.ts` ("supports pagination
  with skip and limit").
  → Added `test_list_products_with_pagination` using `.with_query_parameters()`
  in `test_products_contract.py`.

- [x] **Second negative-auth interaction**: "token present but invalid/expired"
  (distinct from "no header at all").
  Source: `consumer/tests/pact/auth.pact.spec.ts` (state `'no valid access
  token is provided'`), `consumer/tests/pact/errors.pact.spec.ts` (state
  `'authentication is required'`).
  → Added `test_get_me_with_invalid_token` as a distinct interaction;
  `test_get_me_without_token` now uses its own `"authentication is required"`
  state. Provider verification's `STATE_HANDLERS`/`UNAUTHENTICATED_INTERACTIONS`
  updated accordingly.

- [x] **Deep matcher composition** — `regex()` on every response's
  Content-Type, a reusable pattern library (JWT/ISO-8601/email/URL/UUID), and
  nested `eachLike`-inside-`eachLike` for objects like `dimensions`/`reviews`/
  `meta`.
  Source: `consumer/tests/pact/products.pact.spec.ts`, `auth.pact.spec.ts`.
  → Product contract deepened to the full nested shape in
  `test_products_contract.py`; `Content-Type` regex matcher added to every
  `will_respond_with` across all consumer files; pattern library ported to
  `tests/contract/pact/consumer/patterns.py`.

- [x] **Offline containerized DummyJSON** for fully offline provider
  verification (not just the app under test).
  Source: `docker/docker-compose.yml` (`ovi2406/dummyjson:latest` service).
  → Added to `pytest-api-automation/docker/docker-compose.yml`; `app`/
  `test-runner` now point at `http://dummyjson:3000`, and the provider
  verifier's `DUMMYJSON_URL` is env-overridable.

- [x] **`pact-broker record-deployment`** step, needed for
  `deployedOrReleased`/`can-i-deploy` semantics to mean anything real.
  Source: `.github/workflows/consumer.yml`, `.github/workflows/provider.yml`.
  → Added `scripts/record-deployment.sh` + steps in
  `.github/workflows/contract.yml`'s `pact-broker-flagship` job.

- [x] **Reusable/callable `can-i-deploy` GitHub Actions workflow**
  (`workflow_call` with typed inputs/outputs, `workflow_dispatch` with a
  pacticipant choice input).
  Source: `.github/workflows/can-i-deploy.yml`.
  → Added standalone `.github/workflows/can-i-deploy.yml` with both triggers
  and a `can-deploy` job output, delegating to `scripts/can-i-deploy.sh`.

- [x] **Enforced coverage threshold** (Jest `coverageThreshold`, hard 80%).
  Source: consumer workspace Jest config.
  → Added `[tool.coverage.report] fail_under = 80` to `pyproject.toml`
  (re-verified after closing the regression noted in the
  `pytest-demo-framework` section above: unit-test coverage is 90.66%,
  comfortably above the gate).

---

## `contract-testing-playwright`

- [x] **Generic fallback classification** for unmatched removals/additions
  (e.g. a removed `info` key, a changed `parameters` array entry) — old engine
  defaults unmatched removals to BREAKING and unmatched additions to
  NON_BREAKING; new engine silently drops anything not matching its three
  known shapes.
  Source: `src/diff_engine.py` (`_classify_removal`,
  `_classify_iterable_removal`/`_classify_iterable_addition` catch-alls).
  → Added matching fallback `else` branches to all four classification loops
  in `pytest-api-automation/tests/contract/schema/src/diff_engine.py`, proven
  by `tests/contract/schema/tests/test_diff_engine_fallbacks.py`.

- [x] **`values_changed` for non-`type` keys** (format/pattern/minLength
  changes inside request/response schemas).
  Source: `src/diff_engine.py` (`_classify_value_change`).
  → Added an `else` branch to `DiffEngine`'s `values_changed` loop, gated on
  request/response context.

- [x] **Swagger 2.0 / `definitions` dual-format fallback.**
  Source: `tests/conftest.py` (`get_schema_component()`).
  → Added `ContractManager.get_schema_component()` with the dual fallback;
  tested in `tests/contract/schema/tests/test_contract_manager.py`.

- [x] **Multi-API breadth as worked examples**: 3-way version diffing
  (clean pure-non-breaking AND clean pure-breaking scenarios, not mixed),
  deeply-nested-required-object validation, `nullable: true` fields exercised
  in a live-validated path, list-envelope semantic checks.
  Source: `contracts/petstore/{v1.0.0,v1.1.0,v2.0.0}.yaml`,
  `contracts/jsonplaceholder/`, `contracts/openbrewerydb/`, `contracts/realworld/`,
  `tests/test_petstore.py`, `tests/test_jsonplaceholder.py`,
  `tests/test_openbrewerydb.py`, `tests/test_realworld.py`.
  → Petstore triad copied to
  `tests/contract/schema/contracts/petstore/` + `test_petstore_schema_drift.py`
  (pure non-breaking / pure breaking, proven directly against `DiffEngine`);
  DummyJSON's `User` schema deepened with a nested-required `address` object
  + live 2-level test; `nullable: true` proven via
  `test_validation_engine_nullable.py` (synthetic spec - DummyJSON has no
  naturally-nullable field); `/products` list-envelope drift check added to
  `test_dummyjson_schema.py`.

- [x] **Coverage-tracking/grading script** (endpoint % + response-code %
  coverage, GOOD/MODERATE/LOW grading, autouse tracking fixture).
  Source: `scripts/coverage_report.py`.
  → Ported to `pytest-api-automation/scripts/coverage_report.py`, backed by
  an autouse `record_coverage`/`save_coverage_data` fixture in
  `tests/contract/schema/tests/conftest.py`.

- [x] **Schema-generator CLI wrapper** (bootstrap a contract from a live URL
  in one command).
  Source: `scripts/generate_schema.py`.
  → Added `pytest-api-automation/scripts/generate_schema.py` CLI wrapping the
  already-ported `infer_schema()`; smoke-tested in
  `tests/contract/schema/tests/test_schema_generator.py` and run manually
  end-to-end against `https://dummyjson.com/products/1`.

- [x] **Adapter pattern** (`OpenAPIRequest`/`OpenAPIResponse` dataclasses
  bridging Playwright → openapi-core protocol).
  Source: `src/adapters.py`.
  → No action taken (by design): target's stack is `jsonschema`/`prance`/httpx,
  not `openapi-core`, so there's no third-party request/response protocol to
  bridge. Recorded here so it isn't mistakenly "ported" later.

---

## `test-data-management`

- [x] **GoREST client + tests** — the biggest single gap across all six
  repos. Real-persistence (non-simulated) CRUD, Bearer-token auth (distinct
  auth model from DummyJSON's session/JWT login), and a 3-level parent→child
  resource chain (user→post→comment), LIFO-cleaned.
  Source: `src/tdm/clients/gorest_client.py`, `src/tdm/factories/article_factory.py`,
  `tests/gorest/test_lifecycle.py`, `tests/gorest/test_parallel_creation.py`.
  → Ported as `shared/clients/gorest_client.py::GoRESTClient`,
  `shared/fixtures/gorest_fixtures.py` (session-scoped, skips without
  `GOREST_TOKEN`), `DataFactory.create_gorest_user`/`create_article`, and
  `tests/integration/test_gorest_lifecycle.py` (3-level chain + LIFO cleanup +
  parallel-creation cases).

- [x] **`LifecycleManager.bulk_create()`** — bulk entity creation/registration
  helper, plus the multi-level LIFO cascade test that proved it.
  Source: `src/tdm/lifecycle/manager.py`, `tests/gorest/test_lifecycle.py`.
  → Added to `pytest-api-automation/shared/fixtures/lifecycle.py`, exercised
  by `tests/unit/shared/test_lifecycle.py` and
  `tests/integration/test_gorest_lifecycle.py`.

- [x] **Standalone `retry` decorator** — reusable exponential-backoff wrapper
  for any callable, not just the internal lifecycle-cleanup loop.
  Source: `src/tdm/utils/retry.py`.
  → Ported to `pytest-api-automation/shared/utils/retry.py`.

- [x] **Standalone `identifiers.py` module** — reusable unique-ID/email/prefix
  helpers, importable from anywhere in the suite.
  Source: `src/tdm/utils/identifiers.py`.
  → Ported to `pytest-api-automation/shared/utils/identifiers.py`.

- [x] **Negative/fuzz payload breadth** — `null_fields`, `boundary_strings`,
  `boundary_ages`, `special_characters_payload`, `unicode_payload`, and the
  `all_negative_payloads(valid_template)` auto-fuzz-every-field convenience.
  Source: `src/tdm/factories/invalid_payload_factory.py`.
  → All 6 missing builders added to
  `pytest-api-automation/shared/fixtures/data_factory.py`'s `DataFactory`.

- [x] **`EnvManager` fail-fast on unknown service name** — old raises
  `KeyError` listing valid services; new silently returns `{}`, masking typos.
  Source: `src/tdm/config/env_manager.py` (`get_service_config`).
  → `pytest-api-automation/shared/config/env_manager.py`'s
  `get_service_config` now raises `KeyError` listing available services.

---

## `jsonplaceholder-api-tests`

- [x] **Strict `additionalProperties: False` schema validation** — rejects
  any unexpected response field.
  Source: `utils/schemas.py`.
  → Ported to `pytest-api-automation/shared/schemas/jsonplaceholder_schemas.py`,
  validated via the existing `assert_matches_schema` helper.

- [x] **Exhaustive negative-test sweep** — malformed JSON bodies, wrong HTTP
  verbs on endpoints, singular-route typos, oversized/null/boolean-mistyped
  fields, asserted as "never crashes with a 5xx" across every resource.
  Source: `tests/test_negative.py`.
  → Ported to
  `pytest-api-automation/tests/integration/test_jsonplaceholder_negative.py`.

- [x] **List/collection contract checks** — "every item in a list shares
  identical keys" and "calling the same endpoint twice returns identical
  data" idempotency checks.
  Source: `tests/test_contract.py`.
  → Ported to
  `pytest-api-automation/tests/integration/test_jsonplaceholder_contract.py`.

- [x] **`pytest-rerunfailures` actually wired up** (`--reruns N
  --reruns-delay N`).
  Source: `requirements.txt`, `pytest.ini`.
  → Wired via a `flaky` marker auto-applied to `live`/`gorest`-marked tests
  in `pytest-api-automation/tests/conftest.py`'s `pytest_collection_modifyitems`
  (scoped rerun, not a blanket `--reruns` CLI flag, so unit-test failures are
  never masked by a retry).

- [x] **`pytest_runtest_logreport` hook** attaching a failed test's response
  body directly into the report.
  Source: `conftest.py`.
  → Added to `pytest-api-automation/tests/conftest.py`, backed by a new
  `shared/utils/last_response.py` registry that
  `shared/clients/jsonplaceholder_client.py` pushes into.

- [x] **Pre-commit-enforced linting.**
  Source: `.pre-commit-config.yaml`.
  → Added `pytest-api-automation/.pre-commit-config.yaml` (`ruff --fix` +
  `mypy`, the latter scoped to `src`/`shared` to match this repo's own
  `mypy src shared` convention - `tests/` was never type-checked and isn't
  the target of this hook). `pre-commit>=3.8.0` added to
  `requirements-dev.txt`. Verified via `pre-commit run --all-files`: clean
  except the two pre-existing, out-of-scope mypy errors already known from
  Phase 6 (`data_factory.py`, `auth_service.py:143`).

---

## `api-testing-framework`

- [x] **Standalone real mock HTTP server** — an actual `node:http` process on
  a real listening port (register/reset/start/stop, handlers return
  `{status, body, delay}`), reachable by any client (Postman, curl, etc.)
  simultaneously across scenarios.
  Source: `src/mocks/handlers/reqres.handler.ts`,
  `src/mocks/handlers/payment.handler.ts`,
  `src/mocks/handlers/notification.handler.ts`.
  → Ported as `MockServer` in
  `pytest-api-automation/shared/mocks/real_mock_server.py` — stdlib
  `http.server.HTTPServer` on a background thread, real OS-assigned socket,
  same `register`/`reset`/`start`/`stop`/`.base_url` contract. Kept alongside
  the existing `respx`-based in-process mock, not a replacement for it.
  Tested in `tests/unit/test_real_mock_server.py`.

- [x] **HTTP-level fake third-party gateway** with network delay/timeout/
  failure simulation (payment/notification).
  Source: `src/mocks/handlers/payment.handler.ts`,
  `src/mocks/handlers/notification.handler.ts`.
  → Ported success/failure/delay handler variants as
  `pytest-api-automation/shared/mocks/handlers/payment_handler.py` and
  `notification_handler.py`. Wired into
  `tests/integration/test_payment_service_live_mock.py`, which points the
  Phase-6 `HttpPaymentService` at the real mock server and proves its own
  `timeout` parameter actually fires under real (delayed) network latency —
  something a mocked `httpx` client can't demonstrate.

- [x] **Two structurally different APIs in one repo**, including a social/
  relational domain (follow/favorite, multi-user ownership/permission
  enforcement) — not just a second flat-CRUD target.
  Source: `src/services/realworld/`, `tests/realworld/workflows.spec.ts`
  (author vs. non-author, profile follow/unfollow).
  → Built as a new in-process domain (DummyJSON has no such endpoints to
  target): `Article` model (`pytest-api-automation/src/myapp/models/article.py`),
  `following`/`followers` added to `User`
  (`src/myapp/models/user.py`), `ArticleRepository`
  (`src/myapp/database/repositories.py`), `SocialService` + `ForbiddenError`
  (`src/myapp/services/social_service.py`, `services/exceptions.py`), wired
  into the real FastAPI app via `SocialHandler`/new `/articles`,
  `/articles/{slug}/favorite`, `/users/{user_id}/follow` routes
  (`src/myapp/api/handlers.py`, `api/routes.py`, `main.py`). Unit-tested in
  `tests/unit/services/test_social_service.py`; multi-actor author-vs-non-author
  permission enforcement and follow/favorite proven over real HTTP in
  `tests/e2e/test_multi_user_workflows.py`.

- [x] **Postman collection co-located with and pointed at the same
  infrastructure as a Playwright suite** — a "one project, two tools, same
  backend" demonstration.
  Source: `postman_collection.json` (repo root).
  → Added `pytest-api-automation/postman/pytest-api-automation.postman_collection.json`
  - a DummyJSON folder (Auth/Products/Users, same live provider `tests/integration`
  and `tests/contract` target) plus a Mock Server folder pointed at the
  Phase-7 real socket server, startable via new `scripts/start_mock_server.py`.
  Verified end-to-end with `newman run` (18 requests, 35 assertions, all
  passing) against both the live DummyJSON API and the local mock server.

- [ ] `INTERVIEW_PREP_GUIDE.md` itself — non-technical, only relevant if this
  specific document has standalone value to you independent of the code it
  describes.
  Source: `INTERVIEW_PREP_GUIDE.md` (repo root).
  → Intentionally skipped per explicit decision: only this specific document
  has standalone value, not the capability it describes, so there's nothing
  to port into `pytest-api-automation`.

---

## Not gaps — confirmed dead/unused in the source repo itself

Noted during the audits so they don't get mistakenly "ported" later:

- `pytest-demo-framework`: `factory_boy`, `freezegun`, `pytest-lazy-fixture`,
  `responses` are listed in `requirements-dev.txt` but never imported/used.
  `tests/fixtures/product_fixtures.py`, `user_fixtures.py`, `test_data/*.json`
  are not wired into pytest at all (no `pytest_plugins`, no imports).
- `contract-testing-playwright`: `tests/test_diff_engine.py` only tests the
  regex-based `scripts/diff_contracts.py::analyze_diff`, never the OOP
  `src/diff_engine.py::DiffEngine` class the README holds up as canonical —
  so the "real" engine was already under-tested in the source repo too.
