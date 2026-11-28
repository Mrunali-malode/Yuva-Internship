# Architecture & Design Decisions

## Overview
Three layers with one responsibility each:

```
Browser (HTML + JS)  --JSON/HTTP-->  Flask routes  -->  Validators  -->  SQLite
     app.js             routes.py     validators.py        db.py
```

## Requirements
**Functional:** CRUD on expenses; filter by category/date; summary statistics.
**Non-functional:** input safety (SQL injection, XSS), clear errors, testable, easy to run (no external services).

## Components
| Component | File | Responsibility |
|-----------|------|----------------|
| App factory | `app/__init__.py` | Builds the app; config is injectable so tests use a temp DB |
| Database | `app/db.py` | Schema, per-request connection lifecycle |
| Validation | `app/validators.py` | All input rules in one place |
| Routes | `app/routes.py` | HTTP handling only; no business rules |
| Frontend | `templates/`, `static/app.js` | UI; talks to the API only through `fetch` |

## Key decisions
1. **Flask + SQLite**: minimal setup, zero external services, ideal for a portfolio project. Switching to PostgreSQL would only touch `db.py` and SQL parameter style.
2. **Application factory pattern**: lets each test build an isolated app and database.
3. **Separate validators**: keeps routes thin and rules unit-testable; returns all errors at once for better UX.
4. **Parameterised SQL everywhere**: prevents SQL injection (verified by a test).
5. **`textContent` instead of `innerHTML`** in the frontend: prevents XSS.
6. **Aggregation in SQL**: `GROUP BY` queries stay fast as data grows.
7. **Dates stored as ISO text**: sort and compare correctly as strings, and work with `substr` for month grouping.
8. **Indexes** on `date` and `category`, the two filtered columns.

## Data model
`expenses(id, title, amount CHECK >0, category, date, created_at)`; the DB also enforces `amount > 0` as a second line of defence.

## Known limitations / future work
- No authentication or multi-user support (add a `users` table and per-user filtering)
- ~~Edit is available via API but not yet in the UI~~ (done in the capstone)

## Capstone additions
- `budgets(category PK, monthly_limit CHECK > 0)` and covering index `idx_expenses_cat_date_amt(category, date, amount)`.
- `_filters()` in `routes.py` is shared by list and CSV export so they can never disagree.
- Budget status is a single `budgets LEFT JOIN expenses ... GROUP BY` query; state is decided from exact amounts.
- CSV export streams in 1000-row chunks on its own read connection (the request connection is closed before the body is produced).
- See `SPECIFICATION.md` and `CAPSTONE_REPORT.md` section 4 for decisions and alternatives.
