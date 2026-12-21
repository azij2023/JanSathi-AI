"""Optional local Chrome check. Only the explicit loopback synthetic preview is printed."""
import socket
import subprocess
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "exports" / "step17"
PORT = 5189


def exercise():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.on("pageerror", lambda error: print("Browser error", error))
        page.on("response", lambda response: print(response.status, response.url) if response.status >= 400 else None)
        page.set_default_timeout(10000)
        page.add_init_script("window.print = () => window.printCalled = true")
        page.goto(f"http://127.0.0.1:{PORT}/?report=fictional")
        page.locator(".print-report").click()
        assert page.evaluate("window.printCalled")
        for key in ("en", "hi", "hinglish", "incomplete", "missing", "review", "alternative", "exemption", "long"):
            page.select_option("select", "en" if key == "long" else key)
            page.wait_for_selector(".case-sheet")
            if key == "long":
                # Layout stress only. Repeat a real fictional quote without modifying the case file.
                page.eval_on_selector(".case-evidence blockquote", "el => el.textContent = (el.textContent + ' ').repeat(6)")
            for width in (360, 1200):
                page.set_viewport_size({"width": width, "height": 850})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (key, width)
            page.evaluate("document.fonts.ready")
            started = time.perf_counter()
            page.pdf(path=OUT / f"{key}.pdf", format="A4", prefer_css_page_size=True, print_background=True)
            print(key, round(1000 * (time.perf_counter() - started), 1), "ms")
        print("Local voices", page.evaluate("speechSynthesis.getVoices().filter(v=>v.localService).map(v=>v.lang)"))
        browser.close()


if __name__ == "__main__":
    process = subprocess.Popen(["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1", "--strictPort",
                                "--port", str(PORT)], cwd=ROOT.parent / "frontend",
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    try:
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError("Vite failed")
            try:
                with socket.create_connection(("127.0.0.1", PORT), timeout=.2):
                    break
            except OSError:
                time.sleep(.1)
        exercise()
    finally:
        process.terminate()
        process.wait()
