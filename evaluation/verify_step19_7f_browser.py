"""Verify the citizen site and print output with disposable browser profiles."""
import json
import sys
from io import BytesIO
from pathlib import Path
from time import perf_counter

from playwright.sync_api import expect, sync_playwright
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "docs" / "step19-7f"
URL = "http://127.0.0.1:5173"
INITIAL = ("Mera beta gyarahvin kaksha mein padhta hai mera parivaar ki saalana aay dedh lakh rupaye hai "
           "mera beta ko dasvin mein athattar pratishat ank mile hai mujhe uski padhai ke liye aarthik sahayata chahiye")
FOLLOWUP = "Usamedal ye koee scholarship hai yaa nahi"
CORRECTION = "Actually meri family ki saalana income dedh lakh nahi chaar lakh bees hazaar rupaye hai."


def send(page, text):
    start = perf_counter()
    page.locator("#citizen-message").fill(text)
    with page.expect_response("**/api/v1/chat") as result:
        page.locator("#citizen-message").press("Enter")
    assert result.value.ok, result.value.status
    assert result.value.request.post_data_json["local_only"] is True
    data = result.value.json()
    expect(page.locator(".assistant-message").last).to_contain_text(data["response"])
    return data, round((perf_counter() - start) * 1000, 1)


def main(channel):
    baseline = channel == "baseline"
    speech = channel == "speech"
    SHOTS.mkdir(exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome" if baseline or speech else channel,
            args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(URL)
        if speech:
            from verify_step19_6_browser import fixture, record
            page.select_option("#transcript-display", "roman")
            data = []
            for sample, lang, effective in (("en01", "en", "en"), ("hi01", "hi", "hi"), ("hi02", "hinglish", "hi")):
                decoded = record(page, fixture(sample), lang, effective)
                data.append({k: decoded[k] for k in ("model", "processing_time_ms", "audio_duration_seconds",
                                                    "effective_language")})
                page.locator(".voice-retry-button").click()
                expect(page.locator("#citizen-message")).to_have_value("")
            assert not errors, errors
            print(json.dumps(data))
            browser.close()
            return
        page.select_option("#response-language", "hinglish")
        first, first_ms = send(page, INITIAL)
        confirm, _ = send(page, "Details sahi hain")
        follow, follow_ms = send(page, FOLLOWUP)
        if baseline:
            assert follow["response"] == first["response"]
            print(json.dumps({"same_summary": True, "response_type": follow["response_type"],
                              "confirm_type": confirm["response_type"], "follow_ms": follow_ms}))
            browser.close()
            return
        assert follow["response_type"] == "public_scholarship"
        assert follow["expected_answer"]["field"] == "public_domicile"
        with page.expect_response("**/api/v1/chat") as selected:
            page.locator(".answer-options").get_by_role("button", name="West Bengal", exact=True).press("Enter")
        assert selected.value.ok and selected.value.json()["expected_answer"]["field"] == "public_year"
        send(page, "2025-26")
        send(page, "WBBSE")
        missing, _ = send(page, "Mere paas aay pramaan patra nahi hai")
        assert "nahi hai" in " ".join(missing["public_scholarship"]["documents"])
        card = page.locator(".scholarship-card")
        expect(card).to_contain_text("₹1,50,000")
        assert card.locator('a[href^="https://svmcm.wb.gov.in/"]').count() == 4
        card.screenshot(path=SHOTS / f"{channel}-scholarship.png")
        after, _ = send(page, CORRECTION)
        assert "₹4,20,000" in " ".join(after["public_scholarship"]["comparisons"])
        expect(card).not_to_contain_text("₹1,50,000")
        page.locator('a[href="/report"]:visible').first.click()
        report = page.locator(".case-sheet")
        expect(report.locator(".scholarship-card")).to_contain_text("₹4,20,000")
        expect(report).not_to_contain_text("₹1,50,000")
        pdf = PdfReader(BytesIO(page.pdf(print_background=True, prefer_css_page_size=True, tagged=True, outline=True)))
        body = " ".join(p.extract_text() for p in pdf.pages)
        assert "4,20,000" in body and "1,50,000" not in body and "2025-26" in body
        assert any("/Annots" in p for p in pdf.pages)
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        report.locator(".scholarship-card").screenshot(path=SHOTS / f"{channel}-corrected.png")
        for route, selector in (("/demo", ".demo-actions, .demo-start"), ("/speech-test", "input[type=file]")):
            page.goto(URL + route)
            expect(page.locator(selector).first).to_be_visible()
        page.goto(URL + "/evaluation")
        expect(page.get_by_role("tabpanel")).to_contain_text("Synthetic workflow replays")
        assert not errors, errors
        print(json.dumps({"first_ms": first_ms, "follow_ms": follow_ms, "pdf_pages": len(pdf.pages),
                          "link_count": 4, "page_errors": len(errors)}))
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1])
