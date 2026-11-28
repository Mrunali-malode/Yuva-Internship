# Deployment Guide (Task 5)

## 1. Architecture

```
Internet --> nginx (:80/:443, rate limit, TLS) --> gunicorn (2 workers x 2 threads) --> Flask app --> SQLite (WAL) on a Docker volume
                                                         \--> logs: stdout (docker) + rotating /logs/app.log
```
Two **identical** environments are created from the same image and compose file; only the
`.env.<name>` file differs (`APP_ENV`, port, log level). That is what makes staging a true replica.

| | Staging | Production |
|---|---|---|
| Compose project | `expense-staging` | `expense-production` |
| Env file | `.env.staging` | `.env.production` |
| Trigger | every merge to `main` (automatic) | version tag `vX.Y.Z` + manual approval |
| Log level | DEBUG | INFO |
| Data | test data only | real data, daily backups |

## 2. Preparation (what was changed in the code)

| Area | Change | File |
|---|---|---|
| Dependencies | Pinned `Flask==3.1.3`, added `gunicorn==23.0.0` | `requirements.txt` |
| Server | Debug-mode dev server replaced by gunicorn; debug is **forced off** in production | `wsgi.py`, `gunicorn.conf.py`, `run.py` |
| Config | All settings come from environment variables; no secrets in code | `app/config.py` |
| Security | Security headers (CSP, nosniff, X-Frame-Options, optional HSTS), 64 KB body limit, nginx rate limit, non-root read-only container, no stack traces in 500 responses | `app/__init__.py`, `Dockerfile`, `deploy/nginx.conf` |
| Performance | SQLite WAL mode + busy timeout (concurrent readers during writes), worker recycling | `app/db.py`, `gunicorn.conf.py` |
| Observability | `/health`, `/ready`, `/metrics`, per-request log line with request id + latency, slow-request warnings, rotating log file | `app/__init__.py` |
| Packaging | Multi-stage Dockerfile, healthcheck, `.dockerignore` | `Dockerfile` |
| Tests | 13 new production tests (68 total, all passing) | `tests/test_production.py` |

## 3. One-time server setup (production and staging)

Any Linux VM with Docker (e.g. a small Ubuntu 24.04 VPS on AWS Lightsail / DigitalOcean / Hetzner).

```bash
# as root on a fresh Ubuntu server
adduser deploy && usermod -aG docker deploy
ufw allow OpenSSH && ufw allow 80 && ufw allow 443 && ufw enable      # firewall: only SSH/HTTP/HTTPS
apt install -y docker.io docker-compose-v2 git unattended-upgrades    # auto security patches
# as deploy
git clone <your-repo-url> /opt/expense_tracker && cd /opt/expense_tracker
cp .env.production.example .env.production      # (use .env.staging.example on the staging box)
```
Hardening: disable SSH password login (`PasswordAuthentication no`), use key-only auth.
HTTPS: point a domain at the server, obtain a certificate with certbot (or terminate TLS at the
cloud load balancer), add the 443 server block noted at the bottom of `deploy/nginx.conf`, then set `HSTS=true`.

## 4. Deployment pipeline (`.github/workflows/ci-cd.yml`)

```
push/PR -> test (68 tests + pip-audit) -> build image + container smoke test -> deploy STAGING (auto)
tag vX.Y.Z -> same checks -> [manual approval] -> deploy PRODUCTION (auto-rollback on failure)
```
GitHub setup: create environments `staging` and `production` (add *Required reviewers* to production);
add secrets `STAGING_HOST`, `PROD_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY` and variables `STAGING_URL`, `PROD_URL`.

## 5. Deploy to staging (manual path, same thing the pipeline runs)

```bash
cd /opt/expense_tracker
scripts/deploy.sh staging v1.0.0
```
`deploy.sh` does: back up DB -> build image tagged with the version -> `up -d` -> run `scripts/smoke_test.py`
(health, readiness, correct version, page, headers, create/read/delete, validation, summary, budgets, CSV export) ->
**on failure automatically re-deploys the previous version**.

## 6. Final testing in staging (gate before production)

Tick every item in `docs/PRODUCTION_CHECKLIST.md` section B, in particular:
smoke test passes; manual UI walk-through (add / filter / delete / summary); restart the container
(`docker compose -p expense-staging restart app`) and confirm data persists; run a backup + restore;
fire ~200 requests and confirm `/metrics` shows 0 5xx and 0 slow requests; confirm logs are readable.

## 7. Deploy to production

```bash
git tag v1.0.0 && git push origin v1.0.0      # pipeline runs, waits for approval, deploys
# or manually on the server:
scripts/deploy.sh production v1.0.0
python3 scripts/smoke_test.py https://your-domain
```

## 8. Monitoring

| What | How |
|---|---|
| Is it up? | External uptime monitor (UptimeRobot / Better Stack, free tier) on `GET /health`, alert by email/SMS |
| Is the DB OK? | Same monitor on `GET /ready` (503 = problem) |
| Error/latency trends | `GET /metrics` (internal only): `errors_5xx`, `errors_4xx`, `slow`, `requests`, `uptime_seconds` |
| Logs | `docker compose -p expense-production logs -f app`, `scripts/logs_summary.sh production`, `/logs/app.log` (rotated 5 x 5 MB) |
| Host | `docker stats`, `df -h` (disk), `docker compose ps` (health status) |

Log line format: `time LEVEL [app] METHOD /path STATUS latency rid=<request id> ip=<client>`.
The `rid` also appears in the `X-Request-ID` response header and in 500 responses, so a user-reported
error can be traced to its exact log lines: `grep rid=<id> /logs/app.log`.

Alert thresholds: any 5xx > 0 in 5 min -> investigate; `/ready` failing 2 checks in a row -> page;
disk > 80% -> clean up/expand; `slow` growing -> look at DB size / worker count.

## 9. Backups

`scripts/backup.sh production` uses SQLite's online-backup API (safe while running), gzips, keeps 14.
Schedule: `0 2 * * * cd /opt/expense_tracker && scripts/backup.sh production`. Copy `backups/` off-server
(e.g. `rclone` to cloud storage). Restore: `scripts/restore.sh production backups/production/<file>.gz`.
A backup that has never been restored is not a backup - the restore is tested in staging (checklist B).

## 10. Rollback

* **Automatic:** `deploy.sh` rolls back itself if the post-deploy smoke test fails.
* **Manual:** `scripts/rollback.sh production` (redeploys `.deploy/production.previous`).
* **Data problem:** `scripts/restore.sh production <backup>`.
* Schema changes must be backward compatible (add columns/indexes, don't drop) so that an older image can
  run against the newer database.

See `docs/RUNBOOK.md` for troubleshooting.
