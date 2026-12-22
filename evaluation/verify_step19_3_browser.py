"""Local Chrome verification. Use an offline backend with dummy inputs only."""
from io import BytesIO
import json
from pathlib import Path

from playwright.sync_api import sync_playwright
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
SHOTS = ROOT.parent / "docs" / "interactive-demo"
URL = "http://127.0.0.1:5173"
CASES = json.loads((ROOT / "step19_3_cases.json").read_text(encoding="utf8"))


def submit(page, message, language="en"):
    page.select_option("#language-select", language)
    box = page.locator("#citizen-message")
    box.fill(message)
    count = page.locator(".assistant-message").count()
    with page.expect_response("**/api/v1/demo/chat", timeout=95000) as response:
        box.press("Enter")
    assert response.value.ok, response.value.status
    page.locator(".assistant-message").nth(count).wait_for()
    reply = response.value.json()
    assert reply["response"] in page.locator(".assistant-message").last.inner_text()
    assert "Backend mock response" not in page.locator("body").inner_text()
    return reply["journey"]


def capture(page, name):
    page.evaluate("window.scrollTo(0,0)")
    page.wait_for_timeout(450)
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    page.screenshot(path=SHOTS / (name + ".png"))


def open_report(page):
    with page.expect_response("**/api/v1/demo/report") as response:
        page.locator(".demo-actions button").click()
    page.locator(".case-sheet").wait_for()
    return response.value.json()


def run(browser):
    errors = []
    SHOTS.mkdir(exist_ok=True)
    for idx in (0, 1, 2):
        context = browser.new_context(viewport=dict(width=1360, height=960))
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)[:150]))
        page.on("console", lambda msg: errors.append(msg.text[:150]) if msg.type == "error" else None)
        page.on("dialog", lambda d: d.accept())
        page.goto(URL, wait_until="networkidle")
        page.locator(".demo-entry").click()
        page.locator(".demo-warning").wait_for()
        assert page.locator(".demo-actions button").is_disabled()
        if idx == 0:
            capture(page, "01-landing")
            # Chrome generates synthetic audio and the transcript is stubbed in the browser.
            # Edit this draft into the actual first scenario message before submitting.
            page.route("**/api/v1/transcribe", lambda route: route.fulfill(json=dict(
                success=True, transcript="A synthetic draft", detected_language="en", requested_language="auto",
                effective_language="en", output_script="Latin", task="transcribe", hindi_retry=False, review_reasons=[],
                audio_duration_seconds=1, processing_time_ms=10, speech_detected=True, model="stub",
                language_probability=None)))
            mic = page.locator(".microphone-wrap button")
            mic.click()
            page.locator(".voice-status--recording").wait_for()
            page.wait_for_timeout(950)
            mic.click()
            page.locator(".voice-status--transcribed").wait_for()
            page.wait_for_function("document.querySelector('#citizen-message').value === 'A synthetic draft'")
            assert not page.locator(".citizen-message").count()
            assert page.locator(".demo-actions button").is_disabled()
        for n, turn in enumerate(CASES[idx]["turns"], 1):
            state = submit(page, **turn)
            if idx == 0 and n in {2, 3}:
                capture(page, "02-conversation" if n == 2 else "03-pathway")
        case = state["report"]
        assert case["readiness"]["document_readiness"]["numerator"] == 5
        assert "marks_percentage" in {f["field"] for f in case["citizen_information"] if f["status"] == "confirmed"}
        if idx == 0:
            changed = submit(page, "Actually I lost my income certificate.")
            assert changed["report"]["readiness"]["document_readiness"]["numerator"] == 4
            capture(page, "04-documents")
        report = open_report(page)
        assert report["metadata"]["report_revision"] == len(CASES[idx]["turns"]) + (idx == 0)
        assert report["readiness"]["document_readiness"]["numerator"] == (4 if idx == 0 else 5)
        if idx == 0:
            capture(page, "05-report")
            page.locator(".case-links a[href='#sources']").click()
            page.wait_for_timeout(600)
            page.screenshot(path=SHOTS / "06-evidence.png")
            assert page.locator("#sources").is_visible()
        assert page.locator(".print-report").is_enabled()
        pdf = PdfReader(BytesIO(page.pdf(prefer_css_page_size=True, print_background=True, outline=True, tagged=True)))
        print("Chrome", turn["language"], len(pdf.pages), "PDF pages")
        assert all("FICTIONAL" in p.extract_text() for p in pdf.pages)
        assert any("/Annots" in p for p in pdf.pages)
        page.locator(".demo-actions button").click()
        if idx == 0:
            state = submit(page, "Actually our annual family income is 420000.")
            assert not state["report"]["metadata"]["service_id"]
            state = submit(page, "हाँ", "hi")
            assert state["report"]["metadata"]["service_id"].endswith("-b")
            assert open_report(page)["metadata"]["service_id"].endswith("-b")
            page.locator(".demo-actions button").click()
            with page.expect_response("**/api/v1/demo/reset") as cleared:
                page.locator(".restart-button").click()
            assert cleared.value.status == 204 and page.locator(".demo-actions button").is_disabled()
            assert not page.locator(".citizen-message").count()
            page.set_viewport_size(dict(width=390, height=844))
            fresh = submit(page, "Mujhe scholarship ke liye help chahiye.", "hinglish")
            assert not fresh["report"]["metadata"]["service_id"]
            assert page.evaluate("document.body.scrollWidth <= innerWidth")
        with page.expect_response("**/api/v1/demo/reset") as cleared:
            page.locator(".demo-actions a").click()
        page.wait_for_url(URL + "/")
        page.locator(".demo-entry").wait_for()
        assert cleared.value.status == 204 and not page.locator(".citizen-message").count()
        assert not page.locator(".demo-warning").count()
        context.close()
    assert not errors, errors
    print("Three isolated browser journeys, no console errors")


if __name__ == "__main__":
    with sync_playwright() as pw:
        run(pw.chromium.launch(channel="chrome", headless=True, args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"]))
