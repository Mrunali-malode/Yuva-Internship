"""Runs every test + the benchmark and writes the evidence files:
   docs/test_results.txt, docs/perf_results.json, docs/TEST_REPORT.md
Usage: python tests/run_all.py [--skip-perf]"""
import io, json, logging, os, platform, sys, time, unittest
from importlib.metadata import version

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "tests"))
logging.getLogger("werkzeug").setLevel(logging.ERROR)
DOCS = os.path.join(ROOT, "docs")
TYPES = {"test_unit_validators": "Unit", "test_unit_helpers": "Unit", "test_api": "Integration",
         "test_edge_cases": "Edge case", "test_system": "System",
         "test_production": "Production readiness", "test_capstone": "Capstone features"}
ORDER = ["Unit", "Integration", "Edge case", "System", "Production readiness", "Capstone features"]


class Collect(unittest.TextTestResult):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.order, self.status = [], {}
    def startTest(self, t): super().startTest(t); self.order.append(t)
    def addSuccess(self, t): super().addSuccess(t); self.status[t.id()] = "PASS"
    def addFailure(self, t, e): super().addFailure(t, e); self.status[t.id()] = "FAIL"
    def addError(self, t, e): super().addError(t, e); self.status[t.id()] = "ERROR"


def describe(t):
    return t.shortDescription() or t._testMethodName[5:].replace("_", " ").capitalize()


def build_report(rows, took, perf):
    total, passed = len(rows), sum(r[3] == "PASS" for r in rows)
    L = ["# Test Report: Expense Tracker", "",
         f"- **Date:** {time.strftime('%Y-%m-%d %H:%M')}",
         f"- **Environment:** Python {platform.python_version()}, Flask {version('flask')}, SQLite {__import__('sqlite3').sqlite_version}, {platform.system()}",
         f"- **Command:** `python tests/run_all.py`", f"- **Run time:** {took:.2f} s", "",
         f"## 1. Summary: {'ALL TESTS PASSED' if passed == total else 'FAILURES PRESENT'} ({passed}/{total})", "",
         "| Test type | Scope | Total | Passed | Failed |", "|---|---|---|---|---|"]
    scope = {"Unit": "Validators and helpers in isolation", "Integration": "Route + validator + database together",
             "Edge case": "Unusual input, errors, boundaries, security", "System": "Real HTTP server, full user journeys",
             "Production readiness": "Health, headers, logging, error handling, config",
             "Capstone features": "Budgets, CSV export, search, UI wiring, DB migration"}
    for t in ORDER:
        sub = [r for r in rows if r[1] == t]
        L.append(f"| {t} | {scope[t]} | {len(sub)} | {sum(r[3]=='PASS' for r in sub)} | {sum(r[3]!='PASS' for r in sub)} |")
    L += ["", "Initial run of the new tests against the unchanged Task 3 code: **51 run, 46 passed, 5 failed** "
          "(log: `docs/test_results_before_fixes.txt`). Those 5 failures exposed 3 bugs and 1 missing feature, "
          "all fixed (section 3). Final log: `docs/test_results.txt`.", "",
          "## 2. Test strategy", "",
          "- **Unit:** pure functions tested with no Flask or database; fast and precise.",
          "- **Integration:** Flask test client against a throw-away SQLite file; checks modules cooperate.",
          "- **Edge case:** boundaries, hostile input (SQL/HTML), malformed JSON, corrupted DB file.",
          "- **System:** a real werkzeug server on a random port driven with `urllib`, including 25 concurrent writers and a restart-persistence check.",
          "- **User acceptance:** scenarios in `docs/ACCEPTANCE_TESTS.md` (manual browser column to be filled in by you).",
          "- Every test uses its own temporary database, so tests are independent and can run in any order.", "",
          "## 3. Defects found and fixed", "",
          "| ID | Found by | Problem | Root cause | Fix |", "|---|---|---|---|---|",
          "| BUG-01 | Edge test: tiny amount | `amount: 0.001` returned **HTTP 500** (`IntegrityError: CHECK constraint failed`) | Value passed `> 0` check but rounded to `0.00` before insert | Validate again after rounding; clear 400 message |",
          "| BUG-02 | Edge test: ISO week date | `date: \"2026-W03-1\"` was accepted and stored in a non-`YYYY-MM-DD` form, breaking date sorting and month grouping | `date.fromisoformat` accepts several ISO forms on Python 3.11+ | New `is_iso_date()` with strict regex + calendar check |",
          "| BUG-03 | Edge test: filter dates | `?start=garbage` silently returned `200 []` | Filter values were never validated | Validate `start`/`end`; return 400 |",
          "| ENH-04 | Task 3 known limitation | Listing returned every row (slow at 100k) | No paging | Added `?limit=` (1-1000) and `?offset=` with validation |", "",
          "Full debugging walk-through: `docs/DEBUGGING_LOG.md`.", "",
          "## 4. Test case register", "", "| ID | Type | Description | Result |", "|---|---|---|---|"]
    L += [f"| {r[0]} | {r[1]} | {r[2].replace('|', '/')} | {r[3]} |" for r in rows]
    if perf:
        L += ["", "## 5. Performance results", "",
              "Median of repeated runs on synthetic data (fixed random seed). Times in milliseconds; lower is better.", ""]
        for n, d in perf.items():
            L += [f"### {n:,} rows: database queries", "", "| Query | With indexes | Without indexes | Speed-up |", "|---|---|---|---|"]
            for q, v in d["queries"].items():
                L.append(f"| {q} | {v['with']} ms | {v['without']} ms | {v['without'] / max(v['with'], 0.01):.1f}x |")
            L += ["", f"### {n:,} rows: API endpoints (in-process test client)", "", "| Endpoint | Median time |", "|---|---|"]
            L += [f"| `{k}` | {v} ms |" for k, v in d["api"].items()] + [""]
        L += ["**Reading the numbers:**",
              "- The date index gives roughly a 2x speed-up on a 1-month range query, because it is selective.",
              "- The category index gives almost no gain: with only 7 distinct categories each filter matches a large share of rows. It is kept because it is cheap, but it is not a major optimisation.",
              "- Summaries scan the whole table with or without indexes; they grow roughly linearly (about 7 ms at 10k rows, about 90 ms at 100k rows).",
              "- The largest win is paging: listing all 100k rows takes hundreds of milliseconds, while `limit=50` stays under 1 ms, independent of table size.", ""]
    cov = os.path.join(DOCS, "coverage.txt")
    if os.path.exists(cov):
        L += ["## 6. Code coverage (Python backend)", "", "```", open(cov).read().strip(), "```",
              "The frontend (`app.js`) is not covered by automated tests; see known issues.", ""]
    L += ["## 7. Known issues and limitations", "",
          "| # | Issue | Impact | Suggested next step |", "|---|---|---|---|",
          "| 1 | No authentication or user accounts | Anyone with access can change data | Add login + per-user data |",
          "| 2 | Money stored as floating point | Rounding drift possible on very large sums | Store integer cents or use `Decimal` |",
          "| 3 | No JSON handler for unexpected 500 errors | Unhandled errors return an HTML page | Add `errorhandler(500)` |",
          "| 4 | Frontend has no automated tests | UI bugs found only manually | Add Playwright/Selenium tests |",
          "| 5 | `run.py` uses `debug=True` | Must not be used in production | Use gunicorn with debug off |",
          "| 6 | Edit is API-only (no button in UI) | Feature gap | Add inline edit form |", ""]
    return "\n".join(L)


def main():
    start = time.time(); buf = io.StringIO()
    suite = unittest.defaultTestLoader.discover(os.path.join(ROOT, "tests"), pattern="test_*.py")
    res = unittest.TextTestRunner(stream=buf, verbosity=2, resultclass=Collect).run(suite)
    took = time.time() - start
    ordered = sorted(res.order, key=lambda t: ORDER.index(TYPES.get(t.id().split(".")[0], "Unit")))
    rows = [(f"TC-{i:02d}", TYPES.get(t.id().split(".")[0], "Unit"), describe(t), res.status.get(t.id(), "FAIL"))
            for i, t in enumerate(ordered, 1)]
    perf = None
    if "--skip-perf" not in sys.argv:
        import perf_benchmark
        perf = perf_benchmark.run()
        json.dump(perf, open(os.path.join(DOCS, "perf_results.json"), "w"), indent=2)
    open(os.path.join(DOCS, "test_results.txt"), "w").write(
        f"Expense Tracker test run: {time.strftime('%Y-%m-%d %H:%M')}\n\n{buf.getvalue()}")
    open(os.path.join(DOCS, "TEST_REPORT.md"), "w").write(build_report(rows, took, perf))
    print(buf.getvalue().splitlines()[-3:])
    sys.exit(0 if res.wasSuccessful() else 1)


if __name__ == "__main__":
    main()
