# Capstone Report: Expense Tracker Pro

## 1. Executive summary
Expense Tracker Pro is a full-stack web application (Flask, SQLite, vanilla JS) that records expenses and warns
users **before** they overspend, through monthly category budgets. It is the end point of a product that was
planned, built, debugged, tested, deployed and operated across six internship tasks.

| Metric | Result |
|---|---|
| Automated tests | **93 passing** (unit, integration, edge, system, production, capstone) + **13 browser E2E checks** |
| Line coverage of `app/` | **99%** (348 statements, 1 miss: an env-parsing line) |
| Bugs found and fixed | 3 in Tasks 3-4 (BUG-01..03) + 3 in the capstone (CAP-BUG-01..03), each with a regression test; plus 3 errors in my own verification tooling |
| Performance at 100,000 rows | budget status **0.9 ms** (API), paged search **1.1 ms**, 4.9 MB CSV export **~300 ms**, flat memory (0.28 MB) |
| Security | parameterised SQL, XSS-safe UI (enforced by test), CSV formula-injection defence, CSP and security headers, body-size limit, non-root container |
| Operations | health/readiness/metrics, request-id logging, backups, auto-rollback pipeline (rehearsed) |
| Size | ~670 lines app code, ~1,100 lines of tests |

## 2. What was built in the capstone
Budgets with alert states, filter-aware CSV export, title search, and a much better UI (edit in place,
delete confirmation, empty state, dark mode, mobile layout). Full requirements: `SPECIFICATION.md`.

## 3. How the work was done (process)
Specification with acceptance criteria -> tests alongside code -> run -> read failures -> fix -> measure ->
document. Concrete examples where this process paid off:

| Moment | What happened | What it taught |
|---|---|---|
| Boundary test for 79.99/100 | Revealed that the state was decided from a *rounded* percentage (CAP-BUG-01) | Decide on exact values; round only for display |
| Switching export to streaming | 4 tests failed at once (CAP-BUG-02) | Lazy generators outlive the request; give them their own resources |
| Screenshot review | Layout bug no assertion could see (CAP-BUG-03) | Automated tests do not replace looking |
| Benchmark review | Own measurement errors caught by sanity-checking numbers (stale plan, lazy stream) | Verify the verifier |

Full write-ups: `DEBUGGING_LOG.md`.

## 4. Key design decisions and trade-offs
| Decision | Why | Alternative rejected |
|---|---|---|
| Keep SQLite (WAL) | Zero ops, fits single-user scale, easy backup | PostgreSQL: unnecessary until multi-host |
| Budget table keyed by category | Simple, idempotent `PUT` | Per-month budgets: more UI/state for little gain now |
| Status computed in one SQL `LEFT JOIN` + covering index | 28 ms -> 0.2 ms at 100k rows; no N+1 queries | Computing in Python: slower, more code |
| Shared `_filters()` for list and export | The export can never disagree with what the user sees | Duplicate filter code |
| Streaming export with its own connection | Memory stays flat | Build whole CSV in memory (fails at scale) |
| `textContent` only, enforced by a test | XSS eliminated by construction | Escaping helpers (easy to forget once) |
| Additive schema only | Old image can run on new DB, so rollback is safe | Destructive migrations |
| No auth in scope | Time-boxed; designed in `MAINTENANCE_GUIDE.md` | Half-built auth is worse than none |

## 5. Optimisation results (`docs/perf_capstone.json`, 100k rows)
| Query | Before | After | How |
|---|---|---|---|
| Budget status | 28.3 ms | **0.2 ms** | covering index `(category, date, amount)`; plan changes from `idx_expenses_category` to `COVERING INDEX` |
| Search, paged (50) | n/a | 0.07 ms | `LIMIT` stops the scan early |
| Search, unpaged | 115 ms | 115 ms | `LIKE '%x%'` cannot use a B-tree; documented, FTS5 is the upgrade path |
| CSV export (100k rows) | memory = whole file | 0.28 MB peak | streaming |
| UI search | request per keystroke | one per pause | 250 ms debounce |

## 6. Integration of skills from every phase
| Skill | Where it shows |
|---|---|
| Requirements and design | `SPECIFICATION.md`, `ARCHITECTURE.md` |
| Clean code and structure | thin routes, pure validators, app factory, shared helpers |
| Debugging | `DEBUGGING_LOG.md` (root cause -> fix -> regression test) |
| Code review | `CODE_REVIEW.md`; reviewed my own tooling too |
| Testing | 93 tests, E2E, coverage, edge/security cases, migration test |
| Performance | benchmarks with query plans |
| Security | OWASP-style: injection (SQL, CSV), XSS, headers, limits |
| DevOps | Docker, nginx, CI/CD, staging -> production, rollback, backups |
| Monitoring | `/health`, `/ready`, `/metrics`, request-id logs, runbook |
| Documentation and communication | this folder, presentation |

## 7. Honest limitations
- Single-user, no authentication.
- The Task 5 pipeline was rehearsed locally (Docker/cloud were not available while building); it still needs a real run (`DEPLOYMENT.md`, `PRODUCTION_CHECKLIST.md`). Docker and nginx files were not executed.
- The browser E2E covers Chromium only.
- Coverage is line coverage, not branch coverage.
- Unpaged substring search is O(n).

## 8. What I would do next
1. Authentication and per-user data (design ready).
2. Real deployment with HTTPS and external uptime monitoring.
3. FTS5 search, recurring expenses, budget history by month.
4. Branch coverage and a load test with concurrent writers.

## 9. Lessons learned
1. Tests are a design tool: the boundary tests found a real defect within minutes.
2. Measure before and after; and double-check the measuring.
3. Make failure paths routine (rollback, restore): rehearse them.
4. Small, additive, reversible changes make deployment boring, and boring is good.
