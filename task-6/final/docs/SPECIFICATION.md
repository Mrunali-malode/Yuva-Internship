# Capstone Specification: Expense Tracker Pro

## 1. Project choice and rationale
A personal-finance tracker: a domain everyone understands, small enough to finish, rich enough to need a
database, an API, a UI, validation, security, tests, deployment and operations. It evolved through the
internship (Tasks 1-5) and is deliberately the capstone, so the *whole* life cycle is demonstrated on one
product rather than five disconnected demos.

**Problem statement.** People record spending but only notice overspending after the month ends.
**Goal.** Record expenses quickly, see where money goes, and get *early* warnings when a category approaches or
exceeds its monthly budget.
**Users.** Individuals tracking personal spending (single user; authentication is out of scope, see 6).

## 2. Scope
| Baseline (Tasks 1-5) | Added in the capstone |
|---|---|
| CRUD API + SPA, filters, summary, validation | **CAP-01** Monthly category budgets + alert states |
| Tests, performance benchmark, bug fixes | **CAP-02** CSV export (filter-aware, streamed, formula-injection safe) |
| Docker, nginx, CI/CD, health/metrics, backups, rollback | **CAP-03** Title search (literal, case-insensitive) |
| | **CAP-04** Edit expenses in the UI, delete confirmation, empty state, dark mode, mobile layout, accessibility labels |

## 3. Functional requirements and acceptance criteria
| ID | Requirement | Acceptance criteria (each is an automated test) |
|---|---|---|
| FR-01 | Create / read / update / delete expenses | Valid input -> 201/200/204; unknown id -> 404 |
| FR-02 | Validate every input server-side | Title 1-100 chars; amount 0.01-1e9; category in list; real calendar date; errors returned together |
| FR-03 | Filter by category and date range; page results | Invalid dates -> 400, not empty list; limit 1-1000 |
| FR-04 | Summary: total, by category, by month | Computed in SQL |
| **CAP-01** | Set, replace, delete a monthly limit per category | Limit 0.01-1e9; unknown category -> 404; idempotent PUT |
| CAP-01a | Budget status for any month (default current) | `spent` counts only that month (first and last day inclusive); malformed month -> 400 |
| CAP-01b | State: **ok** < 80%, **warning** 80-100% (100% exactly is still warning), **over** > 100% | Decided on exact amounts, not rounded percent |
| CAP-01c | Status follows edits, deletes and category moves | Verified in `test_status_tracks_edits_and_deletes` |
| **CAP-02** | Download the *currently filtered* list as CSV | Same filter code as the list endpoint; commas/quotes correct |
| CAP-02a | Cells starting `= + - @` are neutralised | Prevents spreadsheet formula injection |
| CAP-02b | Memory stays flat for large exports | Streamed in 1000-row chunks; verified across the chunk boundary (2503 rows) |
| **CAP-03** | Search titles; `%` and `_` match literally; max 100 chars; combines with filters | SQL-injection attempt returns 200 and the table survives |
| **CAP-04** | Edit in place; confirm before delete; empty state; budget bars colour-coded | Browser E2E (13 checks) |

## 4. Non-functional requirements and how they are met
| Area | Target | Evidence |
|---|---|---|
| Correctness | All acceptance criteria automated | 93 tests + 13 browser checks, 99% line coverage |
| Performance | Budget status < 5 ms and search page < 10 ms at 100k rows | 0.9 ms and 1.1 ms (`docs/perf_capstone.json`) |
| Security | No XSS, SQLi, CSV injection, oversize bodies; secure headers | Dedicated tests; `textContent`-only frontend enforced by a test |
| Reliability | Safe upgrade of existing databases; health checks; rollback | Migration test; Task 5 pipeline |
| Operability | Logs with request ids, metrics, backups | Task 5 |
| Usability | Works on phone, dark mode, keyboard/labels | Screenshots in `docs/screenshots/` |
| Portability | `pip install` + `python run.py` or one Docker command | README |

## 5. Technical design
```
Browser SPA (vanilla JS, textContent only)
   | JSON / CSV over HTTP
nginx -> gunicorn -> Flask app factory
                       routes.py      thin HTTP layer, shared _filters() for list + export
                       validators.py  every input rule, pure functions
                       db.py          SQLite (WAL), per-request connection
SQLite: expenses(+3 indexes incl. covering idx_expenses_cat_date_amt), budgets(category PK, monthly_limit CHECK > 0)
```
Key decisions: see `docs/CAPSTONE_REPORT.md` section 4.

### API additions
| Method | Endpoint | Notes |
|---|---|---|
| GET | `/api/expenses?...&q=text` | new `q` search |
| GET | `/api/export.csv?category=&start=&end=&q=` | streamed CSV |
| GET | `/api/budgets` | list limits |
| PUT | `/api/budgets/<category>` | body `{"limit": 250}` |
| DELETE | `/api/budgets/<category>` | |
| GET | `/api/budgets/status?month=YYYY-MM` | spent, remaining, percent, state per budget |

## 6. Out of scope (stated honestly)
Authentication / multiple users, currencies, recurring expenses, receipts, PostgreSQL. Each has a design
sketch in `docs/MAINTENANCE_GUIDE.md` section 4.

## 7. Risks
| Risk | Mitigation |
|---|---|
| Scope creep | Features fixed above; everything else listed in section 6 |
| Breaking existing users' data | Schema changes are additive (`CREATE ... IF NOT EXISTS`); migration test |
| Big exports exhaust memory | Streaming; measured |
| Overspending logic wrong at boundaries | Boundary tests (79.99, 80, 100, 100.01; month first/last day) |
