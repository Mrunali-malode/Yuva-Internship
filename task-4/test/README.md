# Expense Tracker

A full-stack web app to record, filter and summarise personal expenses.
Built with **Python (Flask)**, **SQLite** and **vanilla JavaScript**.

## Features
- Add, view, edit and delete expenses (full CRUD REST API)
- Filter by category and date range
- Live summary: total, per-category breakdown, per-month totals
- Server-side validation with clear error messages
- Automated unit, integration, edge-case and system tests, plus a performance benchmark

## Quick start
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python run.py                   # open http://127.0.0.1:5000
```

## Run tests
```bash
python -m unittest discover -s tests -v
```

## API
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/expenses?category=&start=&end=&limit=&offset=` | List (filters and paging optional) |
| POST | `/api/expenses` | Create |
| GET | `/api/expenses/<id>` | Read one |
| PUT | `/api/expenses/<id>` | Update |
| DELETE | `/api/expenses/<id>` | Delete |
| GET | `/api/summary` | Totals and breakdowns |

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
