#!/bin/bash
# Tells the Pact Broker "this pacticipant@version is now deployed to this
# environment" - the prerequisite fact `can-i-deploy`'s
# `deployedOrReleased`/environment semantics need in order to mean anything;
# without at least one recorded deployment, `can-i-deploy --to-environment`
# has nothing to compare against.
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

echo "record-deployment: ${PACTICIPANT}@${VERSION} -> ${ENVIRONMENT} (broker: ${BROKER_URL})"

ARGS=(--pacticipant "$PACTICIPANT" --version "$VERSION" --environment "$ENVIRONMENT" --broker-base-url "$BROKER_URL")
if [ -n "${PACT_BROKER_TOKEN:-}" ]; then
  ARGS+=(--broker-token "$PACT_BROKER_TOKEN")
fi

if command -v pact-broker >/dev/null 2>&1; then
  pact-broker record-deployment "${ARGS[@]}"
else
  echo "pact-broker CLI not found locally - falling back to npx @pact-foundation/pact-cli" >&2
  npx -y @pact-foundation/pact-cli record-deployment "${ARGS[@]}"
fi

echo "Deployment recorded."
