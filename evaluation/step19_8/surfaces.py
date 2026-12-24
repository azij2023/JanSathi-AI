"""Repeat the four incident inputs with save, resume, print and explicit continuation."""
from io import BytesIO
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright, expect
from pypdf import PdfReader

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"pre19_8_audit"))
from replay import START, URL, send


def probe(browser, text, year):
    p = browser.new_page()
    p.goto(URL)
    p.select_option("#language-select","en")
    p.select_option("#response-language","hinglish")
    for msg in START:
        send(p,msg)
    data,_ = send(p,text)
    assert data["expected_answer"]["field"] == ("public_inquiry" if year else "public_person")
    expect(p.locator(".scholarship-card")).to_have_count(0)
    panel = p.locator(".saved-progress")
    panel.locator(".progress-actions button").first.click()
    with p.expect_response("**/save") as result:
        panel.locator("dialog .primary").click()
    assert result.value.ok
    p.reload(wait_until="networkidle")
    panel.locator(".progress-actions button").nth(1).click()
    panel.locator("dialog .resume").click()
    with p.expect_response("**/resume") as result:
        panel.locator("dialog .primary").click()
    assert not result.value.json()["public_scholarship"]
    with p.expect_response("**/report?language=*") as response:
        p.locator('a[href="/report"]:visible').first.click()
    sheet = p.locator(".case-sheet")
    sheet.wait_for()
    pdf = PdfReader(BytesIO(p.pdf(prefer_css_page_size=True)))
    for body in (sheet.inner_text(), response.value.json()["spoken_summary"],
                 " ".join(page.extract_text() for page in pdf.pages)):
        assert all(x not in body for x in ("78%","1,50,000","2025-26","2,50,000"))
        if year:
            assert "2026-27" in body
    p.locator(".case-tools a").click()
    with p.expect_response("**/chat") as result:
        p.locator(".answer-options button").last.press("Enter")
    assert "78%" in str(result.value.json()["public_scholarship"])
    panel.locator(".progress-actions button").first.click()
    panel.locator("dialog article .delete").click()
    with p.expect_response("**/api/v1/sessions/*") as removed:
        panel.locator("dialog .progress-actions .delete").click()
    assert removed.value.ok
    p.context.close()


with sync_playwright() as pw:
    for channel in ("chrome","msedge"):
        b = pw.chromium.launch(channel=channel,args=["--use-fake-device-for-media-stream"])
        for n,text in enumerate(("Can my wife apply for this scholarship?",
                                 "Mere dost ke bete ko scholarship chahiye",
                                 "It is for my two kids","Is it possible to apply in 2026-2027?")):
            probe(b,text,n==3)
            print(channel,n,flush=True)
        b.close()
