# Expense Tracker Pro (Capstone)

A full-stack web app to record, filter and summarise personal expenses.
Built with **Python (Flask)**, **SQLite** and **vanilla JavaScript**.

## Features
- Add, view, **edit in the UI** and delete expenses (full CRUD REST API)
- **Monthly category budgets** with ok / warning (80%) / over (100%) alerts
- **Title search** and **CSV export** (filter-aware, streamed, spreadsheet-formula safe)
- Filter by category and date range
- Live summary: total, per-category breakdown, per-month totals
- Server-side validation with clear error messages
- Automated unit, integration, edge-case and system tests, plus a performance benchmark

## Quick start
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python run.py                   # open http://127.0.0.1:5000  (dev only)
```

## Run tests
```bash
python -m unittest discover -s tests -v
```

## API
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/expenses?category=&start=&end=&q=&limit=&offset=` | List (filters and paging optional) |
| POST | `/api/expenses` | Create |
| GET | `/api/expenses/<id>` | Read one |
| PUT | `/api/expenses/<id>` | Update |
| DELETE | `/api/expenses/<id>` | Delete |
| GET | `/api/summary` | Totals and breakdowns |
| GET | `/api/export.csv?category=&start=&end=&q=` | CSV download |
| GET | `/api/budgets` | List budgets |
| PUT / DELETE | `/api/budgets/<category>` | Set (`{"limit":250}`) / remove a monthly limit |
| GET | `/api/budgets/status?month=YYYY-MM` | Spent, remaining, percent, state per budget |

Example body: `{"title":"Lunch","amount":12.5,"category":"Food","date":"2026-01-15"}`

## Project structure
```
app/            application package (factory, db, routes, validators, frontend)
tests/          automated tests
docs/           architecture + technical guide
run.py          entry point
```
See `docs/ARCHITECTURE.md` and `docs/TECHNICAL_GUIDE.md`.

## Testing (Task 4)
```bash
python -m unittest discover -s tests -v    # run all tests
python tests/run_all.py                    # all tests + benchmark; regenerates docs/TEST_REPORT.md
python tests/perf_benchmark.py             # benchmark only
```
| File | Type |
|------|------|
| `tests/test_unit_validators.py`, `tests/test_unit_helpers.py` | Unit |
| `tests/test_api.py` | Integration |
| `tests/test_edge_cases.py` | Edge cases / error handling |
| `tests/test_system.py` | System (real HTTP server) |
| `tests/perf_benchmark.py` | Performance |

Evidence and write-ups: `docs/TEST_REPORT.md`, `docs/ACCEPTANCE_TESTS.md`, `docs/CODE_REVIEW.md`, `docs/DEBUGGING_LOG.md`.

## Deployment & production (Task 5)
```bash
cp .env.staging.example .env.staging
scripts/deploy.sh staging v1.0.0            # build, start, smoke-test, auto-rollback on failure
cp .env.production.example .env.production
scripts/deploy.sh production v1.0.0
scripts/rollback.sh production              # manual rollback
scripts/backup.sh production                # DB backup
```
Endpoints for operations: `/health` (liveness), `/ready` (DB), `/metrics` (counters).
Docs: `docs/DEPLOYMENT.md` (full guide), `docs/RUNBOOK.md` (troubleshooting), `docs/PRODUCTION_CHECKLIST.md`,
`docs/DEPLOYMENT_LOG.md` (evidence). Files: `Dockerfile`, `docker-compose.yml`, `deploy/nginx.conf`,
`gunicorn.conf.py`, `wsgi.py`, `.github/workflows/ci-cd.yml`, `scripts/`.

## Capstone (Task 6)
| Document | Purpose |
|---|---|
| `docs/SPECIFICATION.md` | Requirements, acceptance criteria, design, scope |
| `docs/PROJECT_PLAN.md` | Plan, milestones, status |
| `docs/USER_GUIDE.md` | How to use it |
| `docs/MAINTENANCE_GUIDE.md` | How to change and extend it safely; known limitations |
| `docs/CAPSTONE_REPORT.md` | The story: results, decisions, lessons |
| `docs/ASSESSMENT.md` | Self-assessment and mentor feedback form |
| `docs/PRESENTATION_SCRIPT.md` | Talk track, live demo script, Q&A prep |
| `docs/screenshots/`, `docs/perf_capstone.json`, `docs/coverage_capstone.txt`, `docs/e2e_results.txt` | Evidence |

```bash
python -m unittest discover -s tests      # 93 tests
python tests/coverage_lite.py             # 99% line coverage, stdlib only
python tests/e2e_browser.py               # 13 browser checks (needs playwright)
python tests/perf_capstone.py             # 100k-row benchmark
```
