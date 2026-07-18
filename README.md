# pytest-api-automation

[![Unit & Integration](https://github.com/Libin-Samkutty/pytest-api-automation/actions/workflows/unit-integration.yml/badge.svg)](https://github.com/Libin-Samkutty/pytest-api-automation/actions/workflows/unit-integration.yml)
[![Contract](https://github.com/Libin-Samkutty/pytest-api-automation/actions/workflows/contract.yml/badge.svg)](https://github.com/Libin-Samkutty/pytest-api-automation/actions/workflows/contract.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Pytest-based API test automation anchored on the real public API
[dummyjson.com](https://dummyjson.com) — a five-layer test pyramid (unit,
integration, contract, e2e, performance) built around a from-scratch FastAPI
service with a genuine JWT access/refresh auth chain, consumer-driven
contract testing via Pact, and OpenAPI schema-drift detection. Two further
live providers ([GoREST](https://gorest.co.in), a real-persistence
create/read/delete lifecycle target, and
[JSONPlaceholder](https://jsonplaceholder.typicode.com), a never-crashes
negative-path/contract target) round out the integration layer, and a
synthetic social/relational domain (follow/favorite, multi-user ownership)
is modeled in-process since no live provider here exposes one.

This repo is also the consolidation point for six sibling repos being
retired (`pytest-demo-framework`, `pact-contract-testing-framework`,
`contract-testing-playwright`, `test-data-management`,
`jsonplaceholder-api-tests`, `api-testing-framework`) — every capability gap
identified in a side-by-side audit of those repos was ported in here; see
[`PENDING-API-AUTOMATION.md`](PENDING-API-AUTOMATION.md) for the full
gap-by-gap record of what moved where.

Complements [`postman-newman-automation`](../postman-newman-automation)
(collaborative/exploratory API regression via Postman/Newman) and
[`performance-test-suite`](../performance-test-suite) (JMeter load/soak
testing) — this is the layer that requires code: complex auth chains,
consumer-driven contracts, and API-version drift detection. A small
`postman/` collection also lives in this repo (see
[Postman Collection](#postman-collection)), but for a narrower purpose than
the standalone sibling: pairing the same live DummyJSON coverage with the
real socket-based mock server below, not full exploratory regression.

## Contents

1. [Project Overview](#project-overview)
2. [Tech Stack](#tech-stack)
3. [Prerequisites](#prerequisites)
4. [Quick Start](#quick-start)
5. [Project Structure](#project-structure)
6. [Architecture](#architecture)
7. [Key Framework Capabilities](#key-framework-capabilities)
8. [Running Tests](#running-tests)
9. [Postman Collection](#postman-collection)
10. [Docker Setup](#docker-setup)
11. [CI/CD](#cicd)
12. [Reporting](#reporting)
13. [Coverage](#coverage)
14. [Engineering Decisions](#engineering-decisions)
15. [Migration Note](#migration-note)
16. [License](#license)
17. [References](#references)

---

## Project Overview

DummyJSON anchors the contract/schema-drift/JWT-consumer story that ties the
whole repo together. `src/myapp/` is a small FastAPI **consumer** service
(register/login/refresh/logout, users, products, plus the social/relational
domain below) with a real JWT chain; DummyJSON is the **external provider**
it depends on for contract and schema-drift purposes. The Pact contracts
describe what the consumer expects from DummyJSON; the OpenAPI contracts
describe DummyJSON's versioned API surface.

Two further live providers extend the integration layer for capabilities
DummyJSON doesn't exercise: **GoREST** (real persistence — create, read,
delete actually stick, unlike DummyJSON's simulated writes) for multi-level
parent→child lifecycle and cleanup testing, and **JSONPlaceholder** (a
never-crashes fake REST API) for negative-path/malformed-input and
cross-resource contract coverage. Both are optional/skip-clean where
appropriate (GoREST needs a free token; JSONPlaceholder needs nothing).

Since none of the three live providers exposes a social/relational domain
(follow/favorite, multi-user content ownership), that piece is modeled
entirely in-process — new `Article`/`User.following` models, a
`SocialService`, and real FastAPI routes — and tested against the app itself
rather than a live backend.

| Layer | Target | Purpose |
|---|---|---|
| Unit | `src/myapp/` internal logic | JWT auth chain, social service, validators, models — no I/O |
| Integration | FastAPI app + DummyJSON + GoREST + JSONPlaceholder | Real HTTP, live and virtualized-mock modes |
| Contract | Consumer ↔ DummyJSON | Pact CDC + OpenAPI schema-drift detection |
| E2E | FastAPI app full flows | register → login → refresh → logout; multi-user article/follow workflows |
| Performance | DummyJSON via client | p95 / sub-2s response-time assertions |

---

## Tech Stack

| Component | Technology |
|---|---|
| Test Framework | pytest 8+ (`pytest-xdist`, `pytest-rerunfailures`, `pytest-mock`) |
| Web Framework (system under test) | FastAPI + Pydantic v2 |
| Auth | `python-jose` (JWT), `passlib[bcrypt]` |
| HTTP Client | `httpx` |
| Real-persistence client | `GoRESTClient` (`gorest.co.in`) |
| Negative-path client | `JSONPlaceholderClient` (`jsonplaceholder.typicode.com`) |
| Contract Testing | `pact-python` 3.4 (Pact Spec V4) |
| Schema-Drift Detection | `deepdiff`, `jsonschema`, `prance`, `openapi-spec-validator`, `genson` |
| Test Data Generation | `Faker`, `api-test-data-generator` |
| Service Virtualization | `respx` (in-process) + stdlib `http.server`-based real socket mock (`shared/mocks/real_mock_server.py`) |
| Illustrative real-DB seam | `sqlalchemy` (`DatabaseConnection`, isolated from the in-memory repositories) |
| Real SMTP / HTTP payment gateway | `smtplib` (`SmtpEmailService`), `httpx` (`HttpPaymentService`) — added alongside the existing in-memory stubs |
| Reporting | `allure-pytest`, `pytest-cov`, `pytest-benchmark` |
| Lint / Format / Type-check | `ruff`, `mypy`, `black`, `isort`, enforced via `pre-commit` |
| Multi-env test matrix | `tox` (`py311`/`py312`, `lint`, `coverage`, `integration`, `contract`, `e2e`, `performance`) |
| Manual/exploratory API client | Postman/Newman (`postman/`) |
| Containerization | Docker & Docker Compose (app + Pact Broker + test-runner) |
| CI/CD | GitHub Actions |

---

## Prerequisites

- Python 3.11 or 3.12 — some dependencies (`pact-python`, `deepdiff`) lag
  behind the newest CPython release; this repo is built and tested on 3.12.
- Docker + Docker Compose — optional, only needed for the brokered Pact flow
  (`docker/docker-compose.yml`). Everything else runs without it.
- A free [GoREST](https://gorest.co.in/my-account/access-tokens) token,
  exported as `GOREST_TOKEN` — optional; `gorest`-marked tests skip cleanly
  (not fail) when unset, so CI never breaks on a missing personal secret.
- [Newman](https://www.npmjs.com/package/newman) (`npm install -g newman`) —
  optional, only needed to run the `postman/` collection from the CLI.

---

## Quick Start

```bash
py -3.12 -m venv .venv
.venv\Scripts\activate            # or: source .venv/bin/activate

pip install -r requirements-dev.txt
```

```bash
pytest tests/unit/                       # fast, no I/O, ~15s
pytest tests/ -m "not live and not gorest"  # everything except live-network/GoREST tests
pytest tests/ -m "live"                  # hits real dummyjson.com / jsonplaceholder.typicode.com
GOREST_TOKEN=xxx pytest tests/ -m gorest # hits real gorest.co.in (skips cleanly without a token)
```

`passlib[bcrypt]` needs `bcrypt==4.0.1` specifically — newer bcrypt releases
removed an attribute passlib's backend-detection probe relies on. Already
pinned in `requirements.txt`.

---

## Project Structure

```
pytest-api-automation/
├── src/myapp/                      # FastAPI consumer app — real JWT auth chain
│   ├── api/            handlers.py, routes.py — auth/users/products + social/article routes
│   ├── database/       connection.py (in-memory + illustrative SQLAlchemy DatabaseConnection),
│   │                   repositories.py (User/Product/Article, in-memory)
│   ├── models/         user.py (incl. following/followers), product.py, article.py
│   ├── services/       auth_service.py (JWT), email_service.py (in-memory + SmtpEmailService),
│   │                   payment_service.py (in-memory + HttpPaymentService),
│   │                   social_service.py (follow/favorite, author-only enforcement),
│   │                   exceptions.py (incl. ForbiddenError)
│   ├── utils/          helpers.py, validators.py
│   ├── config.py       pydantic-settings, .env-driven
│   └── main.py         FastAPI app factory
│
├── tests/
│   ├── conftest.py                 # root fixtures, marker auto-tagging, LogCapture, response-body-on-failure hook
│   ├── unit/                       # models, services (incl. JWT chain, social service), utils,
│   │                                 mock-object style (test_mock_style_and_logging.py),
│   │                                 real_mock_server unit tests
│   ├── integration/                 # auth/users/products against DummyJSON, live + mocked;
│   │   │                             GoREST lifecycle; JSONPlaceholder negative/contract;
│   │   │                             payment service against the real mock server
│   │   └── test_migrated_robot_cases.py   # see Migration Note
│   ├── e2e/                         # register→login→refresh→logout, LIFO teardown;
│   │                                 multi-user article/follow workflows
│   ├── contract/
│   │   ├── pact/{consumer,provider}/       # pact-python 3.4, incl. multi-interaction flows
│   │   └── schema/{contracts/{dummyjson,petstore}, src/, tests/}   # DiffEngine, drift fallbacks
│   └── performance/                 # p95/sub-2s asserts + pytest-benchmark
│
├── shared/
│   ├── fixtures/        data_factory.py, auth_fixtures.py, lifecycle.py (incl. bulk_create),
│   │                    mock_fixtures.py, gorest_fixtures.py
│   ├── clients/         dummyjson_client.py, gorest_client.py, jsonplaceholder_client.py
│   ├── assertions/      response_assertions.py
│   ├── config/          env_manager.py + environments.yaml (dummyjson/gorest/jsonplaceholder)
│   ├── mocks/           dummyjson_mock.py (respx, in-process) +
│   │                    real_mock_server.py (stdlib http.server, real socket) +
│   │                    handlers/{payment_handler,notification_handler}.py
│   ├── schemas/         jsonplaceholder_schemas.py
│   ├── snapshots/       manager.py
│   └── utils/           retry.py, identifiers.py, last_response.py
│
├── postman/             pytest-api-automation.postman_collection.json — DummyJSON + Mock Server
├── docker/              Dockerfile (app/test targets), docker-compose.yml (incl. offline dummyjson)
├── scripts/             can-i-deploy.sh, publish-pacts.sh, record-deployment.sh,
│                        validate-schemas.py, coverage_report.py, generate_schema.py,
│                        start_mock_server.py
├── .github/workflows/   unit-integration.yml, contract.yml, can-i-deploy.yml,
│                        schema-validation.yml, nightly.yml
├── pyproject.toml · pytest.ini · tox.ini · .pre-commit-config.yaml
├── requirements.txt · requirements-dev.txt · .env.example
├── PENDING-API-AUTOMATION.md        # gap-by-gap record of the 6-repo consolidation
└── MIGRATION.md
```

---

## Architecture

```
                       ┌──────────────────────────────────────────────────┐
                       │        CI/CD GATES  (GitHub Actions)              │
                       │  push → unit + integration        (fast)          │
                       │  PR   → contract + can-i-deploy    (MERGE BLOCK)  │
                       │  cron → schema-drift / nightly full + Allure      │
                       └───────────────────────┬──────────────────────────┘
                                                │ triggers
 ┌──────────────────────────────────────────────────────────────────────────────┐
 │                           pytest-api-automation                                 │
 │                                                                                  │
 │   TEST PYRAMID  (each layer: its own conftest + distinct CI trigger)            │
 │                                                                                  │
 │              ▲     E2E ........ full register→login→refresh→logout; multi-user       │
 │            ╱   ╲              article/follow workflows (social domain, in-process)  │
 │          ╱  ▲  ╲   Contract ... Pact CDC (consumer→broker→provider verify)       │
 │        ╱  Integr. ╲          +   OpenAPI schema-drift / breaking-change engine    │
 │      ╱   Unit (many) ╲ ..... real HTTP: consumer app ↔ DummyJSON/GoREST/         │
 │     ────────────────────      JSONPlaceholder; payment svc ↔ real mock server    │
 │                       Unit … business logic · JWT auth chain · social service ·   │
 │                                validators (no I/O)                                │
 │                       Performance … p95 / sub-2s response-time asserts            │
 │                                                                                  │
 │   ┌──────────────────────────── SHARED KERNEL ────────────────────────────────┐ │
 │   │ DataFactory (Faker / schema-driven)                                        │ │
 │   │ DummyJSONClient · GoRESTClient · JSONPlaceholderClient (typed httpx)       │ │
 │   │ response_assertions  ·  auth_fixtures  ·  lifecycle & LIFO teardown        │ │
 │   │ real_mock_server (stdlib http.server, real socket) + payment/notif handlers│ │
 │   └────────────────────────────────────────────────────────────────────────────┘│
 └──────────────────────────────────────────────────────────────────────────────┘
              │                                                    │
  consumer    ▼                                                    ▼  external providers
 ┌───────────────────────────┐        consumer-driven        ┌───────────────────────┐
 │  FastAPI consumer app       │───────── contract ───────────▶│   DummyJSON (public)  │
 │  src/myapp  (real JWT      │                               │   dummyjson.com       │
 │  access+refresh, users,    │◀── OpenAPI v1.0.0 / v1.1.0 ──│   (auth/users/        │
 │  products, articles,       │      versioned contracts      │    products/carts)    │
 │  follow/favorite)          │                               ├───────────────────────┤
 │                            │────── real persistence ──────▶│   GoREST (public)     │
 │                            │                               │   gorest.co.in        │
 │                            │───── never-crashes fake ─────▶│   JSONPlaceholder     │
 │                            │                               │   .typicode.com       │
 └───────────────────────────┘                               └───────────────────────┘
```

### Contract subsystem

```
  PR opened
     │
     ├─▶ [Pact track]  consumer tests run ─▶ generate pacts ─▶ (CI) publish to Pact Broker
     │                                                          (local dev: verify straight from
     │        │                                                  the pact file, no broker needed)
     │        ▼
     │   provider verification  (Verifier reads the pact, hits real DummyJSON, live token
     │        │                  minted pre-run + injected as a static header)
     │        ▼
     │   can-i-deploy CLI  ── asks the broker "is this consumer version safe for production?"
     │        ├── PASS ─▶ PR may merge
     │        └── FAIL ─▶ PR BLOCKED until provider verification is green
     │
     └─▶ [Schema track]  DiffEngine compares DummyJSON OpenAPI v1.0.0 vs v1.1.0
              └── breaking change (removed field) ─▶ fails the schema-drift assertion
```

### Component view

```mermaid
flowchart TB
  subgraph CI["GitHub Actions"]
    UI[unit-integration.yml]
    CT[contract.yml + can-i-deploy]
    SD[schema-validation.yml]
    NI[nightly.yml + Allure]
  end
  subgraph REPO["pytest-api-automation"]
    subgraph KERNEL["shared kernel"]
      DF[DataFactory]:::k
      CLI[DummyJSONClient<br/>GoRESTClient<br/>JSONPlaceholderClient]:::k
      RA[response_assertions]:::k
      AF[auth_fixtures]:::k
      MS[real_mock_server<br/>stdlib http.server]:::k
    end
    U[unit<br/>incl. social service]:::t --> KERNEL
    I[integration]:::t --> KERNEL
    C[contract: pact]:::t --> KERNEL
    S[contract: schema-diff]:::t
    E[e2e workflows<br/>incl. multi-user social]:::t --> KERNEL
    P[performance]:::t --> KERNEL
  end
  APP[FastAPI consumer app<br/>src/myapp · JWT auth ·<br/>social/article domain]:::app
  BROKER[(Pact Broker<br/>Docker)]:::inf
  DJ[DummyJSON<br/>public API]:::ext
  GR[GoREST<br/>public API]:::ext
  JP[JSONPlaceholder<br/>public API]:::ext

  U --> APP
  I --> APP & DJ & GR & JP
  I --> MS
  C --> BROKER --> DJ
  S --> DJ
  E --> APP & DJ
  CI --> REPO
  classDef t fill:#e8f0fe,stroke:#4a76d4;
  classDef k fill:#fef7e0,stroke:#d4a017;
  classDef app fill:#e6f4ea,stroke:#34a853;
  classDef ext fill:#fce8e6,stroke:#d93025;
  classDef inf fill:#f3e8fd,stroke:#8430ce;
```

---

## Key Framework Capabilities

### The JWT Auth Chain

`src/myapp/services/auth_service.py` implements a real access/refresh chain
rather than an opaque-token stand-in:

- **Access token** — short-lived, HS256-signed, claims `sub`/`role`/`type`/`iat`/`exp`/`jti`.
- **Refresh token** — longer-lived, tracked server-side by `jti` within a
  `family`. `refresh()` rotates it (marks the old `jti` used, issues a new
  pair in the same family); replaying an already-used or revoked refresh
  token **revokes the whole family** — reuse detection.
- Password hashing via `passlib[bcrypt]`.

Three demonstrable behaviors, each with its own unit test: signature/tamper
rejection, expiry (both at the JWT level and the server-side-record level),
and refresh-rotation/reuse-detection.

### Service Virtualization

`shared/mocks/dummyjson_mock.py` is a `respx`-based virtualized DummyJSON
covering every endpoint `DummyJSONClient` calls, so integration and contract
tests run deterministically offline instead of depending on the live,
rate-limited public API. CI's push-triggered job excludes live-network cases
by default (`-m "not live"`); only the nightly job hits the live API
(`-m live`) — every integration test is written once and runs both ways.

### Response Snapshot Testing

`shared/snapshots/manager.py` saves response-shape baselines and diffs new
responses against them with DeepDiff, a lighter-weight regression signal that
complements the OpenAPI schema-drift detector — useful for catching shape
drift on endpoints that don't have a full contract yet.

### Micro-Benchmarking

`tests/performance/test_response_times.py` pairs p95/sub-2s response-time
assertions against real DummyJSON with `pytest-benchmark` in-process
client-call timing — distinct from (and complementary to) the JMeter
load-testing sibling repo, which covers real load/soak testing.

### Multi-Environment Configuration

`shared/config/env_manager.py` resolves config across `local`/`staging`/`prod`
from a single YAML file plus `.env`, with `${VAR}` interpolation against the
process environment — the same mechanism `myapp.config.Settings` uses for the
app itself.

### Real-Persistence Lifecycle Testing (GoREST)

`shared/clients/gorest_client.py` talks to [GoREST](https://gorest.co.in), a
public API where create/update/delete genuinely persist server-side (unlike
DummyJSON's simulated writes). `tests/integration/test_gorest_lifecycle.py`
exercises multi-level parent→child→grandchild chains (user→post→comment)
with LIFO cleanup via `LifecycleManager.bulk_create`, plus parallel-creation
and already-deleted-entity cases. Skips cleanly (not a failure) when
`GOREST_TOKEN` is unset, and every `gorest`-marked test gets an automatic
retry (`pytest-rerunfailures`) since it depends on a live, rate-limited
third-party API.

### Negative-Path & Cross-Resource Contract Coverage (JSONPlaceholder)

`shared/clients/jsonplaceholder_client.py` targets
[JSONPlaceholder](https://jsonplaceholder.typicode.com), a fake REST API that
never returns a 5xx no matter how malformed the input.
`tests/integration/test_jsonplaceholder_negative.py` parametrizes malformed
IDs, invalid routes, wrong HTTP verbs, and syntactically-broken JSON bodies
across five resource types, asserting the never-crashes contract holds;
`test_jsonplaceholder_contract.py` checks key/type consistency and response
stability across repeated calls.

### Real Socket-Based Mock Server

`shared/mocks/real_mock_server.py` is a `MockServer` built on stdlib
`http.server.HTTPServer` in a background thread — a genuine socket on an
OS-assigned port, distinct from `dummyjson_mock.py`'s in-process `respx`
interception. `tests/integration/test_payment_service_live_mock.py` points
`HttpPaymentService` at it and proves the service's own `timeout` parameter
actually fires under real (delayed) network latency — something a mocked
`httpx.Client` can't demonstrate. `scripts/start_mock_server.py` runs it
standalone on a fixed port for the [Postman collection](#postman-collection)
or manual curl/Postman exploration.

### Social/Relational Domain

Since none of this repo's three live providers exposes a social/relational
domain, `src/myapp/models/article.py` (`Article`, `favorited_by`),
`User.following`/`followers`, and `src/myapp/services/social_service.py`
model one entirely in-process: follow/unfollow, favorite/unfavorite, and
author-only mutation enforcement (a non-author edit/delete raises
`ForbiddenError`, surfaced as HTTP 403). Wired into real FastAPI routes
(`/articles`, `/articles/{slug}/favorite`, `/users/{user_id}/follow`) and
proven over real HTTP with two independently-authenticated actors in
`tests/e2e/test_multi_user_workflows.py`.

### Real SMTP Email & HTTP Payment Gateway

`SmtpEmailService` (`smtplib` + MIME, TLS-gated) and `HttpPaymentService`
(idempotency keys, multi-currency cents conversion, timeout vs. network-error
handling) sit alongside the original in-memory `InMemoryEmailService`/
`PaymentService` stubs rather than replacing them — real network code for
tests that need it, without breaking existing callers of the simpler stubs.

---

## Running Tests

```bash
# By layer
pytest tests/unit/
pytest tests/integration/
pytest tests/e2e/
pytest tests/contract/pact/consumer/
pytest tests/contract/pact/provider/
pytest tests/contract/schema/
pytest tests/performance/

# By marker
pytest -m unit
pytest -m "integration and mocked"     # deterministic, offline
pytest -m "integration and live"       # hits real dummyjson.com/jsonplaceholder.typicode.com
pytest -m gorest                       # hits real gorest.co.in (needs GOREST_TOKEN)
pytest -m contract                     # pact only — see note below
pytest -m performance

# Coverage
pytest tests/unit/ --cov=src --cov-report=term

# Allure results
pytest tests/ --alluredir=reports/allure-results
allure generate reports/allure-results --clean -o reports/allure-report
allure open reports/allure-report
```

Every test in `unit/`, `integration/`, `e2e/`, and `performance/` carries the
marker matching its directory, auto-tagged in `tests/conftest.py`'s
`pytest_collection_modifyitems` if a file forgets the explicit `pytestmark`.
`contract/` is the exception: that auto-tagging doesn't extend to
`contract/pact/` or `contract/schema/`, and not every file under
`contract/schema/` sets an explicit `schema` marker — so `-m contract` only
reliably selects the Pact tests, and `-m schema` under-selects the schema
suite. Prefer running by directory (`pytest tests/contract/pact/` /
`pytest tests/contract/schema/`) for guaranteed full coverage of either
track.

---

## Postman Collection

`postman/pytest-api-automation.postman_collection.json` pairs the same live
DummyJSON coverage this repo's pytest suite targets with the
[real mock server](#real-socket-based-mock-server) above — a "one project,
two tools, same backend" demonstration, not a replacement for the standalone
[`postman-newman-automation`](../postman-newman-automation) sibling.

```bash
# Start the mock server first (separate terminal) — required for the
# "Mock Server" folder; the "DummyJSON" folder needs nothing extra.
python scripts/start_mock_server.py --port 9091

# Run the whole collection headlessly
newman run postman/pytest-api-automation.postman_collection.json
```

Or import the JSON file directly into the Postman app. Two folders:

- **DummyJSON** — Auth (login, `/auth/me`, incl. an unauthenticated-401
  case), Products, Users — against the real live API, no setup required.
- **Mock Server** — Payments and Notifications, each with success/
  gateway-failure/delayed-response variants against the real socket server,
  proving response-time behavior (`pm.response.responseTime`) a respx-style
  in-process mock can't demonstrate.

---

## Docker Setup

```bash
docker compose -f docker/docker-compose.yml up -d --wait pact-broker
# Broker UI: http://localhost:9292
docker compose -f docker/docker-compose.yml down -v
```

`docker-compose.yml` runs three services: the FastAPI app, a Pact Broker
(SQLite adapter, no Postgres needed), and a test-runner. The `test-runner`
image (`docker/Dockerfile`, `test` target) carries the full dev toolchain and
runs `pytest tests/ --alluredir=reports/allure-results`; the `app` target is
a minimal image with just the app's runtime dependencies.

Provider verification is broker-aware: with `PACT_BROKER_BASE_URL` unset it
verifies straight from the local pact file (`Verifier.add_source`) — no
broker needed, and what actually gates every pull request. With that env var
set (as `contract.yml`'s Docker-based job does), it switches to
`Verifier.broker_source` + `set_publish_options`, publishing results the
broker can answer `can-i-deploy` questions against. See
[Engineering Decisions](#engineering-decisions) for why both paths exist.

**Windows note:** verify the broker's SQLite healthcheck timing on Windows
Docker Desktop before relying on it — CI runs on Linux, so local Windows
behavior can differ.

---

## CI/CD

**`unit-integration.yml`** — runs on every push, matrix Python 3.11/3.12:
unit tests, then integration + e2e tests with live-network cases excluded
(`-m "not live"`), coverage and Allure results uploaded as artifacts.

**`contract.yml`** — runs on pull requests to `main`, two jobs:
- `pact-verification` (required) — consumer pact tests generate `./pacts`,
  then provider verification runs straight against live DummyJSON with no
  broker involved, then the schema-drift suite. This is the actual merge
  gate.
- `pact-broker-flagship` — the full docker-compose + Pact Broker +
  `publish-pacts.sh` + broker-based provider verification +
  `record-deployment.sh` (records both pacticipants' deployment to the
  broker) + `can-i-deploy.sh` flow. Every broker-dependent step here is
  `continue-on-error`, so an untested infrastructure wrinkle in that flow
  can't block a merge; it demonstrates the mechanism without being the
  required check.

**`can-i-deploy.yml`** — a standalone reusable workflow (dual
`workflow_dispatch`/`workflow_call` trigger, typed `can-deploy` job output)
wrapping `scripts/can-i-deploy.sh`, so another workflow can gate a deploy job
on its output without duplicating the broker-query logic.

**`schema-validation.yml`** — on-demand (`workflow_dispatch`): runs the
schema-drift test suite, then prints a standalone breaking-changes report via
`scripts/validate-schemas.py` (informational, `continue-on-error` — the
checked-in DummyJSON v1.0.0/v1.1.0 contracts contain one deliberate breaking
change used to prove the detector works, so this step always reports it;
that's the point, not a failure).

**`nightly.yml`** — scheduled at 03:00 UTC (plus manual `workflow_dispatch`):
full suite including live-network integration tests, Allure report generated
and published to GitHub Pages.

---

## Reporting

| Tool | Purpose |
|---|---|
| allure-pytest | Test result collection (`reports/allure-results/`) |
| Allure CLI | Report generation — shows every layer (unit, integration, e2e, contract/pact, contract/schema, performance) as its own suite |
| pytest-cov | Coverage measurement (`fail_under = 80` gate) |
| pytest-benchmark | Micro-benchmark timing |
| Pact | Contract files in `./pacts/`; Broker UI via docker-compose |
| Newman | Postman collection results (`postman/`) |
| GitHub Pages | Persistent Allure hosting (nightly) |

---

## Coverage

| Layer | Tests | Notes |
|---|---|---|
| Unit | 177 | Models, services (incl. full JWT chain, social service), utils, mock-object style, real mock server — no I/O |
| Integration | 189 | Auth/users/products against DummyJSON (live + virtualized-mock pairs); GoREST lifecycle; JSONPlaceholder negative/contract; payment service against the real mock server |
| E2E | 9 | Full auth workflow + LIFO teardown proof; multi-user article/follow workflows |
| Contract (Pact) | 15 | 14 consumer interactions (incl. multi-step flows) + 1 provider verification (broker-less) |
| Contract (Schema) | 29 | OpenAPI validity + live-response conformance + drift detection + fallback-branch proofs (Petstore fixtures) |
| Performance | 4 | 2 response-time assertions + 2 pytest-benchmark micro-benchmarks |

**423 tests total.** 248 run fully offline and require no network access
(`pytest tests/ -m "not live and not gorest"`, ~45s); the remaining tests hit
live DummyJSON/JSONPlaceholder (`-m live`) or GoREST (`-m gorest`, needs
`GOREST_TOKEN` — skips cleanly, not fails, when unset).

---

## Engineering Decisions

**Provider verification doesn't need a broker to be real.** pact-python's
`Verifier.add_source()` reads a pact straight from disk and verifies it
against a real running provider — no Pact Broker required. That's the actual
merge gate here; the brokered flow (`broker_source` + `can-i-deploy`) is
layered on top for the full workflow, not a prerequisite for contract
verification to mean anything.

**A Verifier's custom header applies to every request in a run.** Live-token
injection (minting a real DummyJSON token and adding it as a static
`Authorization` header) can't be mixed with an unauthenticated interaction in
the same `verify()` call — it would wrongly authenticate the "no token"
case. Authenticated and unauthenticated interactions run as two separate
`Verifier` passes.

**Header injection doesn't cover request bodies.** The one interaction this
couldn't reach end-to-end: `/auth/refresh` needs a live refresh token *inside
its request body*, and pact-python's FFI verifier has no hook to rewrite a
request body at verify-time (only a static header). That interaction is
excluded from live provider verification and documented inline; its
consumer-side contract test still runs and passes against Pact's own mock
server.

**Resolved OpenAPI specs double-count schema changes if you diff the whole
document.** `prance`'s `ResolvingParser` inlines every `$ref` under `paths`
but also leaves the original `components.schemas` section in place — diffing
both meant every real schema change showed up twice. Fixed by excluding
`components` from the diff, since it's redundant once refs are resolved.

**`bcrypt` 4.1+ breaks passlib's backend detection.** passlib's bcrypt
backend-detection probe sends an oversized secret through a newer bcrypt
backend and gets a `ValueError` instead of the expected quiet failure. Pinned
`bcrypt==4.0.1` to match passlib's tested range.

**A `pact-python` `Pact` object's mock server can only be `.serve()`d once.**
A second `upon_receiving()`/`.serve()` call on the same `Pact` handle after a
prior `serve()` block completed raises `RuntimeError: The provider state
could not be specified.` — it doesn't support chaining multiple interactions
in one test the way the JS/Ruby Pact DSLs do. Fixed with a `pact_factory`
fixture that mints a fresh `Pact` object per chained step, all merging into
one pact file via `write_file(overwrite=False)` — used by
`tests/contract/pact/consumer/test_multi_interaction_contract.py`'s chained
login→me→refresh and browse→detail flows.

**Schema-diff classification defaults to the safer direction on an unmatched
change.** `DiffEngine`'s four classification loops (added/removed ×
dictionary/iterable) each end with an `else` branch for a DeepDiff bucket
entry that doesn't match any recognized shape (not a known field/endpoint/
enum/required-list pattern). Removals default to `BREAKING` and additions
default to `NON_BREAKING` — over-reporting an unrecognized removal is safer
than silently dropping it from the diff, and the reverse for additions.

**The pre-commit `mypy` hook is scoped to `src/`/`shared/`, not the whole
repo.** This project's own `mypy` invocation (`tox -e lint`, CI) has only
ever checked `src`/`shared` — `tests/` was never part of that contract.
Letting the hook's default file-selection expand to every `.py` file would
surface a large batch of pre-existing, unrelated type errors in test files
the very first time anyone runs it, for a scope the project never actually
committed to checking.

---

## Migration Note

`tests/integration/test_migrated_robot_cases.py` and `MIGRATION.md` document
porting a Robot Framework API suite to pytest — specifically, retiring an
anti-pattern where ordered `*** Test Cases ***` entries shared state through
a Suite Variable (one case created an entity and stashed its id for a later
case to use), which breaks under tag filtering, retries, or parallel/random
execution order. The pytest port makes every scenario self-contained:
create → act → clean up, all inside one test function.

---

## License

MIT License — see [LICENSE](LICENSE) for details.

## References

- [DummyJSON API Documentation](https://dummyjson.com/docs)
- [GoREST API Documentation](https://gorest.co.in/)
- [JSONPlaceholder Documentation](https://jsonplaceholder.typicode.com/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [pact-python Documentation](https://docs.pact.io/implementation_guides/python)
- [Pact Broker](https://docs.pact.io/pact_broker)
- [DeepDiff Documentation](https://zepworks.com/deepdiff/)
- [Allure Report](https://allurereport.org/)
- [Postman/Newman Documentation](https://learning.postman.com/docs/collections/using-newman-cli/command-line-integration-with-newman/)
- [pre-commit Documentation](https://pre-commit.com/)
