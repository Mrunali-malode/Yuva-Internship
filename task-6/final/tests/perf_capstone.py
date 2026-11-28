"""Capstone optimisation evidence: new-feature queries on 100k rows, with vs without the covering index.
Run: python tests/perf_capstone.py   (writes docs/perf_capstone.json)"""
import json, os, random, sqlite3, statistics, sys, tempfile, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from app import create_app
from app.db import SCHEMA
from app.validators import CATEGORIES

BUDGET_SQL = ("SELECT b.category, b.monthly_limit, COALESCE(SUM(e.amount),0) FROM budgets b LEFT JOIN expenses e "
              "ON e.category=b.category AND e.date>=? AND e.date<=? GROUP BY b.category")


def med(fn, runs=15):
    fn(); t = []
    for _ in range(runs):
        a = time.perf_counter(); fn(); t.append((time.perf_counter() - a) * 1000)
    return round(statistics.median(t), 2)


def main(n=100_000):
    fd, path = tempfile.mkstemp(suffix=".sqlite"); os.close(fd)
    con = sqlite3.connect(path); con.executescript(SCHEMA); rnd = random.Random(7)
    con.executemany("INSERT INTO expenses (title,amount,category,date) VALUES (?,?,?,?)",
                    [(f"Item {i} {rnd.choice(['coffee','bus','rent','gym'])}", round(rnd.uniform(1, 500), 2), rnd.choice(CATEGORIES),
                      f"{rnd.choice([2024, 2025, 2026])}-{rnd.randint(1, 12):02d}-{rnd.randint(1, 28):02d}") for i in range(n)])
    con.executemany("INSERT INTO budgets VALUES (?,?)", [(c, 1000) for c in CATEGORIES]); con.commit()
    res = {"rows": n}
    args = ("2026-03-01", "2026-03-31")
    res["budget_status_ms_with_covering_index"] = med(lambda: con.execute(BUDGET_SQL, args).fetchall())
    res["budget_plan_with"] = [r[3] for r in con.execute("EXPLAIN QUERY PLAN " + BUDGET_SQL, args)]
    con.execute("DROP INDEX idx_expenses_cat_date_amt"); con.commit()
    con.close(); con = sqlite3.connect(path)      # fresh connection: avoid stale cached statements/plans
    res["budget_status_ms_without_covering_index"] = med(lambda: con.execute(BUDGET_SQL, args).fetchall())
    res["budget_plan_without"] = [r[3] for r in con.execute("EXPLAIN QUERY PLAN " + BUDGET_SQL, args)]
    con.execute("CREATE INDEX idx_expenses_cat_date_amt ON expenses(category,date,amount)"); con.commit()
    con.close(); con = sqlite3.connect(path)
    res["title_search_ms_no_index_possible"] = med(lambda: con.execute(
        "SELECT * FROM expenses WHERE title LIKE ? ESCAPE '\\' ORDER BY date DESC, id DESC", ("%coffee%",)).fetchall())
    res["title_search_with_limit50_ms"] = med(lambda: con.execute(
        "SELECT * FROM expenses WHERE title LIKE ? ESCAPE '\\' ORDER BY date DESC, id DESC LIMIT 50", ("%coffee%",)).fetchall())
    con.close()
    c = create_app({"DATABASE": path, "TESTING": True, "LOG_LEVEL": "ERROR"}).test_client()
    res["api_budget_status_ms"] = med(lambda: c.get("/api/budgets/status?month=2026-03"))
    res["api_export_csv_100k_rows_ms"] = med(lambda: c.get("/api/export.csv").get_data(), runs=5)
    res["api_search_limit50_ms"] = med(lambda: c.get("/api/expenses?q=coffee&limit=50"))
    res["export_csv_size_mb"] = round(len(c.get("/api/export.csv").data) / 1e6, 2)
    for ext in ("", "-wal", "-shm"):
        if os.path.exists(path + ext): os.remove(path + ext)
    out = os.path.join(ROOT, "docs", "perf_capstone.json")
    json.dump(res, open(out, "w"), indent=2); print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
