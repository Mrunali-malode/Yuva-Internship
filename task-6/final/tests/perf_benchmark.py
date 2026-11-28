"""PERFORMANCE benchmark: query timings with and without indexes, plus API timings.
Run alone:  python tests/perf_benchmark.py"""
import os, random, sqlite3, statistics, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app
from app.db import SCHEMA
from app.validators import CATEGORIES

QUERIES = {
    "Filter by category": ("SELECT * FROM expenses WHERE category=? ORDER BY date DESC, id DESC", ("Food",)),
    "Filter by 1-month date range": ("SELECT * FROM expenses WHERE date>=? AND date<=? ORDER BY date DESC, id DESC",
                                     ("2026-03-01", "2026-03-31")),
    "Summary by category": ("SELECT category, SUM(amount) FROM expenses GROUP BY category", ()),
    "Summary by month": ("SELECT substr(date,1,7) m, SUM(amount) FROM expenses GROUP BY m", ()),
}


def _median_ms(fn, runs=15):
    fn()  # warm-up
    samples = []
    for _ in range(runs):
        t = time.perf_counter(); fn(); samples.append((time.perf_counter() - t) * 1000)
    return round(statistics.median(samples), 2)


def _populate(path, n):
    rnd = random.Random(42)  # fixed seed -> repeatable data
    conn = sqlite3.connect(path); conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO expenses (title,amount,category,date) VALUES (?,?,?,?)",
                     [(f"Item {i}", round(rnd.uniform(1, 500), 2), rnd.choice(CATEGORIES),
                       f"{rnd.choice([2024, 2025, 2026])}-{rnd.randint(1, 12):02d}-{rnd.randint(1, 28):02d}")
                      for i in range(n)])
    conn.commit()
    return conn


def run(sizes=(10_000, 100_000)):
    out = {}
    for n in sizes:
        fd, path = tempfile.mkstemp(suffix=".sqlite"); os.close(fd)
        conn = _populate(path, n)
        res = {name: {"with": _median_ms(lambda: conn.execute(sql, p).fetchall())}
               for name, (sql, p) in QUERIES.items()}
        conn.execute("DROP INDEX idx_expenses_date"); conn.execute("DROP INDEX idx_expenses_category")
        for name, (sql, p) in QUERIES.items():
            res[name]["without"] = _median_ms(lambda: conn.execute(sql, p).fetchall())
        conn.close()
        client = create_app({"DATABASE": path, "TESTING": True}).test_client()  # re-creates indexes
        api = {"GET /api/expenses (all rows, no paging)": _median_ms(lambda: client.get("/api/expenses"), 3),
               "GET /api/expenses?limit=50": _median_ms(lambda: client.get("/api/expenses?limit=50"), 10),
               "GET /api/expenses?category=Food&limit=50": _median_ms(lambda: client.get("/api/expenses?category=Food&limit=50"), 10),
               "GET /api/summary": _median_ms(lambda: client.get("/api/summary"), 5)}
        out[n] = {"queries": res, "api": api}
        os.remove(path)
    return out


if __name__ == "__main__":
    import json; print(json.dumps(run(), indent=2))
