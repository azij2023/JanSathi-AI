"""Regenerate the nine synthetic reports through the development-only React print view."""
import socket
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from evaluation.sample_reports import SAMPLES

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
OUT = ROOT.parent / "artifacts" / "sample_reports"
PORT = 5189


def exercise(folder):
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
        for key, filename in SAMPLES.items():
            page.select_option("select", key)
            page.wait_for_selector(".case-sheet")
            assert "DEMONSTRATION ONLY" in page.locator(".case-banner").inner_text()
            assert page.locator(".case-tools select").input_value() == key
            for width in (360, 1200):
                page.set_viewport_size({"width": width, "height": 850})
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (key, width)
            page.evaluate("document.fonts.ready")
            started = time.perf_counter()
            page.pdf(path=folder / filename, format="A4", prefer_css_page_size=True, print_background=True,
                     tagged=True, outline=True)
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
        with TemporaryDirectory() as tmp:
            staging = Path(tmp)
            exercise(staging)
            venv = ROOT.parent / "backend" / ".venv"
            python = venv / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
            subprocess.run([str(python) if python.exists() else sys.executable, "-m", "evaluation.sample_reports",
                            str(staging)], check=True, cwd=ROOT.parent)
            OUT.mkdir(parents=True, exist_ok=True)
            for filename in SAMPLES.values():
                (OUT / filename).write_bytes((staging / filename).read_bytes())
    finally:
        process.terminate()
        process.wait()
