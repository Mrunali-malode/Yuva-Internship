#!/usr/bin/env bash
# Deploy a version to an environment, with automatic rollback if the smoke test fails.
# Usage: scripts/deploy.sh <staging|production> <image-tag>      e.g. scripts/deploy.sh staging v1.0.0
set -euo pipefail
ENV_NAME="${1:?usage: deploy.sh <staging|production> <tag>}"
TAG="${2:?image tag required}"
cd "$(dirname "$0")/.."
ENV_FILE=".env.$ENV_NAME"; [ -f "$ENV_FILE" ] || { echo "missing $ENV_FILE (copy ${ENV_FILE}.example)"; exit 1; }
PORT=$(grep -E '^HTTP_PORT=' "$ENV_FILE" | cut -d= -f2 | cut -d' ' -f1); PORT="${PORT:-8080}"
P="expense-$ENV_NAME"; STATE=".deploy"; mkdir -p "$STATE"
log() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$STATE/$ENV_NAME.log"; }
compose() { ENV_FILE="$ENV_FILE" IMAGE_TAG="$1" docker compose -p "$P" --env-file "$ENV_FILE" "${@:2}"; }

PREV=$(cat "$STATE/$ENV_NAME.current" 2>/dev/null || true)
log "deploy $ENV_NAME: ${PREV:-none} -> $TAG"

if [ -n "$PREV" ]; then scripts/backup.sh "$ENV_NAME"; else log "first deployment, skipping backup"; fi
compose "$TAG" build
compose "$TAG" up -d --remove-orphans

if python3 scripts/smoke_test.py "http://localhost:$PORT" --expect-version "$TAG"; then
  [ -n "$PREV" ] && echo "$PREV" > "$STATE/$ENV_NAME.previous"
  echo "$TAG" > "$STATE/$ENV_NAME.current"
  log "SUCCESS $ENV_NAME is running $TAG"
else
  log "SMOKE TEST FAILED for $TAG"
  if [ -n "$PREV" ]; then
    log "rolling back to $PREV"
    compose "$PREV" up -d --remove-orphans
    python3 scripts/smoke_test.py "http://localhost:$PORT" --expect-version "$PREV" && log "ROLLBACK OK ($PREV)" || log "ROLLBACK ALSO FAILED - escalate (docs/RUNBOOK.md)"
  else
    log "no previous version to roll back to"
  fi
  exit 1
fi
