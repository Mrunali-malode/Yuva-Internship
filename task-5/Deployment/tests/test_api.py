"""Run with: python -m unittest discover -s tests -v"""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app

VALID = {"title": "Lunch", "amount": 12.5, "category": "Food", "date": "2026-01-15"}


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.fd, self.path = tempfile.mkstemp(suffix=".sqlite")
        self.client = create_app({"DATABASE": self.path, "TESTING": True}).test_client()

    def tearDown(self):
        os.close(self.fd); os.remove(self.path)

    def add(self, **over):
        return self.client.post("/api/expenses", json={**VALID, **over})

    # --- happy paths
    def test_create_and_get(self):
        r = self.add(); self.assertEqual(r.status_code, 201)
        eid = r.get_json()["id"]
        self.assertEqual(self.client.get(f"/api/expenses/{eid}").get_json()["title"], "Lunch")

    def test_update(self):
        eid = self.add().get_json()["id"]
        r = self.client.put(f"/api/expenses/{eid}", json={**VALID, "amount": 20})
        self.assertEqual(r.get_json()["amount"], 20)

    def test_delete(self):
        eid = self.add().get_json()["id"]
        self.assertEqual(self.client.delete(f"/api/expenses/{eid}").status_code, 204)
        self.assertEqual(self.client.get(f"/api/expenses/{eid}").status_code, 404)

    def test_filter_by_category_and_date(self):
        self.add(); self.add(category="Transport", date="2026-02-01")
        self.assertEqual(len(self.client.get("/api/expenses?category=Food").get_json()), 1)
        self.assertEqual(len(self.client.get("/api/expenses?start=2026-02-01").get_json()), 1)

    def test_summary(self):
        self.add(amount=10); self.add(amount=5, category="Transport", date="2026-02-02")
        s = self.client.get("/api/summary").get_json()
        self.assertEqual(s["total"], 15); self.assertEqual(s["count"], 2)
        self.assertEqual([m["month"] for m in s["by_month"]], ["2026-01", "2026-02"])

    def test_empty_summary(self):
        s = self.client.get("/api/summary").get_json()
        self.assertEqual((s["total"], s["count"], s["by_category"]), (0, 0, []))

    # --- edge cases / errors
    def test_validation_errors(self):
        bad = [{"title": ""}, {"title": "x" * 101}, {"amount": 0}, {"amount": -5},
               {"amount": "12"}, {"amount": True}, {"category": "Nope"}, {"date": "15-01-2026"},
               {"date": "2026-13-40"}, {"date": None}]
        for over in bad:
            with self.subTest(over=over):
                self.assertEqual(self.add(**over).status_code, 400)

    def test_non_json_body(self):
        r = self.client.post("/api/expenses", data="not json", content_type="text/plain")
        self.assertEqual(r.status_code, 400)

    def test_json_array_body(self):
        self.assertEqual(self.client.post("/api/expenses", json=[1, 2]).status_code, 400)

    def test_not_found(self):
        self.assertEqual(self.client.get("/api/expenses/999").status_code, 404)
        self.assertEqual(self.client.put("/api/expenses/999", json=VALID).status_code, 404)
        self.assertEqual(self.client.delete("/api/expenses/999").status_code, 404)

    def test_sql_injection_is_inert(self):
        self.add()
        r = self.client.get("/api/expenses?category=' OR '1'='1")
        self.assertEqual(r.get_json(), [])
        self.assertEqual(len(self.client.get("/api/expenses").get_json()), 1)

    def test_title_is_trimmed_and_amount_rounded(self):
        r = self.add(title="  Tea  ", amount=1.239).get_json()
        self.assertEqual((r["title"], r["amount"]), ("Tea", 1.24))

    def test_homepage_loads(self):
        self.assertEqual(self.client.get("/").status_code, 200)


if __name__ == "__main__":
    unittest.main()
