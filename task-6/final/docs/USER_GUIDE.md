# User Guide

## Start the app
```bash
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python run.py                                         # open http://127.0.0.1:5000
```
Or with Docker: `docker compose -p expense-staging --env-file .env.staging up -d` (see `DEPLOYMENT.md`).

## Everyday use
| I want to... | Do this |
|---|---|
| Add an expense | Fill Title, Amount, Category, Date -> **Add expense** |
| Fix a mistake | Click **Edit** on the row, change the fields, **Save changes** (or **Cancel edit**) |
| Remove one | **Delete** -> confirm |
| Find something | Type in **Search titles** (case-insensitive; `%` and `_` are searched literally) |
| Narrow by category | Use the category dropdown; it combines with search |
| Get my data out | **Export CSV** downloads exactly what the current search/filter shows. Open in Excel/Sheets |

## Budgets
1. In **Monthly budgets**, type a limit next to a category and press **Set**. Clear the box and press **Set** to remove it.
2. The bar shows spending for the selected month (change it with the month picker):
   - **Green (ok)**: under 80% of the limit
   - **Orange (warning)**: 80% up to and including 100%
   - **Red (over)**: above 100%; shows "OVER by X"
3. The **Budgets alerting** card counts categories that are orange or red.

## Messages you may see
| Message | Meaning |
|---|---|
| "Amount must be at least 0.01" | Amounts below one cent are rejected |
| "Date must be in YYYY-MM-DD format" | Use the date picker, or type a real date |
| "Could not load data" | The server is unreachable; check it is running (`/health`) |
| CSV cell starts with `'` | A title began with `= + - @`; the apostrophe stops spreadsheets running it as a formula |

## Privacy and limits
Data lives in one SQLite file (`instance/expenses.sqlite`, or the Docker volume). There is no login: run it
privately or behind your own access control. Back up with `scripts/backup.sh`.

## Troubleshooting
| Problem | Fix |
|---|---|
| Port 5000 busy | `flask --app run run --port 5001` or stop the other program |
| Empty page / errors | Open the browser console; check `curl localhost:5000/ready` |
| Lost data after redeploy | Make sure the `data` Docker volume is mounted; restore with `scripts/restore.sh` |
