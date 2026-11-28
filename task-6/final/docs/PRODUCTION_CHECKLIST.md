# Production Readiness Checklist

Status legend: [x] done and verified in this repo, [ ] to be done on the real servers (needs your accounts/servers).

## A. Preparation
- [x] All 68 automated tests pass (`python -m unittest discover -s tests`)
- [x] Dependencies pinned and documented (`requirements.txt`)
- [x] No secrets in code; configuration via environment variables
- [x] Debug mode off in production (`run.py` refuses; gunicorn used)
- [x] Security headers, request-size limit, parameterised SQL, XSS-safe frontend, non-root container
- [x] Health/readiness/metrics endpoints; structured request logging with request ids
- [x] Docker image, compose file, nginx reverse proxy
- [x] Deployment, rollback, backup, restore, smoke-test scripts; CI/CD workflow
- [ ] `pip-audit` clean in CI

## B. Staging gate (all must be ticked before production)
- [ ] `deploy.sh staging <tag>` succeeds; smoke test passes
- [ ] Manual UI walk-through: add, filter, delete, summary correct
- [ ] Restart container -> data still present (volume persistence)
- [ ] Backup taken, restored into staging, data verified
- [ ] ~200 requests: `/metrics` shows 0 x 5xx, 0 slow
- [ ] Deliberately broken deploy rolls back automatically
- [ ] Logs readable; request id traceable
- [ ] Same image tag that passed here is the one promoted to production

## C. Production go-live
- [ ] Server firewalled (22/80/443 only), SSH key-only, auto security updates
- [ ] Domain + HTTPS working; `HSTS=true`
- [ ] `.env.production` present on the server (not in git)
- [ ] `git tag vX.Y.Z` -> approve in GitHub -> deploy succeeds
- [ ] `python3 scripts/smoke_test.py https://<domain>` passes
- [ ] Daily backup cron installed and first backup verified; copy off-server
- [ ] External uptime monitor on `/health` and `/ready` with alert contact
- [ ] Previous-version rollback tested once

## D. First 24 hours
- [ ] Check `scripts/logs_summary.sh production` after 1 h, 6 h, 24 h
- [ ] `/metrics`: 5xx = 0, slow ~ 0
