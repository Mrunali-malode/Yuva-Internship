#!/usr/bin/env bash
# Quick log triage. Usage: scripts/logs_summary.sh <env> [lines=2000]
set -euo pipefail
ENV_NAME="${1:?env}"; N="${2:-2000}"
L=$(docker compose -p "expense-$ENV_NAME" logs --no-color --tail "$N" app 2>&1)
echo "== last $N log lines for $ENV_NAME =="
echo "requests:  $(grep -c ' rid=' <<<"$L" || true)"
echo "5xx:       $(grep -cE ' (5[0-9][0-9]) [0-9.]+ms' <<<"$L" || true)"
echo "4xx:       $(grep -cE ' (4[0-9][0-9]) [0-9.]+ms' <<<"$L" || true)"
echo "slow:      $(grep -c 'SLOW' <<<"$L" || true)"
echo "== recent errors =="; grep -E 'ERROR|Traceback| 5[0-9][0-9] ' <<<"$L" | tail -10 || true
echo "== top paths =="; grep -oE '(GET|POST|PUT|DELETE) [^ ]+' <<<"$L" | sort | uniq -c | sort -rn | head -5
