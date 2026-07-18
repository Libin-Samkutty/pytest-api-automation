#!/bin/bash
# Asks the Pact Broker "is this pacticipant@version safe to deploy to this
# environment?" - i.e. has a provider verified every consumer contract at
# this version. `can-i-deploy` is a separate CLI (pact-broker-cli / the Ruby
# pact_broker-client gem), not a pact-python API call.
set -e

BROKER_URL="${PACT_BROKER_BASE_URL:-http://localhost:9292}"
PACTICIPANT="${PACTICIPANT:-HealthSaaSApp}"
VERSION="${APP_VERSION:-$(git rev-parse --short HEAD 2>/dev/null || echo 'local')}"
ENVIRONMENT="${DEPLOY_ENVIRONMENT:-production}"

usage() {
  echo "Usage: $0 [-p pacticipant] [-v version] [-e environment] [-u broker_url]"
}

while getopts "p:v:e:u:h" opt; do
  case "$opt" in
    p) PACTICIPANT="$OPTARG" ;;
    v) VERSION="$OPTARG" ;;
    e) ENVIRONMENT="$OPTARG" ;;
    u) BROKER_URL="$OPTARG" ;;
    h) usage; exit 0 ;;
    *) usage >&2; exit 1 ;;
  esac
done

echo "can-i-deploy: ${PACTICIPANT}@${VERSION} -> ${ENVIRONMENT} (broker: ${BROKER_URL})"

ARGS=(--pacticipant "$PACTICIPANT" --version "$VERSION" --to-environment "$ENVIRONMENT" --broker-base-url "$BROKER_URL")
if [ -n "${PACT_BROKER_TOKEN:-}" ]; then
  ARGS+=(--broker-token "$PACT_BROKER_TOKEN")
fi

fail() {
  echo "can-i-deploy FAILED - consumer contract not verified by provider"
  exit 1
}

if command -v pact-broker >/dev/null 2>&1; then
  pact-broker can-i-deploy "${ARGS[@]}" || fail
else
  echo "pact-broker CLI not found locally - falling back to npx @pact-foundation/pact-cli" >&2
  npx -y @pact-foundation/pact-cli can-i-deploy "${ARGS[@]}" || fail
fi

echo "can-i-deploy PASSED - safe to deploy"
