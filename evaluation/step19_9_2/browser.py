"""Child of restart.py. Redirect only the local backend port."""
from io import BytesIO
import json
from pathlib import Path
import sqlite3
import sys
from playwright.sync_api import sync_playwright, expect
from pypdf import PdfReader

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/"pre19_8_audit"))
from replay import URL, START, send

api = "http://127.0.0.1:" + sys.argv[1]
data = json.loads((root/"step19_9_2/cases.json").read_text(encoding="utf8"))


def chat(p, text, external=True):
    with p.expect_response("**/api/v1/chat") as res:
        p.locator("#citizen-message").fill(text)
        p.locator("#citizen-message").press("Enter")
    assert res.value.ok
    body = res.value.request.post_data_json
    assert body["message"] == text and body["local_only"] != external
    d = res.value.json()
    expect(p.locator(".assistant-message").last).to_contain_text(d["response"])
    return d


def save(browser):
    p = browser.new_page()
    p.set_default_timeout(45000)
    p.add_init_script("""const open = XMLHttpRequest.prototype.open;
        XMLHttpRequest.prototype.open = function(method, url, ...args) {
          return open.call(this, method, String(url).replace('http://127.0.0.1:8000','""" + api + """'), ...args)
        };""")
    p.goto(URL)
    p.select_option("#language-select", "en")
    p.select_option("#response-language", "hinglish")
    p.select_option("#transcript-display", "both")
    p.set_viewport_size(dict(width=390,height=844))
    consent = p.locator(".synthetic-consent input")
    expect(consent).not_to_be_checked()
    consent.check()
    result = chat(p,data["paragraphs"][0])
    assert result["processing_route"] == "simulated"
    assert result["expected_answer"]["field"] == "semantic_review"
    assert all(x in result["response"] for x in ("Class 11","Class 10","78%","1,80,000"))
    assert p.evaluate("document.body.scrollWidth <= innerWidth")
    chat(p,"11")
    assert chat(p,"Haan, sahi hai")["expected_answer"]["field"] == "public_domicile"
    for text in data["follow"][2:5]:
        chat(p,text)
    report(p,True)
    p.select_option("#response-language","hinglish")
    result = chat(p,data["extra"][0])
    assert result["expected_answer"]["field"] == "semantic_review"
    panel = p.locator(".saved-progress")
    panel.locator(".progress-actions button").first.click()
    with p.expect_response("**/save") as saved:
        panel.locator("dialog .primary").click()
    assert saved.value.ok and saved.value.url.startswith(api+"/")
    return p, api + "/api/v1/sessions/" + result["session_id"], saved.value.json()


def report(p, pending):
    p.select_option("#response-language","en")
    with p.expect_response("**/report?language=*") as res:
        p.locator('a[href="/report"]:visible').first.click()
    sheet = p.locator(".case-sheet")
    sheet.wait_for()
    data = res.value.json()
    assert len(data["citizen_information"]) == 8
    assert "school" in data["public_scholarship"]["next_action"].lower()
    assert "missing" in data["spoken_summary"].lower()
    if pending:
        assert "income certificate" in data["public_scholarship"]["next_action"].lower()
    pdf = PdfReader(BytesIO(p.pdf(prefer_css_page_size=True)))
    for body in (sheet.inner_text(), res.value.json()["spoken_summary"],
                 " ".join(page.extract_text() for page in pdf.pages)):
        assert "78%" in body
        numbers = body.replace(",", "")
        assert ("180000" if pending else "420000") in numbers
        assert ("420000" if pending else "180000") not in numbers
    p.locator(".case-tools a").click()


def rejected(p, method, payload, suffix, expected):
    with p.expect_response("**/"+suffix) as response:
        p.evaluate("""async ([method, payload]) => {
            const client = await import('/src/services/api.js')
            await client[method](payload).catch(() => {})
        }""", [method, payload])
    assert response.value.url.startswith(api+"/") and response.value.status == expected, response.value.status


def check(browser, record):
    p, url, saved = record
    other = browser.new_context()
    assert other.request.post(url + "/resume").status == 404
    other.close()
    panel = p.locator(".saved-progress")
    p.reload(wait_until="networkidle")
    panel.locator(".progress-actions button").nth(1).click()
    panel.locator("dialog .resume").click()
    with p.expect_response("**/resume") as resumed:
        panel.locator("dialog .primary").click()
    assert resumed.value.json()["expected_answer"]["field"] == "semantic_review"
    consent = p.locator(".synthetic-consent input")
    expect(consent).not_to_be_checked()
    report(p, True)
    buttons = p.locator(".answer-options button")
    with p.expect_response("**/chat") as accepted:
        buttons.first.press("Enter")
    payload = accepted.value.request.post_data_json
    assert payload["local_only"] and payload["selection"]["value"] == "confirm_details"
    assert accepted.value.json()["processing_route"] == "local_review"
    rejected(p, "sendChatMessage", payload, "chat", 409)
    report(p, False)
    consent.check()
    other = chat(p, data["extra"][7])
    assert other["processing_reason"] == "timeout"
    payload["revision"] = other["expected_answer"]["revision"] if other.get("expected_answer") else int(payload["revision"])+2
    rejected(p, "sendChatMessage", payload, "chat", 409)
    consent.uncheck()
    chat(p, "Last date kab hai?", False)
    report(p, False)
    panel.locator(".progress-actions button").first.click()
    panel.locator("dialog article .delete").click()
    with p.expect_response("**/api/v1/sessions/*") as removed:
        panel.locator("dialog .progress-actions .delete").click()
    assert removed.value.ok
    rejected(p, "resumeSession", url.split("/")[-1], "resume", 404)
    p.context.close()


with sync_playwright() as pw:
    assert input() == "ready"
    browsers = [pw.chromium.launch(channel=ch, args=["--use-fake-device-for-media-stream"])
                for ch in ("chrome", "msedge")]
    records = [save(b) for b in browsers]
    print("saved", flush=True)
    assert input() == "ready"
    for b, record in zip(browsers, records):
        check(b, record)
    expired = [save(b) for b in browsers]
    with sqlite3.connect(sys.argv[2]) as db:
        db.execute("UPDATE sessions SET expires_at='2000-01-01T00:00:00+00:00'")
    db.close()
    for p, url, _ in expired:
        rejected(p, "resumeSession", url.split("/")[-1], "resume", 404)
    for b in browsers:
        b.close()
    print("verified", flush=True)
