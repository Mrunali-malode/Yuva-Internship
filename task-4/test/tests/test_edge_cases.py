"""EDGE-CASE / ERROR-HANDLING tests (run through the full stack: route -> validator -> SQLite)."""
import os, sqlite3, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app

VALID = {"title": "Lunch", "amount": 12.5, "category": "Food", "date": "2026-01-15"}


class EdgeCaseTests(unittest.TestCase):
    def setUp(self):
        self.fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        self.client = create_app({"DATABASE": self.path, "TESTING": True}).test_client()

    def tearDown(self):
        os.close(self.fd); os.remove(self.path)

    def add(self, **over):
        return self.client.post("/api/expenses", json={**VALID, **over})

    def test_unicode_and_emoji_title(self):
        """Unicode, emoji and RTL text round-trip unchanged"""
        for t in ("Café ☕", "खाना 🍛", "مطعم"):
            eid = self.add(title=t).get_json()["id"]
            self.assertEqual(self.client.get(f"/api/expenses/{eid}").get_json()["title"], t)

    def test_html_and_sql_in_title_stored_literally(self):
        """<script> and SQL fragments in the title are stored as plain text"""
        for t in ("<script>alert(1)</script>", "x'); DROP TABLE expenses;--"):
            self.assertEqual(self.add(title=t).status_code, 201)
        self.assertEqual(len(self.client.get("/api/expenses").get_json()), 2)

    def test_tiny_amount_that_rounds_to_zero(self):
        """Amount 0.001 (rounds to 0.00) must give a 400, never a server error"""
        self.assertEqual(self.add(amount=0.001).status_code, 400)

    def test_smallest_valid_amount(self):
        """Amount 0.01 is the smallest accepted value"""
        self.assertEqual(self.add(amount=0.01).status_code, 201)

    def test_nan_and_infinity_in_raw_json(self):
        """Raw JSON containing NaN / Infinity is rejected"""
        for v in ("NaN", "Infinity", "-Infinity"):
            body = '{"title":"a","amount":%s,"category":"Food","date":"2026-01-15"}' % v
            r = self.client.post("/api/expenses", data=body, content_type="application/json")
            self.assertEqual(r.status_code, 400, msg=v)

    def test_malformed_json_body(self):
        """Broken JSON gives 400, not 500"""
        r = self.client.post("/api/expenses", data='{"title": ', content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_leap_day_dates(self):
        """29 Feb is valid in a leap year (2024) and invalid otherwise (2026)"""
        self.assertEqual(self.add(date="2024-02-29").status_code, 201)
        self.assertEqual(self.add(date="2026-02-29").status_code, 400)

    def test_alternative_iso_date_forms_rejected(self):
        """ISO week dates like 2026-W03-1 are not YYYY-MM-DD and must be rejected"""
        for d in ("2026-W03-1", "2026-01-15\n", " 2026-01-15"):
            self.assertEqual(self.add(date=d).status_code, 400, msg=repr(d))

    def test_invalid_filter_dates_rejected(self):
        """Garbage in ?start= or ?end= gives 400 instead of silently returning nothing"""
        for q in ("start=garbage", "end=2026-13-01", "start=2026-W03-1"):
            self.assertEqual(self.client.get("/api/expenses?" + q).status_code, 400, msg=q)

    def test_start_after_end_returns_empty(self):
        """Filter with start later than end returns an empty list"""
        self.add()
        r = self.client.get("/api/expenses?start=2026-12-01&end=2026-01-01")
        self.assertEqual(r.get_json(), [])

    def test_pagination_limit_and_offset(self):
        """?limit and ?offset page through results"""
        for i in range(5):
            self.add(title=f"Item {i}")
        self.assertEqual(len(self.client.get("/api/expenses?limit=2").get_json()), 2)
        self.assertEqual(len(self.client.get("/api/expenses?limit=2&offset=4").get_json()), 1)
        self.assertEqual(len(self.client.get("/api/expenses").get_json()), 5)

    def test_pagination_bad_values(self):
        """limit=0, limit=1001, limit=abc, offset=-1 all give 400"""
        for q in ("limit=0", "limit=1001", "limit=abc", "limit=5&offset=-1", "limit=5&offset=x"):
            self.assertEqual(self.client.get("/api/expenses?" + q).status_code, 400, msg=q)

    def test_non_numeric_and_negative_ids(self):
        """/api/expenses/abc and /api/expenses/-1 return a JSON 404"""
        for p in ("abc", "-1", "1.5"):
            r = self.client.get("/api/expenses/" + p)
            self.assertEqual(r.status_code, 404, msg=p); self.assertIn("error", r.get_json())

    def test_wrong_method_gives_json_405(self):
        """PATCH on the collection returns a JSON 405"""
        r = self.client.patch("/api/expenses", json={})
        self.assertEqual(r.status_code, 405); self.assertIn("error", r.get_json())

    def test_delete_twice(self):
        """Deleting the same expense twice gives 204 then 404"""
        eid = self.add().get_json()["id"]
        self.assertEqual(self.client.delete(f"/api/expenses/{eid}").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/expenses/{eid}").status_code, 404)

    def test_update_with_invalid_data_keeps_original(self):
        """A rejected PUT leaves the stored record unchanged"""
        eid = self.add().get_json()["id"]
        self.assertEqual(self.client.put(f"/api/expenses/{eid}", json={**VALID, "amount": -1}).status_code, 400)
        self.assertEqual(self.client.get(f"/api/expenses/{eid}").get_json()["amount"], 12.5)

    def test_duplicates_allowed(self):
        """Two identical expenses are both stored (real life: two coffees)"""
        self.add(); self.add()
        self.assertEqual(self.client.get("/api/summary").get_json()["count"], 2)

    def test_summary_rounding_stays_exact(self):
        """Summing 0.1 ten times gives 1.0, not 0.9999999"""
        for _ in range(10):
            self.add(amount=0.1)
        self.assertEqual(self.client.get("/api/summary").get_json()["total"], 1.0)

    def test_large_dataset_listing(self):
        """500 records can be created and listed in order (newest date first)"""
        for i in range(500):
            self.add(title=f"Bulk {i}", date=f"2026-01-{(i % 28) + 1:02d}")
        rows = self.client.get("/api/expenses").get_json()
        self.assertEqual(len(rows), 500)
        self.assertEqual([r["date"] for r in rows], sorted((r["date"] for r in rows), reverse=True))

    def test_corrupted_database_file_fails_loudly(self):
        """Starting the app on a corrupted DB file raises a clear sqlite error"""
        with open(self.path, "wb") as f:
            f.write(b"this is not a sqlite database" * 50)
        with self.assertRaises(sqlite3.DatabaseError):
            create_app({"DATABASE": self.path, "TESTING": True})

    def test_unwritable_database_path_fails_loudly(self):
        """A DB path inside a missing read-only location raises instead of hanging"""
        with self.assertRaises(Exception):
            create_app({"DATABASE": "/proc/definitely/not/here.sqlite", "TESTING": True})


if __name__ == "__main__":
    unittest.main()
