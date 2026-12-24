"""Browser evidence using only the existing authorized synthetic fixtures."""
from base64 import b64encode
import json
from pathlib import Path
import sys
from time import perf_counter
from playwright.sync_api import sync_playwright, expect

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/"pre19_8_audit"))
from replay import URL, START, send
import verify_step19_6_browser as voice

expected = dict(support_requested="Education expenses", beneficiary="son", education_level="Class 11",
                previous_exam_level="Class 10", marks_percentage=78, income_amount=150000,
                income_period="annual", income_owner="family")
out = Path(sys.argv[1])
assert not out.exists()
runs = []


def save():
    out.write_text(json.dumps(runs, ensure_ascii=False, indent=1), encoding="utf8")


def capture(p, clip, run):
    start = perf_counter()
    row = {"clip":clip}
    run["captures"].append(row)
    save()
    if clip == "retry":
        with p.expect_response("**/api/v1/transcribe", timeout=96000) as res:
            p.locator(".english-retry").click(timeout=6000)
        result = res.value.json()
    else:
        # Only the decoded buffer is connected to the media stream. Never fall
        # back to the browser's default media source.
        p.evaluate(voice.DEVICE, b64encode(voice.fixture(clip)).decode())
        assert p.evaluate("String(navigator.mediaDevices.getUserMedia).includes('createMediaStreamDestination')")
        p.select_option("#microphone-language", "hinglish")
        mic = p.locator(".microphone-button")
        mic.click()
        p.locator(".voice-status--recording").wait_for()
        p.wait_for_function("window.finished === true")
        with p.expect_response("**/api/v1/transcribe", timeout=96000) as res:
            mic.click()
        assert res.value.ok
        result = res.value.json()
    row.update({k:result.get(k) for k in ("transcript","roman_transcript","model","processing_time_ms","fallback_reason")})
    row["elapsed_ms"] = round(1000*(perf_counter()-start))
    save()
    if clip == "retry":
        p.locator(".transcript-actions button").last.click()
        run["assistance"].append("discarded enrollment retry")
        return
    box = p.locator("#citizen-message")
    expect(box).to_have_value(result["roman_transcript"] or result["transcript"])
    draft = box.input_value()
    if clip == "d19_1":
        return
    with p.expect_response("**/api/v1/chat") as reply:
        box.press("Enter")
    sent = reply.value.request.post_data_json
    assert reply.value.ok and sent["local_only"] and sent["message"] == draft
    response = reply.value.json()
    expect(p.locator(".assistant-message").last).to_contain_text(response["response"])
    row.update(sent=draft, field=(response.get("expected_answer") or {}).get("field"), reply=response["response"])
    save()
    return response


def outcome(p):
    p.select_option("#response-language","en")
    with p.expect_response("**/report?language=*") as report:
        p.locator('a[href="/report"]:visible').first.click()
    p.locator(".case-sheet").wait_for()
    data = report.value.json()
    facts = {x["field"]:x["value"] for x in data["citizen_information"]}
    card = data.get("public_scholarship") or {}
    status = next((x["citizen_reported_status"] for x in card.get("items",[])
                   if x["document_id"]=="income certificate"), None)
    visible = p.locator(".scholarship-card h4 + p").all_inner_texts()
    body = p.locator(".case-sheet").inner_text().lower()
    speech = data["spoken_summary"].lower()
    checks = dict(profile=facts==expected, status=status=="missing",
                  rendered=all(x in body for x in ("class 11","class 10","78%","1,50,000","family","annual","son","education expenses")),
                  action=any("school" in x.lower() and ("proof" in x.lower() or "certificate" in x.lower()) for x in visible),
                  spoken="income certificate" in speech and "missing" in speech and "school" in speech)
    p.locator(".case-tools a").click()
    checks["specific"] = ("income certificate" in card.get("next_action","").lower()
                          and "missing" in card["next_action"].lower()
                          and "school" in card["next_action"].lower())
    return dict(facts=facts, status=status, visible=visible, speech=speech, checks=checks, complete=all(checks.values()))


def exercise(b, mode):
    p = b.new_page()
    run = dict(mode=mode, captures=[], assistance=[])
    runs.append(run)
    start = perf_counter()
    try:
        p.goto(URL)
        for control, value in [("language-select","en"), ("response-language","hinglish"),
                               ("transcript-display","both"), ("microphone-language","hinglish")]:
            p.select_option("#"+control, value)
        if mode == "sequential":
            for clip in ("hi01","hi02","hi03","hi04"):
                capture(p,clip,run)
        else:
            for text in START:
                send(p,text)
            run["assistance"].append("six typed setup turns")
        answer = capture(p, "hi05", run)
        run["first_field"] = (answer.get("expected_answer") or {}).get("field")
        run["first"] = outcome(p)
        run["first_ms"] = round(1000*(perf_counter()-start))
        save()
        if mode == "sequential":
            # Separate retry probe after scoring, without sending a guessed answer.
            p.select_option("#response-language","hinglish")
            capture(p,"d19_1",run)
            if p.locator(".english-retry").count():
                capture(p,"retry",run)
            else:
                run["retry_blocker"] = "Current question does not offer English retry"
                # Isolate the retry with the same typed opening used by the historical runner.
                p.context.close()
                p = b.new_page()
                p.goto(URL)
                p.select_option("#response-language","hinglish")
                p.select_option("#transcript-display","both")
                send(p, START[0])
                run["assistance"].append("separate typed opening for enrollment retry after scoring")
                capture(p,"d19_1",run)
                capture(p,"retry",run)
        elif not run["first"]["complete"]:
            opts = (answer.get("expected_answer") or {}).get("options", [])
            # Only the simulated speaker knows which document is missing.
            values = [x["value"] for x in opts]
            if "confirm_missing_income" in values:
                with p.expect_response("**/chat") as res:
                    p.locator(".answer-options button").nth(values.index("confirm_missing_income")).press("Enter")
                assert res.value.ok and res.value.request.post_data_json["local_only"]
                run["assistance"].append("keyboard confirmation of missing income proof")
                run["button"] = outcome(p)
                save()
            if not run.get("button",{}).get("complete"):
                run["assistance"].append("typed explicit missing income certificate")
                send(p, "My family income certificate is missing")
                run["typed"] = outcome(p)
    except Exception as exc:
        run["error"] = type(exc).__name__
        print(mode,type(exc).__name__,exc.__traceback__.tb_lineno)
    finally:
        run["elapsed_ms"] = round(1000*(perf_counter()-start))
        save()
        p.context.close()


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome",args=["--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
    for mode in ("sequential","assisted"):
        exercise(browser,mode)
    browser.close()
for r in runs:
    print(r["mode"], {k:v["complete"] for k,v in r.items() if k in ("first","button","typed")})
if any("error" in r for r in runs):
    sys.exit(1)
# A completed capture or a successful typed recovery cannot pass voice-only.
if not runs[0]["first"]["complete"]:
    sys.exit(2)
