"""Optional integration smoke test with installed Chrome and Playwright. Run from repo root."""
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time

from playwright.sync_api import sync_playwright


def verify(page, capture):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
    page.set_default_timeout(12000)
    page.goto("http://127.0.0.1:5173/evaluation")

    def tab(name):
        page.get_by_role("tab", name=name, exact=True).click()

    def click(name):
        page.get_by_role("button", name=name, exact=True).first.click()

    def check(name, selector):
        page.locator(selector).first.wait_for()
        page.wait_for_timeout(350)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), name
        if capture:
            page.evaluate("window.scrollTo({top:0,behavior:'instant'})")
            page.screenshot(path=f"docs/evaluation/{name}.png", full_page=True)
        print(name, page.viewport_size["width"])

    check("overview", ".ev-cards")
    page.get_by_role("tab", name="Overview").press("ArrowRight")
    assert page.get_by_role("tab", name="Knowledge Graph").get_attribute("aria-selected") == "true"
    page.locator("h1").click()
    check("graph", ".ev-node")
    page.locator(".ev-node", has_text="Annual family income").click()
    page.locator(".ev-detail h2", has_text="Annual family income").wait_for()
    click("Trace supporting evidence")
    page.locator(".ev-plot").get_by_text("GOVERNED_BY", exact=True).first.wait_for()
    click("src-rule-a")
    page.get_by_text("Invented pathway A values", exact=True).wait_for()
    page.locator(".ev-link").first.click()
    page.locator(".ev-node.focus", has_text="Invented pathway A values").wait_for()
    click("Reset view")
    click("document")
    page.locator(".ev-node", has_text="Income certificate").wait_for()
    page.get_by_label("Find a node").fill("marksheet")
    click("Academic marksheet")
    page.locator(".ev-node.focus", has_text="Academic marksheet").wait_for()
    for index, title in [(1, "Pathway B"), (0, "Pathway A"), (1, "Pathway B")]:
        page.get_by_label("Service pathway").select_option(index=index)
        page.locator(".ev-node.focus", has_text=title).wait_for()
        page.locator(".ev-plot").get_by_text("REQUIRES", exact=True).first.wait_for()
    tab("Reasoning Trace")
    scenario = page.get_by_label("Recorded offline scenario")
    scenario.select_option("correction")
    page.get_by_label("Conversation turn").select_option("1")
    page.locator(".ev-rule", has_text="450000").first.wait_for()
    page.locator(".ev-stage summary").first.click()
    page.locator(".ev-stage pre").first.wait_for()
    page.locator(".ev-stage summary").first.click()
    check("trace", ".ev-stage")
    scenario.select_option("exemption")
    page.get_by_text("Isolated waiver fixture", exact=False).wait_for()
    assert not page.locator(".ev-rule .ev-link").count()
    scenario.select_option("hindi")
    page.locator(".ev-rule .ev-link").first.click()
    page.get_by_role("combobox", name="Source").select_option("")
    check("evidence", "blockquote")
    page.get_by_label("Search evidence").fill("no-matches-xyz")
    page.get_by_text("No matching sources", exact=False).wait_for()
    tab("Benchmark Analytics")
    check("analytics", ".recharts-bar-rectangle")
    page.get_by_label("Retrieval split").select_option("held out")
    click("Show latency")
    page.locator(".ev-grid details summary").first.click()
    assert "MRR" in page.locator(".ev-grid table").first.inner_text()
    tab("Failure Analysis")
    page.locator(".ev-status").first.click()
    check("failures", ".ev-status")
    click("Show more observations")
    assert page.locator("tbody tr").count() > 15
    page.get_by_role("combobox", name="Component").select_option("Speech")
    assert page.locator("tbody tr").count() == 1
    page.locator("a[href='/']").last.click()
    page.locator("#citizen-message").fill("My son is in Class 11 and scored 78 percent.")
    with page.expect_response("**/api/v1/chat") as res:
        page.locator("#citizen-message").press("Enter")
    assert res.value.status == 200
    page.locator("a[href='/report']").first.click()
    page.locator(".print-report").wait_for()
    report = page.locator(".case-sheet").inner_text()
    assert "Class 11" in report and "FICTIONAL" not in report
    assert not errors, errors


def main():
    processes = []
    with tempfile.TemporaryDirectory() as td, sync_playwright() as pw:
        env = dict(os.environ, DATABASE_PATH=td + "/test.db", GROQ_API_KEY=" ", EVALUATION_ENABLED="true",
                   KNOWLEDGE_MODE="demo", KNOWLEDGE_PACK_PATH="", VITE_API_BASE_URL="http://127.0.0.1:18816",
                   HF_HUB_OFFLINE="1")
        try:
            for port, cwd, args in [
                (18816, ".", ["backend/.venv/Scripts/python.exe", "-m", "uvicorn", "backend.main:app", "--no-access-log"]),
                (5173, "frontend", ["node", "node_modules/vite/bin/vite.js", "--strictPort"]),
            ]:
                proc = subprocess.Popen([*args, "--host", "127.0.0.1", "--port", str(port)], cwd=cwd, env=env,
                                        creationflags=subprocess.CREATE_NO_WINDOW, stdout=subprocess.DEVNULL)
                processes.append(proc)
                for _ in range(120):
                    assert proc.poll() is None
                    try:
                        with socket.create_connection(("127.0.0.1", port), timeout=.4):
                            break
                    except OSError:
                        time.sleep(.2)
                else:
                    raise RuntimeError(port)
            browser = pw.chromium.launch(channel="chrome", headless=True)
            Path("docs/evaluation").mkdir(exist_ok=True)
            for width in (1440, 820, 390):
                page = browser.new_page(viewport={"width": width, "height": 960})
                try:
                    verify(page, width == 1440)
                except Exception:
                    print(page.locator("body").inner_text()[:650])
                    raise
                finally:
                    page.close()
            browser.close()
        finally:
            for proc in processes:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait()


if __name__ == "__main__":
    main()
