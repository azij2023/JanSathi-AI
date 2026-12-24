"""Only loopback, synthetic cases and fake devices."""
import json
from time import perf_counter
import sys
from pathlib import Path
from io import BytesIO

from playwright.sync_api import sync_playwright, expect
from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify_step19_7f_browser import INITIAL, FOLLOWUP, CORRECTION, URL, send

SHOTS = HERE.parents[1] / "docs" / "step19-7f2"
START = [INITIAL, "Details sahi hain", FOLLOWUP, "West Bengal", "2025-26", "WBBSE"]
PROBES = ["My income certificate is not available", "Kya scholarship pakka milegi?",
          "Is there a scholarship for my sister?", "I am certain my income certificate is missing",
          "My income certificate expires next month", "I am not applying for renewal, this is fresh",
          "I have my admission receipt but my income certificate is missing"]


def setup(browser, errors):
    page = browser.new_page()
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(URL, wait_until="networkidle")
    page.select_option("#response-language", "hinglish")
    page.select_option("#microphone-language", "hinglish")
    page.select_option("#transcript-display", "both")
    return page


def report(page):
    with page.expect_response("**/report?language=*") as response:
        page.locator('a[href="/report"]:visible').first.click()
    page.locator(".case-sheet").wait_for()
    return response.value.json()


def baseline(browser):
    rows = []
    for probe in PROBES:
        page = setup(browser, [])
        for message in START + [probe]:
            data, _ = send(page, message)
        case = report(page)
        card = case.get("public_scholarship") or {}
        rows.append(dict(probe=probe, reply=data["response"], comparisons=card.get("comparisons"),
                         documents=card.get("documents"), route=card.get("route")))
        page.close()
    assert not (HERE / "baseline.json").exists()
    (HERE / "baseline.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2)+"\n", encoding="utf8")



def verify(browser, channel):
    errors = []
    page = setup(browser, errors)
    page.on("requestfailed", lambda r: errors.append(r.url.split("?")[0].split("/")[-1])
            if r.failure != "net::ERR_ABORTED" else None)
    shots = SHOTS
    shots.mkdir(exist_ok=True)
    timings = {}
    for text in START:
        data, elapsed = send(page, text)
        timings.setdefault("first_chat_ms", elapsed)
    future, elapsed = send(page, PROBES[4])
    timings["expiry_ms"] = elapsed
    assert future["public_scholarship"]["items"][2]["validity"] == "future"
    fresh, _ = send(page, PROBES[5])
    assert fresh["public_scholarship"]["route"] == "fresh"
    both, _ = send(page, PROBES[6])
    items = both["public_scholarship"]["items"]
    assert [i["citizen_reported_status"] for i in items[1:3]] == ["available", "missing"]
    assert items[2]["validity"] == ""
    send(page, "My marksheet expires tomorrow")
    card = page.locator(".scholarship-card")
    expect(card).to_contain_text("baad mein expire")
    assert "18 Dec" not in card.inner_text()
    for text in ["Kahan apply karna hai?", "Last date kab hai?",
                 "Mere paas aay pramaan patra nahi hai", "Aur koi option hai?", PROBES[1]]:
        data, _ = send(page, text)
    assert data["response_type"] == "authority_boundary"
    card = page.locator(".scholarship-card")
    expect(card).to_contain_text("1,50,000")
    card.screenshot(path=shots / f"{channel}-before.png")
    before = report(page)
    assert len(before["citizen_information"]) == 8
    assert "missing" in before["spoken_summary"] and "1,50,000" in before["spoken_summary"]
    pdf = PdfReader(BytesIO(page.pdf(prefer_css_page_size=True, print_background=True)))
    original = "".join("".join(p.extract_text() for p in pdf.pages).split())
    assert "1,50,000" in original and "4,20,000" not in original
    page.locator(".case-tools a").click()
    send(page, CORRECTION)
    expect(card).to_contain_text("4,20,000")
    panel = page.locator(".saved-progress")
    panel.locator(".progress-actions button").first.click()
    with page.expect_response("**/save") as save:
        panel.locator("dialog .primary").click()
    assert save.value.ok
    page.reload(wait_until="networkidle")
    panel.locator(".progress-actions button").nth(1).click()
    panel.locator("dialog .resume").click()
    with page.expect_response("**/resume") as resume:
        panel.locator("dialog .primary").click()
    assert resume.value.json()["public_scholarship"]["items"][2]["citizen_reported_status"] == "missing"
    pdfs = {}
    for lang in ("en", "hi", "hinglish"):
        page.select_option("#language-select", lang)
        start = perf_counter()
        after = report(page)
        timings[lang+"_report_ms"] = round((perf_counter()-start)*1000)
        items = after["public_scholarship"]["items"]
        assert items[0]["validity"] == "future"
        assert items[1]["citizen_reported_status"] == "available"
        assert items[2]["citizen_reported_status"] == "missing"
        current = page.locator(".case-sheet")
        expect(current).to_contain_text("4,20,000")
        expect(current).not_to_contain_text("1,50,000")
        assert "4,20,000" in after["spoken_summary"] and "1,50,000" not in after["spoken_summary"]
        start = perf_counter()
        pdf = PdfReader(BytesIO(page.pdf(prefer_css_page_size=True, print_background=True, outline=True, tagged=True)))
        timings[lang+"_pdf_ms"] = round((perf_counter()-start)*1000)
        body = "".join("".join(p.extract_text() for p in pdf.pages).split())
        uris = [str(a.get_object().get("/A", {}).get("/URI", "")) for p in pdf.pages for a in p.get("/Annots", [])]
        assert any("svmcm.wb.gov.in/page/about.php" in url for url in uris)
        assert "4,20,000" in body and "1,50,000" not in body and "Pathway" not in body
        assert all(len(p.extract_text()) > 50 for p in pdf.pages)
        if lang == "hi":
            assert any("\u0900" <= ch <= "\u097f" for ch in body)
            current.screenshot(path=shots / f"{channel}-hindi.png")
        pdfs[lang] = dict(pages=len(pdf.pages), links=len(uris))
        page.locator(".case-tools a").click()
    page.select_option("#language-select", "en")
    panel.locator(".progress-actions button").first.click()
    panel.locator("dialog article .delete").click()
    with page.expect_response("**/api/v1/sessions/*") as removed:
        panel.locator("dialog .progress-actions .delete").click()
    assert removed.value.ok
    page = setup(browser, errors)
    page.set_viewport_size({"width": 390, "height": 844})
    for text in START[:3]:
        send(page, text)
    page.locator(".answer-options button").first.press("Enter")
    expect(page.locator(".assistant-message").last).to_contain_text("academic year")
    send(page, "2026-27")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    expect(page.locator(".scholarship-card")).not_to_contain_text("₹")
    page.locator(".scholarship-card").screenshot(path=shots / f"{channel}-mobile.png")
    send(page, PROBES[2])
    expect(page.locator(".answer-options button")).to_have_count(2)
    page.locator(".answer-options").screenshot(path=shots / f"{channel}-student.png")
    expect(page.locator(".scholarship-card")).to_have_count(0)
    # Simulate a server mode change on a different browser profile.
    other = setup(browser, errors)
    for text in START:
        send(other, text)
    expect(other.locator(".scholarship-card")).to_contain_text("1,50,000")
    other.route("**/api/v1/citizen-context", lambda route: route.fulfill(
        json={"mode": "competition", "version": None}))
    other.evaluate("window.dispatchEvent(new Event('focus'))")
    expect(other.locator(".scholarship-card")).to_have_count(0)
    assert not errors, errors
    print(channel, pdfs, flush=True)
    (HERE / f"{channel}.json").write_text(json.dumps(dict(timings=timings, pdfs=pdfs, errors=errors, initial_pdf=True, simulated_mode_clear=True),indent=2)+"\n",encoding="utf8")


def voice(browser):
    from verify_step19_6_browser import record, fixture
    page = setup(browser, [])
    page.select_option("#transcript-display", "roman")
    raw = record(page, fixture("hi01"), "hinglish", "hi")
    assert raw["model"] == "indic_multi_rnnt"
    # Explicitly edit the recognized draft before submitting a synthetic profile.
    for text in START + [PROBES[0]]:
        send(page, text)
    page.select_option("#language-select", "hi")
    case = report(page)
    assert "नहीं है" in case["spoken_summary"]
    print(raw["model"], raw["processing_time_ms"], "reviewed draft and Hindi report passed")


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=sys.argv[1], args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        if "baseline" in sys.argv:
            baseline(browser)
        elif "voice" in sys.argv:
            voice(browser)
        else:
            verify(browser, sys.argv[1])
        browser.close()
