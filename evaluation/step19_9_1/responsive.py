"""Browser evidence using only the existing authorized synthetic fixtures."""
from base64 import b64encode
import json
from pathlib import Path
import sys
from time import perf_counter
from playwright.sync_api import sync_playwright, expect

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/"pre19_8_audit"))
from replay import URL, START, CORRECTION, send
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
    # Only the decoded buffer is connected to the media stream. Never fall
    # back to the browser's default media source.
    p.evaluate(voice.DEVICE, b64encode(voice.fixture(clip)).decode())
    assert p.evaluate("String(navigator.mediaDevices.getUserMedia).includes('createMediaStreamDestination')")
    p.select_option("#microphone-language", "en" if clip == "en09" else "hinglish")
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
    if not result["transcript"]:
        row.update(raw_exact=False, roman_exact=False, failure="empty transcript, no send")
        save()
        return None
    box = p.locator("#citizen-message")
    expect(box).to_have_value(result["roman_transcript"] or result["transcript"])
    draft = box.input_value()
    with p.expect_response("**/api/v1/chat") as reply:
        box.press("Enter")
    sent = reply.value.request.post_data_json
    assert reply.value.ok and sent["local_only"] and sent["message"] == draft
    response = reply.value.json()
    expect(p.locator(".assistant-message").last).to_contain_text(response["response"])
    row.update(sent=draft, field=(response.get("expected_answer") or {}).get("field"), reply=response["response"])
    ref = references[clip]
    clean = lambda x: x.casefold().strip(" .।")
    row["raw_exact"] = clean(result["transcript"]) == clean(ref["reference"])
    row["roman_exact"] = clean(draft) == clean(ref["roman"])
    save()
    return response


def outcome(p, corrected=False):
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
    checks = dict(profile=facts==dict(expected, income_amount=420000 if corrected else 150000), status=status=="missing",
                  rendered=all(x in body for x in ("class 11","class 10","78%","4,20,000" if corrected else "1,50,000","family","annual","son","education expenses")),
                  action=any("school" in x.lower() and ("proof" in x.lower() or "certificate" in x.lower()) for x in visible),
                  spoken="income certificate" in speech and "missing" in speech and "school" in speech)
    p.locator(".case-tools a").click()
    checks["specific"] = ("income certificate" in card.get("next_action","").lower()
                          and "missing" in card["next_action"].lower()
                          and "school" in card["next_action"].lower())
    return dict(facts=facts, status=status, visible=visible, speech=speech, checks=checks, complete=all(checks.values()))


references = {r["id"]:r for r in json.loads((here.parent/"step19_6_references.json").read_text(encoding="utf8"))}
targets = {"education_level":"11", "spoken_income":"1,50,000", "marks_percentage":"78",
           "public_certificate":"pramaan", "details":"11"}


def run_profile(browser):
    run = dict(captures=[], assistance=[])
    runs.append(run)
    start = perf_counter()
    p = browser.new_page()
    p.goto(URL)
    for control, value in [("language-select","en"), ("response-language","hinglish"),
                           ("transcript-display","both")]:
        p.select_option("#"+control, value)
    for clip in ("hi01","hi02","hi03","hi04","hi05"):
        answer = capture(p, clip, run)
        assert answer, clip
        q = answer.get("expected_answer") or {}
        field = q.get("field")
        if field in targets and targets[field] in answer["response"].lower():
            if field == "public_certificate":
                assert q["options"][0]["value"] == "confirm_missing_income"
            reply = capture(p, "en09", run)
            if not reply:
                run["assistance"].append("keyboard confirmation for "+field)
                assert q["options"][0]["value"] in {"yes","correct","confirm_details","confirm_missing_income"}
                with p.expect_response("**/chat") as res:
                    p.locator(".answer-options button").first.press("Enter")
                assert res.value.ok and res.value.request.post_data_json["local_only"]
                reply = res.value.json()
            if (reply.get("expected_answer") or {}).get("field") == field:
                run["assistance"].append("typed confirmation for "+field)
                send(p, "haan")
        elif field:
            run.setdefault("unanswered", []).append(field)
    run["profile"] = outcome(p)
    run["profile_ms"] = round(1000*(perf_counter()-start))
    save()
    p.select_option("#response-language","hinglish")
    for text in START[2:]:
        run["assistance"].append(text)
        reply, _ = send(p, text)
        run.setdefault("context", []).append(reply["response"])
    run["assisted"] = outcome(p)
    run["assisted_ms"] = round(1000*(perf_counter()-start))
    save()
    run["correction_input"] = CORRECTION
    send(p, CORRECTION)
    run["corrected"] = outcome(p, True)
    run["elapsed_ms"] = round(1000*(perf_counter()-start))
    save()
    p.context.close()
    return run


with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream",
                                                         "--use-fake-ui-for-media-stream"])
    result = run_profile(browser)
    browser.close()
    print({k:result[k]["checks"] for k in ("profile","assisted","corrected")})
    if not result["assisted"]["complete"] or not result["corrected"]["checks"]["profile"]:
        sys.exit(2)
