"""Isolated local Edge sessions. No microphone. Cached synthetic English WAV only."""
from io import BytesIO
import re
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

from verify_step19_3_browser import ROOT, URL, open_report, submit
from verify_step19_5_browser import snapshot, EXPECTED
from prepare_step19_6 import CACHE

SHOTS = ROOT.parent / "docs" / "step19-7a"
FIRST = "Our annual family income is Rs.1,50,000."
STUDENT = "My son studies in Class 11 and scored 78% in Class 10. " + FIRST + " I need education assistance."
CASES = dict(A=FIRST, B="Our annual family income is $1,50,000 rupees.", C=STUDENT,
             E="My family income is unknown.", F="My income certificate is missing.",
             G="Our family income is ₹25,000 per month.", H="My son scored 78% and studies in Class 11.",
             I="Mere parivaar ki saalana aay dedh lakh rupaye hai.",
             J="मेरे परिवार की सालाना आय डेढ़ लाख रुपये है।")


def capture(page, name):
    page.wait_for_timeout(400)
    page.screenshot(path=SHOTS/(name+".png"), full_page=True)


def run(browser):
    errors = []
    for key, message in CASES.items():
        page = browser.new_page(viewport=dict(width=1360, height=960))
        page.on("pageerror", lambda e: errors.append(str(e)[:80]))
        page.on("console", lambda m: errors.append(m.type) if m.type == "error" else None)
        page.goto(URL+"/demo", wait_until="networkidle")
        page.select_option("#microphone-language","hi")
        page.select_option("#transcript-display","roman")
        state = submit(page, message, {"I":"hinglish","J":"hi"}.get(key,"en"))
        result = snapshot(state)
        facts = result["facts"]
        if key in "AIJ":
            assert all(facts.get(k)==EXPECTED[k] for k in ("income_amount","income_owner","income_period")), result
        if key in "BEFH":
            assert "income_amount" not in facts
        if key == "B":
            assert "Indian rupees" in result["question"] and result["service"] is None
            capture(page,"currency")
            result = snapshot(submit(page,"Yes"))
            assert result["facts"]["income_amount"] == 150000 and "income_amount" in result["confirmed"]
        if key == "C":
            assert facts == EXPECTED, result
            submit(page,"Yes")
            assert snapshot(submit(page,"Yes"))["service"].endswith("-a")
            submit(page,"enrolled")
            update = submit(page,"Correction: our annual family income is Rs.4,20,000 instead of Rs.1,50,000.")
            assert snapshot(update)["service"] is None
            result = snapshot(submit(page,"Yes"))
            assert result["service"].endswith("-b") and result["facts"]["income_amount"] == 420000
            report = open_report(page)
            assert report["readiness"] and all(r["sources"] for r in report["requirements"])
            pdf = PdfReader(BytesIO(page.pdf(prefer_css_page_size=True)))
            text = re.sub(r"[,\s]", "", "".join(p.extract_text() for p in pdf.pages))
            assert "420000" in text and "150000" not in text
            capture(page,"corrected")
            page.locator(".demo-actions button").click()
            print("D passed", flush=True)
        if key == "F":
            assert any(o["citizen_reported_status"]=="missing" for o in state["report"]["observations"]), state["report"]["observations"]
        if key == "G":
            assert facts["income_amount"]==25000 and facts["income_period"]=="monthly"
        with page.expect_response("**/api/v1/demo/reset"):
            page.locator(".demo-actions a").click()
        page.close()
        print(key,"passed",flush=True)
    page = browser.new_page()
    page.goto(URL+"/evaluation",wait_until="networkidle")
    page.locator("#ev-benchmarks").click()
    page.locator(".ev-speech table").wait_for()
    page.goto(URL+"/speech-test",wait_until="networkidle")
    page.locator("select").filter(has=page.locator('option[value="hinglish"]')).last.select_option("en")
    page.get_by_text("Next",exact=True).click()
    page.locator("input[type=file]").set_input_files(str(CACHE/"en02.wav"))
    page.get_by_role("button",name="Run comparison").click()
    page.locator(".st-results details").nth(1).wait_for(timeout=190000)
    for detail in page.locator(".st-results summary").all():
        detail.click()
    capture(page,"lab")
    page.get_by_text("Delete clip").click()
    page.close()
    assert not errors, errors
    print("Dashboard and lab passed")


if __name__ == "__main__":
    SHOTS.mkdir(exist_ok=True)
    with sync_playwright() as p:
        run(p.chromium.launch(channel="msedge",headless=True,args=["--use-fake-device-for-media-stream"]))
