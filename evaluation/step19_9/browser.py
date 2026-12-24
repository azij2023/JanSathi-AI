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
UNCLEAR = "Mere paas haaee pramaan patra nahi hai"


def save(browser):
    p = browser.new_page()
    p.set_default_timeout(45000)
    p.add_init_script("""const open = XMLHttpRequest.prototype.open;
        XMLHttpRequest.prototype.open = function(method, url, ...args) {
          return open.call(this, method, String(url).replace('http://127.0.0.1:8000','""" + api + """'), ...args)
        };""")
    p.goto(URL)
    p.select_option("#language-select", "en")
    p.select_option("#response-language", "en")
    for text in START:
        send(p, text)
    p.set_viewport_size(dict(width=390, height=844))
    result, _ = send(p, UNCLEAR)
    assert result["expected_answer"]["field"] == "public_certificate"
    assert result["expected_answer"]["options"][0]["value"] == "confirm_missing_income"
    assert p.evaluate("document.body.scrollWidth <= innerWidth")
    panel = p.locator(".saved-progress")
    panel.locator(".progress-actions button").first.click()
    with p.expect_response("**/save") as saved:
        panel.locator("dialog .primary").click()
    assert saved.value.ok and saved.value.url.startswith(api+"/")
    return p, api + "/api/v1/sessions/" + result["session_id"], saved.value.json()


def report(p, pending):
    with p.expect_response("**/report?language=*") as res:
        p.locator('a[href="/report"]:visible').first.click()
    sheet = p.locator(".case-sheet")
    sheet.wait_for()
    pdf = PdfReader(BytesIO(p.pdf(prefer_css_page_size=True)))
    for body in (sheet.inner_text(), res.value.json()["spoken_summary"],
                 " ".join(page.extract_text() for page in pdf.pages)):
        assert "78%" in body
        if pending:
            assert "income certificate · missing" not in body.lower()
        else:
            assert all(x in body.lower() for x in ("income certificate", "missing", "school"))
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
    assert resumed.value.json()["expected_answer"]["field"] == "public_certificate"
    with sqlite3.connect(sys.argv[2]) as db:
        sid = url.split("/")[-1]
        assert not db.execute("SELECT status FROM document_observations WHERE session_id=?", (sid,)).fetchall()
        state = json.loads(db.execute("SELECT context_json FROM sessions WHERE session_id=?", (sid,)).fetchone()[0])
        assert state["certificate_stage"] == "missing_income"
    db.close()
    report(p, True)
    buttons = p.locator(".answer-options button")
    expect(buttons.first).to_contain_text("missing")
    with p.expect_response("**/chat") as accepted:
        buttons.first.press("Enter")
    data = accepted.value.request.post_data_json
    assert data["local_only"] and data["selection"]["value"] == "confirm_missing_income"
    assert accepted.value.json()["expected_answer"]["field"] == "public_route"
    rejected(p, "sendChatMessage", data, "chat", 409)
    report(p, False)
    p.select_option("#response-language", "hi")
    next_question, _ = send(p, "मेरे पास हाई प्रमाण पत्र है")
    data["revision"] = next_question["expected_answer"]["revision"]
    rejected(p, "sendChatMessage", data, "chat", 409)
    expect(buttons.last).to_contain_text("रद्द")
    with p.expect_response("**/chat") as cancel:
        buttons.last.press("Enter")
    assert cancel.value.json()["expected_answer"]["field"] == "public_route"
    assert any(x["document_id"] == "income certificate" and x["citizen_reported_status"] == "missing"
               for x in cancel.value.json()["public_scholarship"]["items"])
    changed, _ = send(p, "I have now received my income certificate")
    assert any(x["document_id"] == "income certificate" and x["citizen_reported_status"] == "available"
               for x in changed["public_scholarship"]["items"])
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
