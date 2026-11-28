# Technical Guide for Developers

## Setup
Python 3.9+ is required. See README for install and run commands. The database file is created automatically at `instance/expenses.sqlite`.

## Adding a new field (example: `notes`)
1. Add the column in `SCHEMA` in `db.py` (existing databases need a migration, or delete `instance/`).
2. Add rules in `validate_expense` and include it in the returned dict.
3. Add it to the INSERT/UPDATE statements in `routes.py`.
4. Add an input in `index.html` and send it in `app.js`.
5. Add tests in `tests/test_api.py`.

## Adding a category
Edit `CATEGORIES` in `validators.py`. The UI dropdowns and validation both read from it.

## Error format
- Validation failure: `400 {"errors": {"field": "message"}}`
- Missing resource: `404 {"error": "Expense not found"}`

## Testing strategy
Each test creates a fresh temp database, so tests are independent. Covered:
- CRUD and update/delete round trips
- Filtering and summary (including empty database)
- 10 invalid-input cases (empty/long title, zero/negative/string/boolean amount, bad category, bad dates)
- Non-JSON and wrong-shape bodies
- 404 on missing records
- SQL-injection attempt
- Data normalisation (trim, rounding)

## Performance notes
- Indexes on filtered columns; summaries computed by SQL.
- One connection per request, closed by `teardown_appcontext`.

## Production checklist
- Run with a WSGI server (`gunicorn "app:create_app()"`), not `debug=True`
- Add authentication, HTTPS, and pagination
- Move to PostgreSQL if concurrent writes grow

## Presentation outline (for mentors)
1. Problem and goals  2. Architecture diagram  3. Live demo  4. Testing and security choices  5. Limitations and next steps
