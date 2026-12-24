"""Use only authorized local synthetic fixtures through the simulated input device."""
from pathlib import Path
from time import perf_counter as clock
import json
import sys
from playwright.sync_api import sync_playwright

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"pre19_8_audit"))
from replay import START, URL, send
import verify_step19_6_browser as voice
from step19_7f2.browser import report

out = Path(sys.argv[1])
assert not out.exists()
data = {"attempts":[], "edited":[], "buttons":[]}


def save():
    out.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")


def capture(key):
    started = clock()
    attempt = {"clip":key}
    data["attempts"].append(attempt)
    try:
        if key == "en-retry":
            with page.expect_response("**/api/v1/transcribe",timeout=96000) as r:
                page.locator(".english-retry").click(timeout=5000)
            result = r.value.json()
        else:
            result = voice.record(page,voice.fixture(key),"hinglish","hi")
        for name in ("transcript","roman_transcript","model","processing_time_ms","effective_language","fallback_reason"):
            attempt[name] = result.get(name)
    except Exception as exc:
        attempt["error"] = type(exc).__name__
        raise
    finally:
        attempt["elapsed_ms"] = round(1000*(clock()-started))
        save()


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome",args=["--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
    page = browser.new_page()
    page.goto(URL)
    page.select_option("#language-select","en")
    page.select_option("#response-language","hinglish")
    page.select_option("#transcript-display","both")
    field = page.locator("#citizen-message")
    start = clock()
    for key in ("hi01","hi02","hi03","hi04"):
        capture(key)
        field.fill("")
    send(page,START[0])
    data["edited"].append("Combined four clips into the typed original opening")
    capture("d19_1")
    capture("en-retry")
    page.locator(".transcript-actions button").last.click()
    data["buttons"].append("Discarded retry pending clarification")
    for t in START[1:]:
        send(page,t)
    capture("hi05")
    draft = field.input_value()
    msg = draft if "nahi" in draft.lower() and "pramaan" in draft.lower() else "Mere paas aay pramaan patra nahi hai"
    if msg != draft:
        data["edited"].append("Missing certificate manually clarified")
    send(page,msg)
    page.select_option("#response-language","en")
    reply,_ = send(page,"What should I do next?")
    r = report(page)
    data.update(facts=len(r["citizen_information"]),missing="missing" in r["spoken_summary"],
                next_step=reply["response"],elapsed_ms=round(1000*(clock()-start)))
    save()
    browser.close()
