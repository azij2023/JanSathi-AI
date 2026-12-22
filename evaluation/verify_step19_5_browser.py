"""Run against the isolated local demo with Groq disabled. Edge never uses a real microphone."""
from base64 import b64encode
from io import BytesIO
import json
import re
import subprocess

from playwright.sync_api import expect, sync_playwright
from pypdf import PdfReader

from verify_step19_3_browser import ROOT, URL, open_report, submit
from verify_step19_4_inference import DEVICE, SAMPLE

# Replay exactly the original synthetic messages recorded at d48d497.
before = json.loads((ROOT / "step19_5_before.json").read_text(encoding="utf8"))
journeys = {key: [turn["message"] for turn in turns] for key, turns in before["scenarios"].items()}
hi, roman = journeys["A"][0], journeys["B"][0]


def snapshot(state):
    report = state["report"]
    rows = report["citizen_information"]
    return dict(
        facts={r["field"]: r["value"] for r in rows if r["value"] is not None},
        confirmed=[r["field"] for r in rows if r["status"] == "confirmed"],
        service=report["metadata"]["service_id"],
        stage=state["current_stage"], pending=state["pending_field"], question=state["question"],
        readiness=report["readiness"] and report["readiness"]["document_readiness"],
    )


SHOTS = ROOT.parent / "docs" / "step19-5"
EXPECTED = dict(education_level="Class 11", previous_exam_level="Class 10", marks_percentage=78,
                income_amount=150000, income_period="annual", income_owner="family", beneficiary="son")


def capture(page, key):
    page.evaluate("window.scrollTo(0,0)")
    page.wait_for_timeout(350)
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    page.screenshot(path=SHOTS / (key + ".png"), full_page=key not in "CD")


def text_case(page, key):
    history = []
    for msg in journeys[key]:
        state = submit(page, msg)
        history.append(dict(message=msg, **snapshot(state)))
    final = history[-1]
    if key in "AB":
        assert final["facts"] == EXPECTED and final["pending"] == "income_amount", final
    elif key in "CD":
        report = open_report(page)
        assert report["metadata"]["service_id"] == final["service"]
        assert report["citizen_information"] == state["report"]["citizen_information"]
        pdf = PdfReader(BytesIO(page.pdf(prefer_css_page_size=True, print_background=True)))
        pages = [p.extract_text() for p in pdf.pages]
        assert all("FICTIONAL" in text for text in pages)
        digits = re.sub(r"[,\s]", "", " ".join(pages))
        if key == "C":
            assert history[2]["pending"] == "student_status" and history[2]["service"].endswith("-a")
            assert history[3]["service"] is None and history[3]["pending"] == "income_amount"
            assert "income_amount" not in history[3]["confirmed"] and "income_amount" in final["confirmed"]
            assert final["facts"] == {**EXPECTED, "income_amount": 420000}
            assert final["service"].endswith("-b") and final["pending"] == "student_status"
            assert "420000" in digits and "150000" not in digits, digits[:700]
        else:
            assert final["readiness"]["percentage"] == 80 and final["readiness"]["numerator"] == 4
            assert final["readiness"]["denominator"] == 5
            assert any("income" in d["document_id"] and d["fulfilment_status"] == "MISSING" for d in report["checklist"])
        final["printed_pages"] = len(pages)
    else:
        assert not final["service"] and not state["candidates"]
        assert final["stage"] == ("knowledge_unavailable" if key == "E" else "authority_boundary"), final
    capture(page, key)
    return history


def language_case(page):
    # Only the Hindi display UI receives a stub. The edited text goes to the real demo workflow.
    page.select_option("#microphone-language", "hi")
    page.select_option("#response-language", "hinglish")
    page.select_option("#transcript-display", "roman")
    assert page.input_value("#language-select") == "en"
    page.route("**/api/v1/transcribe", lambda route: route.fulfill(json=dict(
        success=True, transcript=hi, roman_transcript=roman, detected_language=None, requested_language="hi",
        effective_language="hi", output_script="Devanagari", task="transcribe", hindi_retry=False, review_reasons=[],
        audio_duration_seconds=1, processing_time_ms=1, speech_detected=True, model="fixture", language_probability=None)))
    mic = page.locator(".microphone-button")
    mic.click()
    page.locator(".voice-status--recording").wait_for()
    page.wait_for_timeout(750)
    mic.click()
    box = page.locator("#citizen-message")
    expect(box).to_have_value(roman)
    assert not page.locator(".citizen-message").count()
    page.select_option("#transcript-display", "original")
    expect(box).to_have_value(hi)
    page.select_option("#transcript-display", "both")
    expect(box).to_have_value(roman)
    expect(page.locator(".transcript-reference p")).to_have_text(hi)
    capture(page, "G")
    edited = roman.replace("athattar", "82")
    box.fill(edited)
    page.select_option("#transcript-display", "roman")
    page.select_option("#transcript-display", "original")
    expect(box).to_have_value(edited)
    with page.expect_response("**/api/v1/demo/chat") as response:
        box.press("Enter")
    request = response.value.request.post_data_json
    assert request["message"] == edited and request["language"] == "hinglish"
    assert snapshot(response.value.json()["journey"])["facts"]["marks_percentage"] == 82
    expect(page.locator(".assistant-message").last).to_contain_text(response.value.json()["response"])
    page.select_option("#microphone-language", "en")
    page.select_option("#response-language", "en")
    first = snapshot(submit(page, "Yes"))
    second = snapshot(submit(page, "हाँ", "hi"))
    assert "income_amount" in first["confirmed"] and set(first["confirmed"]) <= set(second["confirmed"])
    assert second["facts"] == {**EXPECTED, "marks_percentage": 82}
    page.set_viewport_size(dict(width=390, height=844))
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    return dict(display_fixture=True, submitted_language=request["language"], after_switch=second)


def speech_case(page):
    audio = subprocess.check_output(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", SAMPLE])
    page.evaluate(DEVICE, b64encode(audio).decode("ascii"))
    page.select_option("#microphone-language", "en")
    mic = page.locator(".microphone-button")
    mic.click()
    page.locator(".voice-status--recording").wait_for()
    page.wait_for_function("window.finished === true")
    with page.expect_response("**/api/v1/transcribe", timeout=95000) as response:
        mic.click()
    data = response.value.json()
    assert response.value.ok and data["model"] == "base" and data["outcome"] == "transcribed", data
    assert data["requested_language"] == data["effective_language"] == "en"
    box = page.locator("#citizen-message")
    expect(box).to_have_value(data["transcript"])
    assert data["signal"]["duration"] > 6 and data["signal"]["rms"] > 0
    assert "150000" in data["transcript"].replace(",", "") and "11" in data["transcript"]
    page.locator(".recognition-details summary").click()
    capture(page, "H")
    box.fill("Reviewed locally")
    assert not page.locator(".citizen-message").count()
    return dict(synthetic_english=True, capture=page.locator(".recognition-details dl").inner_text(),
                **{k: data[k] for k in ("signal", "outcome", "model", "review_reasons", "retained_seconds",
                                       "effective_language", "processing_time_ms")})


def main():
    SHOTS.mkdir(exist_ok=True)
    results, errors = {}, []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True,
            args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        for key in "ABCDEFGH":
            page = browser.new_page(viewport=dict(width=1440, height=1100))
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(URL + "/demo", wait_until="networkidle")
            try:
                results[key] = (text_case(page, key) if key in journeys else
                                language_case(page) if key == "G" else speech_case(page))
                print("Edge", key, "passed", flush=True)
            finally:
                if not page.locator(".demo-actions button").is_disabled():
                    with page.expect_response("**/api/v1/demo/reset"):
                        page.locator(".demo-actions a").click()
                page.close()
        browser.close()
    assert not errors, errors
    (ROOT / "step19_5_after.json").write_text(json.dumps(dict(browser="Edge", synthetic=True, scenarios=results),
        ensure_ascii=False, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
