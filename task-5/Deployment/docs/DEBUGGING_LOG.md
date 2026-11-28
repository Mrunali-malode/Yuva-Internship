# Debugging Log

Method for every bug: **reproduce, isolate, find root cause, fix, add a regression test, re-run everything.**

## BUG-01: HTTP 500 for a very small amount
- **Symptom:** `POST /api/expenses` with `"amount": 0.001` crashed.
- **Evidence (from `docs/test_results_before_fixes.txt`):** `sqlite3.IntegrityError: CHECK constraint failed: amount > 0` raised at `routes.py`, `create_expense`.
- **Isolation:** the traceback pointed at the INSERT, so the database rejected a value the validator had accepted. In a Python shell: `round(0.001, 2)` gives `0.0`. The validator checked `0 < amount` on the raw value, but stored the rounded one.
- **Root cause:** validation and storage used different values.
- **Fix:** also check `round(amount, 2) > 0` in `validate_expense`.
- **Regression tests:** `test_tiny_amount_that_rounds_to_zero`, `test_amounts_that_round_to_zero_rejected`.
- **Lesson:** the database CHECK constraint acted as a safety net, which is why the bad value never got stored.

## BUG-02: ISO week dates accepted as dates
- **Symptom:** `"date": "2026-W03-1"` returned 201 and was stored as-is.
- **Isolation:** `date.fromisoformat("2026-W03-1")` succeeds on Python 3.11+ (it returns a valid date), and the old length check (`len == 10`) passed because the string happens to be 10 characters.
- **Root cause:** relying on a library parser that is more permissive than our format rule.
- **Fix:** `is_iso_date()` requires the exact pattern `NNNN-NN-NN` (ASCII digits) *and* a real calendar date.
- **Regression tests:** `test_alternative_iso_date_forms_rejected`, `test_is_iso_date_rejects_other_shapes`.
- **Impact if unfixed:** string sorting and `substr(date,1,7)` month grouping would break for those rows.

## BUG-03: invalid filter dates ignored
- **Symptom:** `/api/expenses?start=garbage` returned `200 []`, which looks like "no data" instead of "bad request".
- **Fix:** validate `start` and `end` with `is_iso_date`; return 400.
- **Regression test:** `test_invalid_filter_dates_rejected`.

## Debugging tools you can demonstrate
| Tool | How |
|------|-----|
| Read the traceback | Start at the bottom (error), then find the first line inside `app/` |
| `breakpoint()` | Put it on a line, run `python -m unittest tests.test_edge_cases -v`; use `n` (next), `p variable`, `c` (continue) |
| Flask debugger | `python run.py` (debug on) shows an interactive traceback page in the browser |
| SQLite shell | `sqlite3 instance/expenses.sqlite "SELECT * FROM expenses;"` |
| `curl` | `curl -X POST localhost:5000/api/expenses -H "Content-Type: application/json" -d '{"amount":0.001,...}'` |
