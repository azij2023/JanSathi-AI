"""Offline browser checks against the existing simulated loopback harness."""
import json
import os
import subprocess
import time
from playwright.sync_api import expect
from pathlib import Path
import socket
import tempfile
import uuid
from playwright.sync_api import sync_playwright
from pilot import root, url, window

if os.environ.get("GROQ_API_KEY") != " " or os.getenv("CITIZEN_INTELLIGENCE_MODE") != "local":
    raise SystemExit("Use the offline preflight.")


def verify(browser, port):
    page = window(browser, port, str(uuid.uuid4()))
    spent = False

    def status(route):
        if spent:
            route.fulfill(json={"enabled": False})
        else:
            route.continue_()

    page.route("**/api/v1/citizen-intelligence", status)
    page.goto(url)
    page.select_option("#language-select", "en")
    page.select_option("#response-language", "hinglish")
    box = page.locator("#citizen-message")
    button = page.locator(".pilot-example")
    consent = page.locator(".synthetic-consent input")
    expect(page.locator(".pilot-status")).to_contain_text("1 remaining")
    expect(consent).not_to_be_checked()
    box.fill("Keep this draft")
    expect(button).to_be_disabled()
    box.fill("")
    button.click()
    expect(box).to_have_value(json.loads((root/"backend/intelligence/synthetic.json").read_text(encoding="utf8"))[0])
    expect(consent).not_to_be_checked()
    consent.check()
    expect(page.locator(".pilot-status")).to_contain_text("Opted in")
    spent = True
    with page.expect_response("**/api/v1/chat") as result:
        box.press("Enter")
    assert result.value.json()["processing_route"] == "simulated"
    expect(page.locator(".pilot-status")).to_contain_text("Groq off")
    expect(consent).to_have_count(0)
    box.fill("Haan, sahi hai")
    with page.expect_response("**/api/v1/chat") as answer:
        box.press("Enter")
    assert answer.value.request.post_data_json["local_only"]
    assert answer.value.json()["expected_answer"]["field"] == "public_domicile"


with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    proc = subprocess.Popen([root/"backend/.venv/Scripts/python.exe", "-B",
                             root/"evaluation/step19_9_2/mock_browser.py", str(port)],
                            env=dict(os.environ, DATABASE_PATH=str(Path(tmp)/"mock.db")),
                            creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(120):
            assert proc.poll() is None
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=1):
                    break
            except OSError:
                time.sleep(.5)
        for channel in ("chrome", "msedge"):
            browser = pw.chromium.launch(channel=channel, args=["--use-fake-device-for-media-stream"])
            verify(browser, port)
            browser.close()
            print(channel, "passed")
    finally:
        proc.terminate()
        proc.wait(timeout=20)
