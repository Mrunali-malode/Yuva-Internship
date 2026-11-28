# Runbook: handling deployment & production issues

First 3 commands for any incident:
```bash
docker compose -p expense-production ps                      # is it running / healthy?
scripts/logs_summary.sh production                           # error counts + recent errors
curl -s localhost/ready; curl -s localhost/metrics           # DB ok? error counters?
```

| Symptom | Likely cause | Diagnose | Fix |
|---|---|---|---|
| Deploy script says SMOKE TEST FAILED | Bad release | `docker compose -p expense-<env> logs app` | Auto-rolled back already; fix in code, add a test, redeploy new tag |
| Container restarts in a loop | Startup crash (bad env var, unwritable volume) | `logs app` -> traceback (rehearsed: unwritable DB path -> `FileNotFoundError`) | Correct `.env.<env>`/volume permissions, or `rollback.sh` |
| `/ready` returns 503 | DB file missing/locked/corrupt, disk full | `df -h`; `logs app` for "readiness check failed" | Free disk; restore latest backup |
| Users see 500 | Code bug | Get `request_id` from the error, `grep rid=<id>` in logs for the traceback | Roll back, then fix |
| 502/504 from nginx | App down or overloaded | `docker compose ps`; nginx error log | Restart app; raise `WEB_CONCURRENCY` if CPU is free |
| 429 from nginx | Rate limit hit (20 req/s/IP) | nginx access log | Raise limit if legitimate, else ignore |
| "database is locked" in logs | Heavy concurrent writes | Count in logs | WAL + 10 s busy timeout already set; if frequent, migrate to PostgreSQL (only `db.py` changes) |
| Slow responses | Growing table, too few workers | `SLOW` log lines, `/metrics.slow` | Use `?limit=`; add index; scale workers |
| Disk filling | Logs/backups | `du -sh /var/lib/docker backups` | Log rotation is on; lower `KEEP` or move backups off-server |

## Rollback procedure (target: < 5 minutes)
1. Decide: roll back first, investigate second.
2. `scripts/rollback.sh production`
3. Confirm: `python3 scripts/smoke_test.py http://localhost --expect-version <previous>`
4. If data was damaged: `scripts/restore.sh production backups/production/<latest-good>.gz`
5. Write up the incident (what / impact / cause / fix / prevention) in `docs/DEPLOYMENT_LOG.md`.
