# Deployment Log

## Rehearsal (performed during development)
**Scope & honesty note:** the build environment had no Docker, no internet and no cloud account, so the
full pipeline could not be run against real servers. Instead the *same application code, the same
`scripts/smoke_test.py` and the same environment-variable configuration* were run as two separate
server processes (staging on :8081, production on :8082) to rehearse the whole life cycle.
Raw output: `docs/deployment_rehearsal_output.txt`. Docker/nginx/CI files were syntax-checked but not executed.

| # | Step | Result |
|---|---|---|
| 1 | Staging deploy `v1.0.0` + smoke test | 10/10 checks passed |
| 2 | Staging soak: 200 requests | 208 requests counted, 0 x 5xx, 2 x 4xx (expected: validation + 404 probe), 0 slow |
| 3 | Production deploy `v1.0.0` + smoke test | 10/10 checks passed, `env=production` |
| 4 | Deploy broken release `v1.1.0` (unwritable DB path) | Process crashed at startup with `FileNotFoundError`; smoke test reported `FAIL (unreachable)`, exit code 1 -> would trigger rollback |
| 5 | Roll back to `v1.0.0` | 10/10 checks passed, version `v1.0.0` confirmed |
| 6 | Read logs | Request lines with latency + request id; 0 ERROR/WARNING lines on staging; 4xx lines locatable by grep |

### Issues found and fixed during the rehearsal
1. **Smoke test crashed parsing the HTML home page as JSON** -> parse JSON only when `Content-Type` is JSON.
2. **Smoke test printed a traceback when the server was down** (the failed-release case) -> now a clean FAIL with exit code 1, so the deploy script can act on it.
Both were found only because the failure path was actually exercised.

## Real deployments (fill in as you perform them)
| Date (UTC) | Env | Version | Deployed by | Smoke test | Result / notes |
|---|---|---|---|---|---|
| | staging | | | | |
| | production | | | | |

## Incidents
| Date | Impact | Root cause | Fix | Prevention |
|---|---|---|---|---|
| | | | | |
