#!/bin/bash
# Publishes generated pact files to the Pact Broker, tagged with the current
# branch and keyed by git SHA - so `can-i-deploy` can later ask "has this
# exact version been verified?"
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

BROKER_URL="${PACT_BROKER_BASE_URL:-http://localhost:9292}"
PACTICIPANT="${PACTICIPANT:-HealthSaaSApp}"
VERSION="${GIT_COMMIT:-$(git rev-parse --short HEAD 2>/dev/null || echo 'local')}"
BRANCH="${GIT_BRANCH:-$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo 'master')}"
PACT_DIR="${PACT_DIR:-${REPO_ROOT}/pacts}"

echo "Publishing pacts from ${PACT_DIR} for ${PACTICIPANT}@${VERSION} (branch ${BRANCH}) to ${BROKER_URL}"

if [ ! -d "$PACT_DIR" ] || [ -z "$(ls -A "$PACT_DIR" 2>/dev/null)" ]; then
  echo "No pact files found at ${PACT_DIR} - run 'pytest tests/contract/pact/consumer/' first" >&2
  exit 1
fi

if command -v pact-broker >/dev/null 2>&1; then
  pact-broker publish "$PACT_DIR" \
    --consumer-app-version "$VERSION" \
    --branch "$BRANCH" \
    --broker-base-url "$BROKER_URL" \
    --tag "$BRANCH"
else
  echo "pact-broker CLI not found locally - falling back to npx @pact-foundation/pact-cli" >&2
  npx -y @pact-foundation/pact-cli publish "$PACT_DIR" \
    --consumer-app-version "$VERSION" \
    --branch "$BRANCH" \
    --broker-base-url "$BROKER_URL" \
    --tag "$BRANCH"
fi

echo "Pacts published."
