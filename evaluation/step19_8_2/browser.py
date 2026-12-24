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
from replay import URL, send

api = "http://127.0.0.1:" + sys.argv[1]
rows = json.loads((root/"step19_8/journeys.json").read_text(encoding="utf8"))
turns = next(row["turns"] for row in rows if row["id"] == "J-en-1")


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
    for text, _ in turns:
        result, _ = send(p, text)
    assert not result["public_scholarship"]
    buttons = p.locator(".answer-options button")
    expect(buttons).to_have_count(4)
    buttons.last.press("Enter")
    expect(p.locator("#citizen-message")).to_be_focused()
    result, _ = send(p, "दूसरे विकल्प बताएं")
    assert "school" in result["response"] and not result["public_scholarship"]
    result, _ = send(p, "My daughter has no income certificate")
    assert "missing" in result["response"] and result["expected_answer"]["field"] == "public_marks"
    assert not result["public_scholarship"]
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
        if pending:
            assert "81%" not in body and "64%" not in body
        else:
            assert "81%" in body and "64%" not in body
    if not pending:
        assert all(x in sheet.inner_text() for x in ("Class 12", "Class 10"))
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
    assert not resumed.value.json()["public_scholarship"]
    with sqlite3.connect(sys.argv[2]) as db:
        sid = url.split("/")[-1]
        assert db.execute("SELECT status FROM document_observations WHERE session_id=? AND name=?",
                          (sid, "income certificate")).fetchone() == ("missing",)
        recorded = dict(db.execute("SELECT field,value_json FROM citizen_facts WHERE session_id=?", (sid,)))
        assert json.loads(recorded["marks_percentage"]) == 64
        assert json.loads(recorded["previous_exam_level"]) == "Class 10"
        assert json.loads(recorded["education_level"]) == "Class 12"
        state = json.loads(db.execute("SELECT context_json FROM sessions WHERE session_id=?", (sid,)).fetchone()[0])
        assert state["marks_stage"] == "owner" and state["proposed_marks"] == 81
    db.close()
    report(p, True)
    buttons = p.locator(".answer-options button")
    with p.expect_response("**/chat") as accepted:
        buttons.first.press("Enter")
    assert accepted.value.json()["public_scholarship"]["conditions"][0]["value"] == 81
    assert any(d["document_id"] == "income certificate" and d["citizen_reported_status"] == "missing"
               for d in accepted.value.json()["public_scholarship"]["items"])
    data = accepted.value.request.post_data_json
    assert data["local_only"] and data["selection"]["value"] == "current_applicant"
    rejected(p, "sendChatMessage", data, "chat", 409)
    report(p, False)
    next_question, _ = send(p, "Actually my marks were 83%")
    data["revision"] = next_question["expected_answer"]["revision"]
    rejected(p, "sendChatMessage", data, "chat", 409)
    with p.expect_response("**/chat") as cancel:
        buttons.nth(2).press("Enter")
    assert cancel.value.json()["public_scholarship"]["conditions"][0]["value"] == 81
    send(p, "Actually my marks were 82%")
    with p.expect_response("**/chat") as separate:
        buttons.nth(1).press("Enter")
    assert separate.value.json()["expected_answer"]["field"] == "public_person"
    assert send(p, "same student")[0]["public_scholarship"]["conditions"][0]["value"] == 81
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
