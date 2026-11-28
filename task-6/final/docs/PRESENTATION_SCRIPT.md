# Presentation Script (7 minutes + questions)

Audience: mentors, peers, industry reviewers. Goal: tell the story of the work, justify decisions, show it working.

| Time | Slide | Say |
|---|---|---|
| 0:00 | 1 Title | "Expense Tracker Pro: it tells you *before* you overspend. It is also my proof that I can take a product from idea to production." |
| 0:45 | 2 Problem and solution | People notice overspending only after the month. Budgets with 80% / 100% alerts fix that. Single-user by design. |
| 1:30 | 3 Architecture | Browser -> nginx -> gunicorn -> Flask -> SQLite. Thin routes, pure validators. One decision: additive schema, so rollback is always safe. |
| 2:15 | **Live demo** (see below) | |
| 4:15 | 4 Quality | 93 tests, 13 browser checks, 99% coverage. Story: the 79.99% bug. |
| 5:00 | 5 Performance and security | 28 ms -> 0.2 ms with a covering index; export memory flat; XSS/SQLi/CSV injection each have a test. |
| 5:45 | 6 Production | Staging -> approval -> production, auto-rollback; I rehearsed a failed release and rollback. Be candid: real-server run is the next step. |
| 6:20 | 7 Lessons and next steps | Verify the verifier; make failure routine; next: auth, real deployment, FTS. |

## Live demo (2 minutes). Rehearse it
Start clean: `rm -rf instance && python run.py`
1. Add "Groceries" 85 (Food). Set Food budget to 100 -> bar turns **orange 85%**.
2. Add "Dinner out" 30 (Food) -> **red, OVER by 15.00**, alert card shows 1.
3. Click **Edit** on Dinner out, change to 10 -> back to orange. (Shows status follows edits.)
4. Search "din" -> one row. Then add a title `<img src=x onerror=alert(1)>` -> shown as plain text (XSS safe).
5. **Export CSV** -> open it; add a title `=1+1` first to show the leading `'`.
6. Terminal: `curl localhost:5000/ready` and `curl localhost:5000/metrics` (operations).
Fallback if the live demo fails: `docs/screenshots/01_budget_over.png` ... `04_mobile.png`.

## Likely questions and strong answers
| Question | Answer |
|---|---|
| Why SQLite? | Single-user scale, zero operations, online backups. The only module touching SQL is `db.py`, so PostgreSQL is a contained change. |
| Why no login? | Time-boxed scope; half-built auth is worse than none. Design is in `MAINTENANCE_GUIDE.md` and is the first next step. |
| How do you know the budget logic is right? | Boundary tests at 79.99, 80, 100, 100.01 and first/last day of month. That's how I found the rounding bug. |
| What was the hardest bug? | Streaming export closing the DB: a lazy generator outliving the request. Fix: it owns its connection. |
| Is it really deployed? | The pipeline, Docker and runbook are complete and I rehearsed deploy, failure and rollback locally; the Docker/cloud run is my next step. (Say this directly.) |
| How would it scale? | Postgres + multiple gunicorn hosts behind a load balancer; FTS5/Postgres search; cache the summary. |
| What would you do differently? | Add branch coverage and a load test from the start, and screenshot review earlier. |
