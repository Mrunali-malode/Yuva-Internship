# Maintenance and Extension Guide

## 1. Daily development loop
```bash
python -m unittest discover -s tests          # 93 tests, ~3 s
python tests/coverage_lite.py                 # line coverage, no extra packages
python tests/e2e_browser.py                   # UI test; needs: pip install playwright && playwright install chromium
python tests/run_all.py                       # regenerates docs/TEST_REPORT.md + benchmark evidence
python tests/perf_capstone.py                 # 100k-row timings for the capstone queries
```
Rule used throughout: **write the failing test first, then the fix**. Every bug in `docs/DEBUGGING_LOG.md` has a regression test.

## 2. Code map
| Change type | Where | Notes |
|---|---|---|
| New input rule | `app/validators.py` | pure function + unit test |
| New endpoint | `app/routes.py` | keep thin; reuse `_filters()` for anything list-like |
| New table/index | `SCHEMA` in `app/db.py` | `IF NOT EXISTS` only; add a migration test like `MigrationTests` |
| New category | `CATEGORIES` in `validators.py` | UI and budgets pick it up automatically |
| Budget warning level | `WARN_AT` in `routes.py` | boundary tests exist; update them |
| UI | `app/templates/index.html`, `app/static/app.js` | **never use innerHTML**; a test enforces it |
| Config | `app/config.py` + `.env.*` | env vars only, no secrets in code |

## 3. Safe-change checklist
1. Schema changes must be backward compatible (add, don't drop/rename) so rollback works.
2. Add tests: happy path, boundary, invalid input, security angle.
3. `python -m unittest discover -s tests` green; `coverage_lite` has no new uncovered lines.
4. Update `docs/` (API table in README, spec criteria).
5. Merge to `main` -> staging deploys automatically -> check -> tag `vX.Y.Z` for production.

## 4. Extension designs (not built, by design)
| Feature | Approach | Impact |
|---|---|---|
| Multiple users | `users` table, password hashes (`werkzeug.security`), session cookie, `user_id` FK on `expenses` and `budgets` (budget PK becomes `(user_id, category)`); every query adds `AND user_id = ?`; CSRF token for cookie auth | Biggest change; do before any public launch |
| PostgreSQL | Replace `sqlite3` with `psycopg`; `?` -> `%s`; keep `db.py` as the only DB module; use a migration tool (Alembic) | Needed for >1 server or heavy writes |
| Recurring expenses | `recurring(id, title, amount, category, day_of_month)` + daily job that inserts rows | New table + scheduler |
| Multi-currency | `currency` column + stored FX rate at entry time | Never recompute history with today's rate |
| Edit budgets per month | Add `month` to the budgets key, fall back to the default limit | Small |

## 5. Known limitations
- No authentication (single-user tool).
- Title search is a `LIKE '%x%'` scan: ~115 ms at 100k rows unpaged, <1 ms when paged (`limit=50`). Switch to SQLite FTS5 if the table grows past ~500k rows.
- On very narrow phones the budget rows show a stray "—" line for categories without a limit (cosmetic).
- Rate limiting exists only at nginx, not in Flask.
- SQLite limits horizontal scaling to a single app host.

## 6. Operations
Deployment, monitoring, backups, rollback: `docs/DEPLOYMENT.md`, `docs/RUNBOOK.md`, `docs/PRODUCTION_CHECKLIST.md`.
