"""Capstone feature tests: budgets (CAP-01), CSV export (CAP-02), title search (CAP-03), UI wiring (CAP-04)."""
import csv, io, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app
from app.validators import csv_safe, escape_like, is_month, validate_budget

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Base(unittest.TestCase):
    def setUp(self):
        self.fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        self.app = create_app({"DATABASE": self.path, "TESTING": True, "LOG_LEVEL": "ERROR"})
        self.c = self.app.test_client()

    def tearDown(self):
        os.close(self.fd)
        for ext in ("", "-wal", "-shm"):
            if os.path.exists(self.path + ext): os.remove(self.path + ext)

    def add(self, title="Lunch", amount=10, category="Food", date="2026-03-10"):
        r = self.c.post("/api/expenses", json=dict(title=title, amount=amount, category=category, date=date))
        self.assertEqual(r.status_code, 201); return r.get_json()

    def status(self, month="2026-03"):
        return {b["category"]: b for b in self.c.get(f"/api/budgets/status?month={month}").get_json()["budgets"]}


class BudgetTests(Base):
    def test_set_list_replace_delete(self):
        self.assertEqual(self.c.put("/api/budgets/Food", json={"limit": 100}).status_code, 200)
        self.c.put("/api/budgets/Food", json={"limit": 150.555})          # replace, rounds to 2dp
        self.assertEqual(self.c.get("/api/budgets").get_json(), [{"category": "Food", "limit": 150.56}])
        self.assertEqual(self.c.delete("/api/budgets/Food").status_code, 204)
        self.assertEqual(self.c.delete("/api/budgets/Food").status_code, 404)

    def test_rejects_bad_limits_and_categories(self):
        for bad in (0, -5, "100", None, True, 0.001, 1e12):
            self.assertEqual(self.c.put("/api/budgets/Food", json={"limit": bad}).status_code, 400, bad)
        self.assertEqual(self.c.put("/api/budgets/Food", json=[1]).status_code, 400)
        self.assertEqual(self.c.put("/api/budgets/Nope", json={"limit": 5}).status_code, 404)
        self.assertEqual(self.c.put("/api/budgets/Food", data="x", content_type="application/json").status_code, 400)

    def test_state_thresholds(self):
        for cat in ("Food", "Transport", "Health"):
            self.c.put(f"/api/budgets/{cat}", json={"limit": 100})
        self.add(amount=79.99); self.add(category="Transport", amount=80); self.add(category="Health", amount=100.01)
        s = self.status()
        self.assertEqual(s["Food"]["state"], "ok")
        self.assertEqual(s["Transport"]["state"], "warning")      # exactly 80% -> warning
        self.assertEqual(s["Health"]["state"], "over")
        self.assertEqual(s["Health"]["remaining"], -0.01)

    def test_exactly_at_limit_is_warning_not_over(self):
        self.c.put("/api/budgets/Food", json={"limit": 50}); self.add(amount=50)
        self.assertEqual(self.status()["Food"]["state"], "warning")

    def test_month_boundaries_and_other_months_excluded(self):
        self.c.put("/api/budgets/Food", json={"limit": 100})
        for d in ("2026-02-28", "2026-03-01", "2026-03-31", "2026-04-01"):
            self.add(amount=10, date=d)
        self.assertEqual(self.status("2026-03")["Food"]["spent"], 20)
        self.assertEqual(self.status("2026-02")["Food"]["spent"], 10)

    def test_budget_without_spending_and_unbudgeted_categories(self):
        self.c.put("/api/budgets/Food", json={"limit": 100}); self.add(category="Shopping", amount=500)
        s = self.status()
        self.assertEqual((s["Food"]["spent"], s["Food"]["percent"], s["Food"]["state"]), (0, 0.0, "ok"))
        self.assertNotIn("Shopping", s)

    def test_status_tracks_edits_and_deletes(self):
        self.c.put("/api/budgets/Food", json={"limit": 100}); e = self.add(amount=90)
        self.assertEqual(self.status()["Food"]["state"], "warning")
        self.c.put(f"/api/expenses/{e['id']}", json=dict(title="x", amount=10, category="Food", date="2026-03-10"))
        self.assertEqual(self.status()["Food"]["state"], "ok")
        self.c.put(f"/api/expenses/{e['id']}", json=dict(title="x", amount=10, category="Transport", date="2026-03-10"))
        self.assertEqual(self.status()["Food"]["spent"], 0)           # moved category
        self.c.delete(f"/api/expenses/{e['id']}")

    def test_invalid_month_rejected(self):
        for bad in ("2026-13", "2026-00", "26-03", "2026-3", "2026-03-01", "abc", "2026-03' OR 1=1"):
            self.assertEqual(self.c.get("/api/budgets/status", query_string={"month": bad}).status_code, 400, bad)

    def test_default_month_is_current(self):
        from datetime import date
        self.assertEqual(self.c.get("/api/budgets/status").get_json()["month"], date.today().strftime("%Y-%m"))


class ExportTests(Base):
    def rows(self, url="/api/export.csv"):
        r = self.c.get(url); self.assertEqual(r.status_code, 200)
        return r, list(csv.reader(io.StringIO(r.get_data(as_text=True))))

    def test_headers_and_content(self):
        self.add(title="Coffee, large", amount=3.5)                  # comma must be quoted correctly
        r, rows = self.rows()
        self.assertIn("text/csv", r.headers["Content-Type"])
        self.assertIn("attachment", r.headers["Content-Disposition"])
        self.assertEqual(rows[0], ["id", "date", "title", "category", "amount"])
        self.assertEqual(rows[1][2:], ["Coffee, large", "Food", "3.50"])

    def test_filters_apply_and_match_list_endpoint(self):
        self.add(title="a"); self.add(title="b", category="Transport", date="2026-04-01")
        _, rows = self.rows("/api/export.csv?category=Transport")
        self.assertEqual(len(rows) - 1, len(self.c.get("/api/expenses?category=Transport").get_json()))
        self.assertEqual(self.c.get("/api/export.csv?start=bad").status_code, 400)

    def test_formula_injection_neutralised(self):
        for t in ("=1+1", "+cmd", "-2", "@SUM(A1)"):
            self.add(title=t)
        _, rows = self.rows()
        for r in rows[1:]:
            self.assertTrue(r[2].startswith("'"), r)

    def test_empty_export_is_just_header(self):
        _, rows = self.rows(); self.assertEqual(len(rows), 1)


class LargeExportTests(Base):
    def test_export_crosses_chunk_boundary_without_losing_rows(self):
        import sqlite3
        con = sqlite3.connect(self.path)
        con.executemany("INSERT INTO expenses (title,amount,category,date) VALUES (?,?,?,?)",
                        [(f"Item {i}", 1.5, "Food", "2026-03-01") for i in range(2503)]); con.commit(); con.close()
        rows = list(csv.reader(io.StringIO(self.c.get("/api/export.csv").get_data(as_text=True))))
        self.assertEqual(len(rows) - 1, 2503)                       # 2 full chunks + remainder
        self.assertEqual(len({r[0] for r in rows[1:]}), 2503)       # no duplicates


class SearchTests(Base):
    def test_case_insensitive_substring(self):
        self.add(title="Morning Coffee"); self.add(title="Bus ticket")
        self.assertEqual([e["title"] for e in self.c.get("/api/expenses?q=coffee").get_json()], ["Morning Coffee"])

    def test_wildcards_are_literal(self):
        self.add(title="50% off"); self.add(title="a_b"); self.add(title="axb")
        self.assertEqual(len(self.c.get("/api/expenses", query_string={"q": "%"}).get_json()), 1)
        self.assertEqual(len(self.c.get("/api/expenses", query_string={"q": "a_b"}).get_json()), 1)

    def test_sql_injection_attempt_is_harmless(self):
        self.add()
        r = self.c.get("/api/expenses", query_string={"q": "'; DROP TABLE expenses;--"})
        self.assertEqual((r.status_code, r.get_json()), (200, []))
        self.assertEqual(len(self.c.get("/api/expenses").get_json()), 1)

    def test_combines_with_other_filters_and_limits_length(self):
        self.add(title="Lunch"); self.add(title="Lunch bus", category="Transport")
        self.assertEqual(len(self.c.get("/api/expenses?q=lunch&category=Transport").get_json()), 1)
        self.assertEqual(self.c.get("/api/expenses", query_string={"q": "x" * 101}).status_code, 400)

    def test_blank_query_ignored(self):
        self.add(); self.assertEqual(len(self.c.get("/api/expenses?q=%20%20").get_json()), 1)


class HelperTests(unittest.TestCase):
    def test_helpers(self):
        self.assertEqual(escape_like("a%b_c\\"), "a\\%b\\_c\\\\")
        self.assertEqual((csv_safe("=x"), csv_safe("ok"), csv_safe("")), ("'=x", "ok", ""))
        self.assertTrue(is_month("2026-12")); self.assertFalse(is_month("2026-13")); self.assertFalse(is_month(None))
        self.assertEqual(validate_budget({"limit": 5})[0], 5.0)


class UiWiringTests(Base):
    """Cheap guard that the page exposes the new controls and the JS stays XSS-safe."""
    def test_page_has_new_controls(self):
        html = self.c.get("/").get_data(as_text=True)
        for ident in ('id="search"', 'id="budgets"', 'id="month"', 'id="export"', 'id="cancel"'):
            self.assertIn(ident, html)

    def test_js_never_uses_innerhtml(self):
        with open(os.path.join(ROOT, "app", "static", "app.js"), encoding="utf-8") as f:
            lines = f.read().splitlines()
        js = "\n".join(l.split("//")[0] for l in lines)          # ignore comments
        for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(bad, js)


class MigrationTests(unittest.TestCase):
    def test_existing_v1_database_upgrades_in_place(self):
        import sqlite3
        fd, path = tempfile.mkstemp(suffix=".sqlite"); os.close(fd)
        con = sqlite3.connect(path)
        con.executescript("CREATE TABLE expenses (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, "
                          "amount REAL NOT NULL CHECK (amount > 0), category TEXT NOT NULL, date TEXT NOT NULL, "
                          "created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);"
                          "INSERT INTO expenses (title,amount,category,date) VALUES ('old',5,'Food','2026-01-01');")
        con.commit(); con.close()
        c = create_app({"DATABASE": path, "TESTING": True, "LOG_LEVEL": "ERROR"}).test_client()
        self.assertEqual(len(c.get("/api/expenses").get_json()), 1)       # data kept
        self.assertEqual(c.put("/api/budgets/Food", json={"limit": 9}).status_code, 200)  # new table exists
        for ext in ("", "-wal", "-shm"):
            if os.path.exists(path + ext): os.remove(path + ext)


if __name__ == "__main__":
    unittest.main()
