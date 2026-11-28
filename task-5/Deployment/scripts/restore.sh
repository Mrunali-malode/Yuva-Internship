#!/usr/bin/env bash
# Restore a backup. Usage: scripts/restore.sh <env> <backup.sqlite.gz>
set -euo pipefail
ENV_NAME="${1:?env}"; FILE="${2:?backup file}"
P="expense-$ENV_NAME"
read -rp "This REPLACES the $ENV_NAME database with $FILE. Type 'yes': " ok; [ "$ok" = yes ]
scripts/backup.sh "$ENV_NAME" || true                  # safety copy of current state
gunzip -c "$FILE" > /tmp/restore.sqlite
docker compose -p "$P" stop app
docker compose -p "$P" cp /tmp/restore.sqlite app:/data/expenses.sqlite
docker compose -p "$P" start app
echo "restored. run: python scripts/smoke_test.py http://localhost:<port>"
