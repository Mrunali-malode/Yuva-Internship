# Test Report: Expense Tracker

- **Date:** 2026-11-28 09:57
- **Environment:** Python 3.12.3, Flask 3.1.3, SQLite 3.45.1, Linux
- **Command:** `python tests/run_all.py`
- **Run time:** 2.38 s

## 1. Summary: ALL TESTS PASSED (93/93)

| Test type | Scope | Total | Passed | Failed |
|---|---|---|---|---|
| Unit | Validators and helpers in isolation | 17 | 17 | 0 |
| Integration | Route + validator + database together | 13 | 13 | 0 |
| Edge case | Unusual input, errors, boundaries, security | 21 | 21 | 0 |
| System | Real HTTP server, full user journeys | 4 | 4 | 0 |
| Production readiness | Health, headers, logging, error handling, config | 15 | 15 | 0 |
| Capstone features | Budgets, CSV export, search, UI wiring, DB migration | 23 | 23 | 0 |

Initial run of the new tests against the unchanged Task 3 code: **51 run, 46 passed, 5 failed** (log: `docs/test_results_before_fixes.txt`). Those 5 failures exposed 3 bugs and 1 missing feature, all fixed (section 3). Final log: `docs/test_results.txt`.

## 2. Test strategy

- **Unit:** pure functions tested with no Flask or database; fast and precise.
- **Integration:** Flask test client against a throw-away SQLite file; checks modules cooperate.
- **Edge case:** boundaries, hostile input (SQL/HTML), malformed JSON, corrupted DB file.
- **System:** a real werkzeug server on a random port driven with `urllib`, including 25 concurrent writers and a restart-persistence check.
- **User acceptance:** scenarios in `docs/ACCEPTANCE_TESTS.md` (manual browser column to be filled in by you).
- Every test uses its own temporary database, so tests are independent and can run in any order.

## 3. Defects found and fixed

| ID | Found by | Problem | Root cause | Fix |
|---|---|---|---|---|
| BUG-01 | Edge test: tiny amount | `amount: 0.001` returned **HTTP 500** (`IntegrityError: CHECK constraint failed`) | Value passed `> 0` check but rounded to `0.00` before insert | Validate again after rounding; clear 400 message |
| BUG-02 | Edge test: ISO week date | `date: "2026-W03-1"` was accepted and stored in a non-`YYYY-MM-DD` form, breaking date sorting and month grouping | `date.fromisoformat` accepts several ISO forms on Python 3.11+ | New `is_iso_date()` with strict regex + calendar check |
| BUG-03 | Edge test: filter dates | `?start=garbage` silently returned `200 []` | Filter values were never validated | Validate `start`/`end`; return 400 |
| ENH-04 | Task 3 known limitation | Listing returned every row (slow at 100k) | No paging | Added `?limit=` (1-1000) and `?offset=` with validation |

Full debugging walk-through: `docs/DEBUGGING_LOG.md`.

## 4. Test case register

| ID | Type | Description | Result |
|---|---|---|---|
| TC-01 | Unit | 0.01 and 0.0149 are accepted and stored as 0.01 | PASS |
| TC-02 | Unit | 0.001 and 0.004 round to 0.00 and are rejected with an amount error | PASS |
| TC-03 | Unit | is_iso_date accepts normal and leap-day dates | PASS |
| TC-04 | Unit | is_iso_date rejects week dates, compact dates, whitespace, wrong types | PASS |
| TC-05 | Unit | Several invalid fields produce several errors in one response | PASS |
| TC-06 | Unit | Amount is rounded to 2 decimal places | PASS |
| TC-07 | Unit | Zero, negative, string, bool, None, NaN and infinity amounts are rejected | PASS |
| TC-08 | Unit | Amount equal to the maximum is valid, above it is rejected | PASS |
| TC-09 | Unit | Every listed category is valid; unknown or wrong-case ones are rejected | PASS |
| TC-10 | Unit | Only real YYYY-MM-DD calendar dates are accepted | PASS |
| TC-11 | Unit | Unknown fields (e.g. id, is_admin) never reach the clean output | PASS |
| TC-12 | Unit | Integer amounts are accepted and stored as float | PASS |
| TC-13 | Unit | Missing, None, blank and non-string titles are rejected | PASS |
| TC-14 | Unit | None, lists and strings are rejected with a body error | PASS |
| TC-15 | Unit | Title whitespace is trimmed | PASS |
| TC-16 | Unit | Title of exactly 100 chars is valid, 101 is rejected | PASS |
| TC-17 | Unit | Valid input returns cleaned data and no errors | PASS |
| TC-18 | Integration | Create and get | PASS |
| TC-19 | Integration | Delete | PASS |
| TC-20 | Integration | Empty summary | PASS |
| TC-21 | Integration | Filter by category and date | PASS |
| TC-22 | Integration | Homepage loads | PASS |
| TC-23 | Integration | Json array body | PASS |
| TC-24 | Integration | Non json body | PASS |
| TC-25 | Integration | Not found | PASS |
| TC-26 | Integration | Sql injection is inert | PASS |
| TC-27 | Integration | Summary | PASS |
| TC-28 | Integration | Title is trimmed and amount rounded | PASS |
| TC-29 | Integration | Update | PASS |
| TC-30 | Integration | Validation errors | PASS |
| TC-31 | Edge case | ISO week dates like 2026-W03-1 are not YYYY-MM-DD and must be rejected | PASS |
| TC-32 | Edge case | Starting the app on a corrupted DB file raises a clear sqlite error | PASS |
| TC-33 | Edge case | Deleting the same expense twice gives 204 then 404 | PASS |
| TC-34 | Edge case | Two identical expenses are both stored (real life: two coffees) | PASS |
| TC-35 | Edge case | <script> and SQL fragments in the title are stored as plain text | PASS |
| TC-36 | Edge case | Garbage in ?start= or ?end= gives 400 instead of silently returning nothing | PASS |
| TC-37 | Edge case | 500 records can be created and listed in order (newest date first) | PASS |
| TC-38 | Edge case | 29 Feb is valid in a leap year (2024) and invalid otherwise (2026) | PASS |
| TC-39 | Edge case | Broken JSON gives 400, not 500 | PASS |
| TC-40 | Edge case | Raw JSON containing NaN / Infinity is rejected | PASS |
| TC-41 | Edge case | /api/expenses/abc and /api/expenses/-1 return a JSON 404 | PASS |
| TC-42 | Edge case | limit=0, limit=1001, limit=abc, offset=-1 all give 400 | PASS |
| TC-43 | Edge case | ?limit and ?offset page through results | PASS |
| TC-44 | Edge case | Amount 0.01 is the smallest accepted value | PASS |
| TC-45 | Edge case | Filter with start later than end returns an empty list | PASS |
| TC-46 | Edge case | Summing 0.1 ten times gives 1.0, not 0.9999999 | PASS |
| TC-47 | Edge case | Amount 0.001 (rounds to 0.00) must give a 400, never a server error | PASS |
| TC-48 | Edge case | Unicode, emoji and RTL text round-trip unchanged | PASS |
| TC-49 | Edge case | A DB path inside a missing read-only location raises instead of hanging | PASS |
| TC-50 | Edge case | A rejected PUT leaves the stored record unchanged | PASS |
| TC-51 | Edge case | PATCH on the collection returns a JSON 405 | PASS |
| TC-52 | System | 25 simultaneous POSTs all succeed and none are lost | PASS |
| TC-53 | System | Data written before an app restart is still there afterwards | PASS |
| TC-54 | System | Bad input, unknown id and wrong method return the documented JSON errors | PASS |
| TC-55 | System | Open site, add 3 expenses, filter, check summary, edit one, delete one | PASS |
| TC-56 | Production readiness | Database path from env | PASS |
| TC-57 | Production readiness | Health is cheap and ok | PASS |
| TC-58 | Production readiness | Hsts when enabled | PASS |
| TC-59 | Production readiness | Log file is written and rotating | PASS |
| TC-60 | Production readiness | Metrics count requests and errors | PASS |
| TC-61 | Production readiness | Oversized body rejected | PASS |
| TC-62 | Production readiness | Proxy headers trusted only when enabled | PASS |
| TC-63 | Production readiness | Ready 503 when db unavailable | PASS |
| TC-64 | Production readiness | Ready reports env and version | PASS |
| TC-65 | Production readiness | Request id generated and echoed | PASS |
| TC-66 | Production readiness | Requests are logged but health is not | PASS |
| TC-67 | Production readiness | Security headers | PASS |
| TC-68 | Production readiness | Slow requests flagged | PASS |
| TC-69 | Production readiness | Unhandled exception returns json 500 without traceback | PASS |
| TC-70 | Production readiness | Wal mode enabled | PASS |
| TC-71 | Capstone features | Budget without spending and unbudgeted categories | PASS |
| TC-72 | Capstone features | Default month is current | PASS |
| TC-73 | Capstone features | Exactly at limit is warning not over | PASS |
| TC-74 | Capstone features | Invalid month rejected | PASS |
| TC-75 | Capstone features | Month boundaries and other months excluded | PASS |
| TC-76 | Capstone features | Rejects bad limits and categories | PASS |
| TC-77 | Capstone features | Set list replace delete | PASS |
| TC-78 | Capstone features | State thresholds | PASS |
| TC-79 | Capstone features | Status tracks edits and deletes | PASS |
| TC-80 | Capstone features | Empty export is just header | PASS |
| TC-81 | Capstone features | Filters apply and match list endpoint | PASS |
| TC-82 | Capstone features | Formula injection neutralised | PASS |
| TC-83 | Capstone features | Headers and content | PASS |
| TC-84 | Capstone features | Helpers | PASS |
| TC-85 | Capstone features | Export crosses chunk boundary without losing rows | PASS |
| TC-86 | Capstone features | Existing v1 database upgrades in place | PASS |
| TC-87 | Capstone features | Blank query ignored | PASS |
| TC-88 | Capstone features | Case insensitive substring | PASS |
| TC-89 | Capstone features | Combines with other filters and limits length | PASS |
| TC-90 | Capstone features | Sql injection attempt is harmless | PASS |
| TC-91 | Capstone features | Wildcards are literal | PASS |
| TC-92 | Capstone features | Js never uses innerhtml | PASS |
| TC-93 | Capstone features | Page has new controls | PASS |

## 5. Performance results

Median of repeated runs on synthetic data (fixed random seed). Times in milliseconds; lower is better.

### 10,000 rows: database queries

| Query | With indexes | Without indexes | Speed-up |
|---|---|---|---|
| Filter by category | 1.82 ms | 1.85 ms | 1.0x |
| Filter by 1-month date range | 0.24 ms | 0.66 ms | 2.8x |
| Summary by category | 0.5 ms | 0.49 ms | 1.0x |
| Summary by month | 1.87 ms | 1.85 ms | 1.0x |

### 10,000 rows: API endpoints (in-process test client)

| Endpoint | Median time |
|---|---|
| `GET /api/expenses (all rows, no paging)` | 29.9 ms |
| `GET /api/expenses?limit=50` | 0.97 ms |
| `GET /api/expenses?category=Food&limit=50` | 1.01 ms |
| `GET /api/summary` | 3.77 ms |

### 100,000 rows: database queries

| Query | With indexes | Without indexes | Speed-up |
|---|---|---|---|
| Filter by category | 25.56 ms | 27.69 ms | 1.1x |
| Filter by 1-month date range | 4.49 ms | 7.99 ms | 1.8x |
| Summary by category | 5.73 ms | 5.48 ms | 1.0x |
| Summary by month | 33.25 ms | 21.89 ms | 0.7x |

### 100,000 rows: API endpoints (in-process test client)

| Endpoint | Median time |
|---|---|
| `GET /api/expenses (all rows, no paging)` | 408.14 ms |
| `GET /api/expenses?limit=50` | 0.84 ms |
| `GET /api/expenses?category=Food&limit=50` | 0.92 ms |
| `GET /api/summary` | 32.17 ms |

**Reading the numbers:**
- The date index gives roughly a 2x speed-up on a 1-month range query, because it is selective.
- The category index gives almost no gain: with only 7 distinct categories each filter matches a large share of rows. It is kept because it is cheap, but it is not a major optimisation.
- Summaries scan the whole table with or without indexes; they grow roughly linearly (about 7 ms at 10k rows, about 90 ms at 100k rows).
- The largest win is paging: listing all 100k rows takes hundreds of milliseconds, while `limit=50` stays under 1 ms, independent of table size.

## 6. Code coverage (Python backend)

```
Name                Stmts   Miss  Cover   Missing
-------------------------------------------------
app/__init__.py        21      0   100%
app/db.py              14      0   100%
app/routes.py          77      0   100%
app/validators.py      38      0   100%
-------------------------------------------------
TOTAL                 150      0   100%
```
The frontend (`app.js`) is not covered by automated tests; see known issues.

## 7. Known issues and limitations

| # | Issue | Impact | Suggested next step |
|---|---|---|---|
| 1 | No authentication or user accounts | Anyone with access can change data | Add login + per-user data |
| 2 | Money stored as floating point | Rounding drift possible on very large sums | Store integer cents or use `Decimal` |
| 3 | No JSON handler for unexpected 500 errors | Unhandled errors return an HTML page | Add `errorhandler(500)` |
| 4 | Frontend has no automated tests | UI bugs found only manually | Add Playwright/Selenium tests |
| 5 | `run.py` uses `debug=True` | Must not be used in production | Use gunicorn with debug off |
| 6 | Edit is API-only (no button in UI) | Feature gap | Add inline edit form |
