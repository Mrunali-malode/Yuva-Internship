# Code Review

**Reviewer 1:** author self-review (completed). **Reviewer 2:** peer/mentor sign-off (section at the bottom, for you to complete).
Legend: ✔ good, ⚠ improvement suggested, ✘ missing.

| Area | Check | Status | Notes |
|------|-------|--------|-------|
| Readability | Clear names, docstrings on modules/functions | ✔ | Each module has a one-line purpose docstring |
| Structure | Separation of concerns | ✔ | db / validators / routes / frontend are separate |
| Structure | No duplicated code | ⚠ | `SELECT * FROM expenses WHERE id = ?` is repeated 3x in `routes.py`; extract a `fetch_expense(id)` helper |
| Security | SQL injection | ✔ | All queries parameterised; verified by tests |
| Security | XSS | ✔ | Frontend uses `textContent`; verified by test |
| Security | Authentication / authorization | ✘ | None; documented limitation |
| Security | Production settings | ⚠ | `run.py` has `debug=True`; use gunicorn and disable debug when deploying |
| Error handling | Invalid input | ✔ | JSON 400 with per-field messages |
| Error handling | Unexpected errors | ⚠ | No JSON handler for HTTP 500 (BUG-01 showed a raw 500 is possible) |
| Data | Constraints and indexes | ✔ | `CHECK (amount > 0)`, indexes on date and category |
| Data | Money type | ⚠ | `REAL` (float) for money; prefer integer cents or `Decimal` |
| Testing | Coverage of logic | ✔ | See `docs/TEST_REPORT.md` |
| Testing | Frontend tests | ⚠ | `app.js` untested automatically |
| Performance | Large data | ✔ | Pagination and indexes added (see report section 5) |
| Docs | README, architecture, guide, test report | ✔ | Present and up to date |

## Findings fixed during this review
- **BUG-01** amount that rounds to zero caused HTTP 500
- **BUG-02** non-standard ISO date forms were accepted
- **BUG-03** invalid filter dates silently ignored
- **ENH-04** pagination added

## Open findings (ranked)
1. Store money as integer cents (correctness)
2. Add JSON 500 handler (reliability)
3. Extract `fetch_expense` helper (maintainability)
4. Add frontend tests (quality)

## Peer / mentor sign-off
Reviewer name: ____________  Date: ____________

Comments:
&nbsp;

Changes made in response (author):
&nbsp;
