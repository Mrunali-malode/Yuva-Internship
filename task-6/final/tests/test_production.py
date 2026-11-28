"""Production-readiness tests: health, headers, logging, error handling, config."""
import logging
import os
import tempfile
import unittest

from app import create_app


class ProductionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app({"DATABASE": os.path.join(self.tmp.name, "t.sqlite"),
                               "TESTING": True, "APP_VERSION": "abc123", "APP_ENV": "staging",
                               "SLOW_REQUEST_MS": 0})
        self.c = self.app.test_client()

    def tearDown(self):
        for h in list(self.app.logger.handlers):
            h.close(); self.app.logger.removeHandler(h)
        self.tmp.cleanup()

    def test_health_is_cheap_and_ok(self):
        r = self.c.get("/health")
        self.assertEqual((r.status_code, r.json), (200, {"status": "ok"}))

    def test_ready_reports_env_and_version(self):
        r = self.c.get("/ready")
        self.assertEqual(r.status_code, 200)
        self.assertEqual((r.json["env"], r.json["version"]), ("staging", "abc123"))

    def test_ready_503_when_db_unavailable(self):
        self.app.config["DATABASE"] = "/nonexistent_dir/x.sqlite"
        r = self.c.get("/ready")
        self.assertEqual(r.status_code, 503)

    def test_security_headers(self):
        h = self.c.get("/").headers
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertEqual(h["X-Frame-Options"], "DENY")
        self.assertIn("default-src 'self'", h["Content-Security-Policy"])
        self.assertNotIn("Strict-Transport-Security", h)      # off unless HSTS=true

    def test_hsts_when_enabled(self):
        self.app.config["HSTS"] = True
        self.assertIn("Strict-Transport-Security", self.c.get("/").headers)

    def test_request_id_generated_and_echoed(self):
        self.assertEqual(len(self.c.get("/api/summary").headers["X-Request-ID"]), 12)
        r = self.c.get("/api/summary", headers={"X-Request-ID": "trace-42"})
        self.assertEqual(r.headers["X-Request-ID"], "trace-42")

    def test_requests_are_logged_but_health_is_not(self):
        with self.assertLogs(self.app.logger, level="INFO") as cm:
            self.c.get("/health"); self.c.get("/api/summary")
        text = "\n".join(cm.output)
        self.assertIn("GET /api/summary 200", text)
        self.assertNotIn("/health", text)

    def test_slow_requests_flagged(self):
        with self.assertLogs(self.app.logger, level="WARNING") as cm:
            self.c.get("/api/summary")                          # threshold 0 ms in setUp
        self.assertIn("SLOW", cm.output[0])

    def test_metrics_count_requests_and_errors(self):
        before = self.c.get("/metrics").json
        self.c.get("/api/expenses/999999")                      # 404
        after = self.c.get("/metrics").json
        self.assertEqual(after["errors_4xx"], before["errors_4xx"] + 1)
        self.assertEqual(after["version"], "abc123")

    def test_unhandled_exception_returns_json_500_without_traceback(self):
        @self.app.get("/boom")
        def boom():
            raise RuntimeError("secret internal detail")
        self.app.config["TESTING"] = False                     # let the 500 handler run
        self.app.config["PROPAGATE_EXCEPTIONS"] = False
        with self.assertLogs(self.app.logger, level="ERROR"):
            r = self.c.get("/boom")
        self.assertEqual(r.status_code, 500)
        self.assertNotIn("secret", r.get_data(as_text=True))
        self.assertIn("request_id", r.json)

    def test_oversized_body_rejected(self):
        r = self.c.post("/api/expenses", data="x" * (70 * 1024), content_type="application/json")
        self.assertEqual(r.status_code, 413)

    def test_wal_mode_enabled(self):
        with self.app.app_context():
            from app.db import get_db
            self.assertEqual(get_db().execute("PRAGMA journal_mode").fetchone()[0], "wal")

    def test_log_file_is_written_and_rotating(self):
        from logging.handlers import RotatingFileHandler
        log = os.path.join(self.tmp.name, "logs", "app.log")
        app = create_app({"DATABASE": os.path.join(self.tmp.name, "l.sqlite"), "LOG_FILE": log, "TESTING": True})
        app.test_client().get("/api/summary")
        handlers = [h for h in app.logger.handlers if isinstance(h, RotatingFileHandler)]
        self.assertEqual(len(handlers), 1)
        for h in app.logger.handlers: h.flush()
        with open(log) as f:
            self.assertIn("GET /api/summary 200", f.read())
        for h in list(app.logger.handlers): h.close(); app.logger.removeHandler(h)

    def test_proxy_headers_trusted_only_when_enabled(self):
        env = {"REMOTE_ADDR": "10.0.0.5", "HTTP_X_FORWARDED_FOR": "203.0.113.9"}
        def ip(trust):
            app = create_app({"DATABASE": os.path.join(self.tmp.name, f"p{trust}.sqlite"), "TESTING": True,
                              "TRUST_PROXY": trust, "LOG_LEVEL": "ERROR"})
            @app.get("/ip")
            def _ip():
                from flask import request; return request.remote_addr
            return app.test_client().get("/ip", environ_overrides=env).get_data(as_text=True)
        self.assertEqual(ip(False), "10.0.0.5")       # untrusted: spoofed header ignored
        self.assertEqual(ip(True), "203.0.113.9")     # behind our nginx: real client address

    def test_database_path_from_env(self):
        path = os.path.join(self.tmp.name, "env.sqlite")
        os.environ["DATABASE"] = path
        try:
            app = create_app({"TESTING": True})
            self.assertEqual(app.config["DATABASE"], path)
            self.assertTrue(os.path.exists(path))
        finally:
            del os.environ["DATABASE"]


if __name__ == "__main__":
    unittest.main()
