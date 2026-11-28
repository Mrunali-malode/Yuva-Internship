#!/usr/bin/env python3
"""Post-deploy smoke test. Usage: python scripts/smoke_test.py http://host:port [--expect-version X]
Exits 0 if the deployment is healthy, 1 otherwise. Cleans up the record it creates.
Standard library only, so it runs anywhere (CI, server, laptop)."""
import json
import sys
import time
import urllib.error
import urllib.request


def _parse(raw, headers):
    if raw and "json" in headers.get("Content-Type", ""):
        return json.loads(raw)
    return None


def call(base, method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, _parse(r.read(), r.headers), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, _parse(e.read(), e.headers), dict(e.headers)
    except (urllib.error.URLError, OSError) as e:        # server down / refused / timeout
        return 0, None, {"error": str(e)}


def main():
    if len(sys.argv) < 2:
        print(__doc__); return 2
    base = sys.argv[1].rstrip("/")
    expect = sys.argv[sys.argv.index("--expect-version") + 1] if "--expect-version" in sys.argv else None
    failures = []

    def check(name, ok, detail=""):
        print(f"  [{'PASS' if ok else 'FAIL'}] {name} {detail}")
        if not ok:
            failures.append(name)

    print(f"Smoke test against {base}")
    for _ in range(30):                       # wait up to ~30s for startup
        try:
            if call(base, "GET", "/health")[0] == 200:
                break
        except Exception:
            pass
        time.sleep(1)
    s, b, h = call(base, "GET", "/health");  check("liveness /health", s == 200 and b["status"] == "ok", "" if s else f"(unreachable: {h.get('error')})")
    if s == 0:
        print("RESULT: FAILED (server unreachable)"); return 1
    s, b, h = call(base, "GET", "/ready");   check("readiness /ready (DB reachable)", s == 200, f"-> {b}")
    if expect:
        check("running expected version", b and b.get("version") == expect, f"(got {b and b.get('version')})")
    s, _, h = call(base, "GET", "/")
    check("home page served", s == 200)
    check("security headers present", h.get("X-Content-Type-Options") == "nosniff" and "Content-Security-Policy" in h)
    s, rec, _ = call(base, "POST", "/api/expenses",
                     {"title": "smoke-test", "amount": 1.23, "category": "Other", "date": "2026-01-01"})
    check("create expense", s == 201)
    if s == 201:
        s, got, _ = call(base, "GET", f"/api/expenses/{rec['id']}"); check("read expense", s == 200 and got["title"] == "smoke-test")
        s, _, _ = call(base, "DELETE", f"/api/expenses/{rec['id']}"); check("delete expense (cleanup)", s == 204)
    s, _, _ = call(base, "POST", "/api/expenses", {"title": ""});     check("invalid input rejected with 400", s == 400)
    s, b, _ = call(base, "GET", "/api/summary");                      check("summary endpoint", s == 200 and "total" in b)
    s, b, _ = call(base, "GET", "/api/budgets/status");                check("budget status endpoint", s == 200 and "budgets" in b)
    s, _, h = call(base, "GET", "/api/export.csv");                    check("CSV export endpoint", s == 200 and "text/csv" in h.get("Content-Type", ""))
    print("RESULT:", "FAILED " + str(failures) if failures else "ALL CHECKS PASSED")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
