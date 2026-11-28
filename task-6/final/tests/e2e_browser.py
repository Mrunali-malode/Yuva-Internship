"""Browser end-to-end test (real Chromium, real HTTP server). Optional: needs `pip install playwright`
and `playwright install chromium`. Run: python tests/e2e_browser.py   -> screenshots in docs/screenshots/"""
import os, subprocess, sys, tempfile, time, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOTS = os.path.join(ROOT, "docs", "screenshots")
PORT = 8099
BASE = f"http://127.0.0.1:{PORT}"
results = []


def check(name, ok):
    results.append((name, bool(ok))); print(f"  [{'PASS' if ok else 'FAIL'}] {name}")


def main():
    from playwright.sync_api import sync_playwright
    os.makedirs(SHOTS, exist_ok=True)
    tmp = tempfile.mkdtemp()
    env = dict(os.environ, DATABASE=os.path.join(tmp, "e2e.sqlite"), LOG_LEVEL="ERROR", PYTHONPATH=ROOT)
    srv = subprocess.Popen([sys.executable, "-c", f"from app import create_app; create_app().run(port={PORT})"],
                           cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(30):
            try: urllib.request.urlopen(BASE + "/health"); break
            except Exception: time.sleep(.3)
        with sync_playwright() as p:
            b = p.chromium.launch(); page = b.new_page(viewport={"width": 1000, "height": 900})
            errors = []; page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("dialog", lambda d: d.accept())
            page.goto(BASE); month = page.input_value("#month")
            check("page loads with empty state", page.is_visible("#empty"))

            def add(title, amount, cat):
                page.fill("#title", title); page.fill("#amount", str(amount)); page.select_option("#category", cat)
                page.click("#submit"); page.wait_for_timeout(300)
            add("Groceries", 85, "Food"); add("Bus pass", 40, "Transport")
            check("two expenses listed", page.locator("#rows tr").count() == 2)
            check("total card updated", page.inner_text("#total") == "125.00")

            row = page.locator("#budgets .budget", has_text="Food")
            row.locator("input").fill("100"); row.locator("button").click(); page.wait_for_timeout(400)
            check("budget at 85% shows warning", page.locator("#budgets .tag.warning").count() == 1)
            check("alert card counts 1", page.inner_text("#alerts") == "1")
            add("Dinner out", 30, "Food")
            check("overspend shows OVER", "OVER by 15.00" in page.inner_text("#budgets"))
            page.screenshot(path=os.path.join(SHOTS, "01_budget_over.png"), full_page=True)

            page.locator("#rows tr", has_text="Dinner out").get_by_text("Edit").click()
            check("edit mode entered", page.inner_text("#form-title").startswith("Edit expense"))
            page.fill("#amount", "10"); page.click("#submit"); page.wait_for_timeout(400)
            check("edit saved, budget back to warning", page.locator("#budgets .tag.over").count() == 0
                  and page.locator("#budgets .tag.warning").count() == 1)

            page.fill("#search", "bus"); page.wait_for_timeout(600)
            check("search narrows to 1 row", page.locator("#rows tr").count() == 1)
            page.screenshot(path=os.path.join(SHOTS, "02_search.png"), full_page=True)
            page.fill("#search", "")
            page.wait_for_timeout(500)

            payload = "<img src=x onerror=window.__xss=1>"
            add(payload, 5, "Other")
            check("XSS payload shown as plain text", page.evaluate("window.__xss") is None
                  and payload in page.inner_text("#rows"))

            with page.expect_download() as dl:
                page.click("#export")
            path = dl.value.path(); text = open(path, encoding="utf-8").read()
            check("CSV downloaded with header + 4 rows", text.splitlines()[0] == "id,date,title,category,amount"
                  and len(text.strip().splitlines()) == 5)

            page.locator("#rows tr", has_text="Bus pass").get_by_text("Delete").click(); page.wait_for_timeout(400)
            check("delete (with confirm) removes row", page.locator("#rows tr", has_text="Bus pass").count() == 0)
            page.screenshot(path=os.path.join(SHOTS, "03_final.png"), full_page=True)
            page.set_viewport_size({"width": 390, "height": 800}); page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(SHOTS, "04_mobile.png"), full_page=True)
            check("no JavaScript errors in console", not errors)
            b.close()
    finally:
        srv.terminate()
    failed = [n for n, ok in results if not ok]
    print(f"\nE2E: {len(results) - len(failed)}/{len(results)} passed"); return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
