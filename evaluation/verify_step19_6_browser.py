"""Playwright + Edge. Only fixed, local, synthetic samples. Fake device enabled as a second safeguard."""
from base64 import b64encode
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
import wave

from playwright.sync_api import expect, sync_playwright
from pypdf import PdfReader

from prepare_step19_6 import CACHE, ROOT
from verify_step19_3_browser import URL, open_report, submit
from verify_step19_4_inference import DEVICE, SAMPLE
from verify_step19_5_browser import EXPECTED, snapshot, journeys

SHOTS = ROOT.parent / "docs" / "step19-6"
CASES = json.loads((ROOT / "step19_6_references.json").read_text(encoding="utf8"))


def capture(page, name):
    page.wait_for_timeout(450)
    assert page.evaluate("document.body.scrollWidth <= innerWidth"), name
    page.screenshot(path=SHOTS / (name+".png"), full_page=True)


def speak(phrase):
    script = re.sub(r"\$s\.Speak\(.*\)", "$s.Speak('" + phrase.replace("'", "''") + "')", SAMPLE)
    return subprocess.check_output(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script])


def fixture(key):
    return (CACHE / (key+".wav")).read_bytes()


def paragraph():
    buffer = BytesIO()
    with wave.open(buffer, "wb") as out:
        out.setparams((1, 2, 22050, 0, "NONE", "not compressed"))
        for case in CASES[:4]:
            with wave.open(BytesIO(fixture(case["id"])), "rb") as part:
                out.writeframes(part.readframes(part.getnframes()) + bytes(5512))
    return buffer.getvalue()


def lab(page):
    page.goto(URL+"/speech-test", wait_until="networkidle")
    page.get_by_text("Test 1 of 20").wait_for()
    assert page.locator("audio").count() == 0
    page.evaluate(DEVICE, b64encode(fixture("hi01")).decode())
    page.get_by_text("Start recording").click()
    page.get_by_text("Stop recording").wait_for()
    page.wait_for_function("window.finished === true")
    page.get_by_text("Stop recording").click()
    page.locator("audio").wait_for()
    page.locator("audio").evaluate("node => {node.muted = true; return node.play()}")
    page.get_by_role("button", name="Run comparison").click()
    page.locator(".st-results article").nth(1).wait_for(timeout=190000)
    assert page.locator(".st-results dl").count() == 2
    capture(page, "comparison")
    page.get_by_text("Delete clip").click()
    expect(page.locator("audio")).to_have_count(0)
    page.get_by_text("Next", exact=True).click()
    expect(page.get_by_text("Test 2 of 20")).to_be_visible()
    page.get_by_text("Previous", exact=True).click()
    page.set_viewport_size(dict(width=390, height=844))
    page.locator("input[type=file]").set_input_files(str(CACHE / "hi01.wav"))
    page.locator("audio").wait_for()
    capture(page, "record-mobile")
    page.get_by_text("Reset test").click()
    expect(page.locator("audio")).to_have_count(0)
    page.set_viewport_size(dict(width=1360, height=930))
    capture(page, "record")
    print("Guided comparison passed", flush=True)


def dashboard(page):
    page.goto(URL+"/evaluation", wait_until="networkidle")
    expect(page.locator("[role=tab]")).to_have_count(6)
    page.locator("#ev-benchmarks").click()
    panel = page.locator(".ev-speech")
    panel.locator("table").wait_for()
    page.wait_for_timeout(650)
    expect(panel.locator(".recharts-surface").first).to_be_visible()
    panel.screenshot(path=SHOTS / "dashboard.png")
    panel.locator("select").nth(1).select_option("hinglish")
    panel.locator("select").nth(2).select_option("noisy")
    expect(panel).to_contain_text("4 runs per model")
    panel.locator("select").first.select_option("human")
    expect(panel).to_contain_text("5 runs per model")
    expect(panel).to_contain_text("Google FLEURS")
    page.set_viewport_size(dict(width=390, height=844))
    page.wait_for_timeout(550)
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    panel.screenshot(path=SHOTS / "dashboard-mobile.png")
    print("Dashboard passed", flush=True)


def record(page, audio, language, effective=None):
    count = page.locator(".citizen-message").count()
    page.evaluate(DEVICE, b64encode(audio).decode())
    page.select_option("#microphone-language", language)
    mic = page.locator(".microphone-button")
    mic.click()
    page.locator(".voice-status--recording").wait_for()
    page.wait_for_function("window.finished === true")
    with page.expect_response("**/api/v1/transcribe", timeout=96000) as reply:
        mic.click()
    assert reply.value.ok
    data = reply.value.json()
    assert data["effective_language"] == (effective or language) and data["task"] == "transcribe"
    box = page.locator("#citizen-message")
    expect(box).to_have_value(data["roman_transcript"] or data["transcript"])
    assert page.locator(".citizen-message").count() == count
    return data


def journey(browser, page):
    page.goto(URL+"/demo", wait_until="networkidle")
    page.select_option("#transcript-display", "roman")
    page.select_option("#response-language", "hinglish")
    assert page.input_value("#language-select") == "en"
    control = browser.new_page()
    control.goto(URL+"/demo", wait_until="networkidle")
    control.select_option("#response-language", "hinglish")
    turns = [
        (paragraph(), "hi", journeys["B"][0]),
        (fixture("en09"), "en", "Yes"),
        (fixture("en09"), "en", "Yes"),
        (speak("Enrolled."), "en", "enrolled"),
        (speak(journeys["D"][-1]), "en", journeys["D"][-1]),
        (speak("Correction. Our annual family income is four hundred and twenty thousand rupees "
               "instead of one hundred and fifty thousand rupees."), "en", journeys["C"][3]),
        (fixture("en09"), "en", "Yes"),
        (fixture("en16"), "en", journeys["F"][0]),
    ]
    evidence = []
    for i, (audio, lang, reference) in enumerate(turns):
        data = record(page, audio, lang)
        box = page.locator("#citizen-message")
        retried = False
        first = data
        if i == 0 and data["review_reasons"] and data["hindi_retry_model"] == "small" and data["transcript"]:
            expect(page.locator(".hindi-retry")).to_contain_text("Small")
            with page.expect_response("**/api/v1/transcribe", timeout=96000) as decoded:
                page.locator(".hindi-retry").click()
            assert decoded.value.ok
            data = decoded.value.json()
            assert data["hindi_retry"] and data["model"] == "small"
            retried = True
            if data["transcript"]:
                page.locator(".transcript-actions button").first.click(timeout=10000)
                expect(box).to_have_value(data["roman_transcript"] or data["transcript"])
        original = box.input_value()

        def tokens(text):
            return re.sub(r"[.,?!:₹।]", "", text.casefold()).replace(" rupees", "").strip()
        edited = tokens(original) != tokens(reference)
        if edited:
            box.fill(reference)
        approved = box.input_value()
        if i == 0:
            capture(page, "review")
        with page.expect_response("**/api/v1/demo/chat", timeout=95000) as received:
            box.press("Enter")
        assert received.value.request.post_data_json["message"] == approved and received.value.ok
        expect(page.locator(".assistant-message").last).to_contain_text(received.value.json()["response"])
        state = received.value.json()["journey"]
        facts = snapshot(state)
        typed = snapshot(submit(control, reference))
        assert facts == typed, (i, facts, typed)
        if i == 0:
            assert facts["facts"] == EXPECTED and not facts["confirmed"]
        if i == 4:
            assert facts["readiness"]["percentage"] == 80 and facts["service"].endswith("-a")
        if i == 5:
            assert facts["service"] is None and facts["pending"] == "income_amount"
        if i == 6:
            report = open_report(page)
            assert facts["service"].endswith("-b") and facts["facts"]["income_amount"] == 420000
            assert report["metadata"]["service_id"] == facts["service"]
            assert any(r["assessment_status"] == "HUMAN_REVIEW" for r in report["requirements"])
            assert all(r["sources"] for r in report["requirements"] + report["checklist"])
            pdf = PdfReader(BytesIO(page.pdf(prefer_css_page_size=True)))
            digits = re.sub(r"[,\s]", "", "".join(p.extract_text() for p in pdf.pages))
            assert "420000" in digits and "150000" not in digits
            page.locator(".demo-actions button").click()
        if i == 7:
            assert facts["stage"] == "authority_boundary"
        evidence.append(dict(turn=i+1, review_edit=edited, model=data["model"], mode=lang,
                             original_model=first["model"], retry=retried, original_warnings=first["review_reasons"],
                             roman_available=bool(data["roman_transcript"]), script=data["output_script"],
                             warnings=data["review_reasons"], decode_ms=data["processing_time_ms"],
                             stage=facts["stage"], service=facts["service"], readiness=facts["readiness"],
                             matches_text=True))
        print("Reviewed turn", i+1, "edit", edited, facts["stage"], flush=True)
    for tab in (control, page):
        with tab.expect_response("**/api/v1/demo/reset"):
            tab.locator(".demo-actions a").click()
    control.close()
    (ROOT / "step19_6_journey.json").write_text(json.dumps(evidence, indent=2)+"\n", encoding="utf8")


def main():
    SHOTS.mkdir(exist_ok=True)
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True, args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        for test in (lab, dashboard, journey):
            if len(sys.argv) > 1 and test.__name__ not in sys.argv[1:]:
                continue
            page = browser.new_page(viewport=dict(width=1360, height=930))
            page.on("pageerror", lambda e: errors.append(type(e).__name__))
            page.on("console", lambda msg: errors.append(msg.type) if msg.type == "error" else None)
            test(browser, page) if test == journey else test(page)
            page.close()
        browser.close()
    assert not errors, errors


if __name__ == "__main__":
    main()
