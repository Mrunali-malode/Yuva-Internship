#!/usr/bin/env bash
# Manual rollback to the previously deployed version. Usage: scripts/rollback.sh <env>
set -euo pipefail
ENV_NAME="${1:?env}"; cd "$(dirname "$0")/.."
PREV=$(cat ".deploy/$ENV_NAME.previous" 2>/dev/null) || { echo "no previous version recorded"; exit 1; }
echo "rolling $ENV_NAME back to $PREV"
scripts/deploy.sh "$ENV_NAME" "$PREV"
