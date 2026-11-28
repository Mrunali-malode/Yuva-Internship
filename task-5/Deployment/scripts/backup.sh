#!/usr/bin/env bash
# Consistent online backup of the SQLite DB (safe while the app is running).
# Usage: scripts/backup.sh <env>       e.g. scripts/backup.sh production
# Cron (daily 02:00):  0 2 * * * cd /opt/expense_tracker && scripts/backup.sh production
set -euo pipefail
ENV_NAME="${1:?usage: backup.sh <staging|production>}"
KEEP="${KEEP:-14}"
DIR="backups/$ENV_NAME"; mkdir -p "$DIR"
STAMP=$(date +%Y%m%d-%H%M%S)
OUT="$DIR/expenses-$STAMP.sqlite"
# sqlite3 .backup inside the container uses SQLite's online-backup API (no torn copies)
docker compose -p "expense-$ENV_NAME" exec -T app python - <<PY
import sqlite3
src = sqlite3.connect("/data/expenses.sqlite"); dst = sqlite3.connect("/tmp/backup.sqlite")
src.backup(dst); dst.close(); src.close()
PY
docker compose -p "expense-$ENV_NAME" cp app:/tmp/backup.sqlite "$OUT"
gzip -f "$OUT"
echo "backup written: $OUT.gz"
ls -1t "$DIR"/*.gz | tail -n +$((KEEP+1)) | xargs -r rm --      # retention
