"""SYSTEM tests: a real HTTP server is started and driven over the network like a real client."""
import json, os, sqlite3, sys, tempfile, threading, unittest, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from werkzeug.serving import make_server
from app import create_app

E = {"title": "Lunch", "amount": 12.5, "category": "Food", "date": "2026-01-15"}


class SystemTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fd, cls.path = tempfile.mkstemp(suffix=".sqlite")
        cls.server = make_server("127.0.0.1", 0, create_app({"DATABASE": cls.path}), threaded=True)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); os.close(cls.fd); os.remove(cls.path)

    def setUp(self):
        c = sqlite3.connect(self.path); c.execute("DELETE FROM expenses"); c.commit(); c.close()

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                status, raw = r.status, r.read()
        except urllib.error.HTTPError as e:
            status, raw = e.code, e.read()
        try:
            return status, json.loads(raw)
        except ValueError:
            return status, raw.decode()

    def test_full_user_journey(self):
        """Open site, add 3 expenses, filter, check summary, edit one, delete one"""
        s, html = self.call("GET", "/"); self.assertEqual(s, 200); self.assertIn("Expense Tracker", html)
        s, js = self.call("GET", "/static/app.js"); self.assertEqual(s, 200); self.assertIn("refresh", js)
        ids = []
        for t, a, c, d in [("Lunch", 10, "Food", "2026-01-10"), ("Bus", 5, "Transport", "2026-01-11"),
                           ("Dinner", 20, "Food", "2026-02-01")]:
            s, r = self.call("POST", "/api/expenses", {"title": t, "amount": a, "category": c, "date": d})
            self.assertEqual(s, 201); ids.append(r["id"])
        self.assertEqual(len(self.call("GET", "/api/expenses")[1]), 3)
        self.assertEqual(len(self.call("GET", "/api/expenses?category=Food")[1]), 2)
        summ = self.call("GET", "/api/summary")[1]
        self.assertEqual((summ["total"], summ["count"]), (35, 3))
        self.assertEqual(summ["by_category"][0], {"category": "Food", "total": 30})
        s, r = self.call("PUT", f"/api/expenses/{ids[1]}", {**E, "title": "Taxi", "amount": 15})
        self.assertEqual((s, r["title"]), (200, "Taxi"))
        self.assertEqual(self.call("DELETE", f"/api/expenses/{ids[0]}")[0], 204)
        self.assertEqual(self.call("GET", "/api/summary")[1]["total"], 35)  # 15 + 20

    def test_error_responses_over_real_http(self):
        """Bad input, unknown id and wrong method return the documented JSON errors"""
        s, r = self.call("POST", "/api/expenses", {"title": ""}); self.assertEqual(s, 400); self.assertIn("errors", r)
        self.assertEqual(self.call("GET", "/api/expenses/12345")[0], 404)
        self.assertEqual(self.call("PATCH", "/api/expenses", {})[0], 405)

    def test_data_persists_across_restart(self):
        """Data written before an app restart is still there afterwards"""
        self.call("POST", "/api/expenses", E)
        client = create_app({"DATABASE": self.path, "TESTING": True}).test_client()
        self.assertEqual(len(client.get("/api/expenses").get_json()), 1)

    def test_concurrent_writes(self):
        """25 simultaneous POSTs all succeed and none are lost"""
        with ThreadPoolExecutor(max_workers=25) as ex:
            codes = list(ex.map(lambda i: self.call("POST", "/api/expenses", {**E, "title": f"T{i}"})[0], range(25)))
        self.assertEqual(codes, [201] * 25)
        self.assertEqual(self.call("GET", "/api/summary")[1]["count"], 25)


if __name__ == "__main__":
    unittest.main()
