"""Run against the local development servers. All device streams are synthetic."""
from base64 import b64encode
from io import BytesIO
import json
from pathlib import Path
from time import perf_counter
import sys
from playwright.sync_api import sync_playwright, expect
from pypdf import PdfReader
from verify_step19_7b import page_for, prior, ROOT

SHOTS = ROOT.parent/"docs"/"step19-7c"
EXACT = json.loads((ROOT/"step19_7c_cases.json").read_text(encoding="utf8"))[90]["turns"][0]
URL = prior.URL


def check_width(page):
    page.wait_for_timeout(350)
    assert page.evaluate("document.body.scrollWidth <= innerWidth")


def chat(page, text, language="hinglish"):
    page.select_option("#response-language", language)
    box = page.locator("#citizen-message")
    box.fill(text)
    start = perf_counter()
    with page.expect_response("**/api/v1/demo/chat",timeout=160000) as reply:
        box.press("Enter")
    assert reply.value.request.post_data_json["message"] == text
    assert reply.value.ok, reply.value.status
    data = reply.value.json()
    expect(page.locator(".assistant-message").last).to_contain_text(data["response"])
    journey = data["journey"]
    print(language, data["response"],journey["pending_field"],flush=True)
    return dict(message=text,language=language,reply=data["response"],ms=round(1000*(perf_counter()-start)),
                pending=journey["pending_field"],methods=journey["retrieval_methods"],
                report=journey["report"])


def print_report(page, name, expected, channel):
    report = prior.open_report(page)
    assert report["metadata"]["service_id"].endswith("-"+expected)
    sheet = page.locator(".case-sheet")
    check_width(page)
    if channel=="chrome":
        sheet.screenshot(path=SHOTS/(name+".png"))
    pdf = page.pdf(prefer_css_page_size=True, print_background=True, outline=True, tagged=True)
    doc = PdfReader(BytesIO(pdf))
    contents = [p.extract_text() for p in doc.pages]
    assert all("FICTIONAL" in text for text in contents)
    assert any("/Annots" in p for p in doc.pages)
    compact = "".join("".join(contents).split())
    print("PDF",name,len(contents),len(doc.outline),flush=True)
    assert "78%" in compact and "Class11" in compact and "Class10" in compact
    assert ("1,50,000" if expected=="a" else "4,20,000") in compact
    if expected=="b":
        assert "1,50,000" not in compact
    assert report["evidence"] and report["checklist"]
    page.locator(".demo-actions button").click()
    return dict(pages=len(contents),outline_entries=len(doc.outline),evidence=len(report["evidence"]))


def exact(page,channel):
    page.on("dialog",lambda d:d.accept())
    page.goto(URL+"/demo", wait_until="networkidle")
    page.select_option("#microphone-language","hi")
    page.select_option("#transcript-display","both")
    assert page.input_value("#language-select")=="en"
    turns = [chat(page,EXACT)]
    first = turns[0]
    assert first["pending"]=="income_amount" and "Class 11" in first["reply"]
    assert not first["report"]["conflicting_information"]
    if channel=="chrome":
        page.screenshot(path=SHOTS/"after.png",full_page=True)
    for msg in ("Ji haan","Haan sahi hai","enrolled","Mere paas aae pramaan patra nahi hain."):
        turns.append(chat(page,msg))
        assert turns[-1]["pending"]!="education_level"
    assert any(r["citizen_reported_status"]=="missing" for r in turns[-1]["report"]["checklist"])
    a = print_report(page,"pathway-a","a",channel)
    turns.append(chat(page,"Actually it is ₹4,20,000.","en"))
    assert not turns[-1]["report"]["metadata"]["service_id"]
    turns.append(chat(page,"Yes, correct","en"))
    b = print_report(page,"pathway-b","b",channel)
    with page.expect_response("**/api/v1/demo/reset") as reset:
        page.locator(".restart-button").click()
    assert reset.value.status==204
    expect(page.locator(".citizen-message")).to_have_count(0)
    page.set_viewport_size(dict(width=390,height=844))
    fresh = chat(page,"My daughter is in Class 9.","hi")
    assert not fresh["report"]["metadata"]["service_id"]
    check_width(page)
    out = []
    for t in turns:
        report = t.pop("report")
        out.append(dict(**t, service=report["metadata"]["service_id"],
            facts=report["citizen_information"], conflicts=report["conflicting_information"],
            readiness=report["readiness"], checklist=[(d["name"],d["citizen_reported_status"]) for d in report["checklist"]],
            requirements=[(r["field"],r["assessment_status"]) for r in report["requirements"]],
            sources=[e["source_id"] for e in report["evidence"]]))
    return dict(turns=out,pdf_a=a,pdf_b=b)


def pending(page,key):
    page.evaluate(prior.DEVICE,b64encode(prior.fixture(key)).decode())
    mic = page.locator(".microphone-button")
    mic.click()
    page.locator(".voice-status--recording").wait_for()
    page.wait_for_function("window.finished === true")
    with page.expect_response("**/api/v1/transcribe",timeout=130000) as response:
        mic.click()
    data=response.value.json()
    assert data["model"]=="indic_multi_rnnt"
    expect(page.locator(".transcript-actions button")).to_have_count(3)
    return data["roman_transcript"] or data["transcript"]


def speech(page):
    page.goto(URL+"/demo",wait_until="networkidle")
    page.select_option("#transcript-display","both")
    first=prior.record(page,prior.fixture("hi01"),"hi")
    assert first["model"]=="indic_multi_rnnt"
    box=page.locator("#citizen-message")
    edit="Mera beta gyarahvin kaksha mein padhta hai."
    box.fill(edit)
    second=pending(page,"hi02")
    page.locator(".voice-notice:has(.transcript-actions)").screenshot(path=SHOTS/"append.png")
    append=page.get_by_role("button", name="Append to existing message")
    append.press("Enter")
    expect(box).to_have_value(edit+" "+second)
    page.get_by_role("button",name="Undo append").click()
    expect(box).to_have_value(edit)
    pending(page,"hi02")
    page.get_by_role("button",name="Keep current draft").click()
    expect(box).to_have_value(edit)
    replaced=pending(page,"hi01")
    page.get_by_role("button",name="Replace draft with transcript").click()
    expect(box).to_have_value(replaced)
    box.fill(edit)
    for key in ("hi02","hi03"):
        addition=pending(page,key)
        append.click()
        assert box.input_value().endswith(addition)
    combined=box.input_value()
    assert combined.startswith(edit) and not page.locator(".citizen-message").count()
    page.set_viewport_size(dict(width=390,height=844))
    check_width(page)
    page.screenshot(path=SHOTS/"review-mobile.png",full_page=True)
    reviewed=chat(page,EXACT)
    assert reviewed["pending"]=="income_amount"
    assert chat(page,"Haan")["report"]["metadata"]["service_id"].endswith("-a")
    return dict(model=first["model"],raw=first["transcript"],roman=first["roman_transcript"],
                combined=combined,submitted_after_review=EXACT)


def main(mode):
    errors=[]
    prior.SHOTS=SHOTS
    with sync_playwright() as pw:
        for channel in (["chrome","msedge"] if mode=="exact" else ["msedge"]):
            browser=pw.chromium.launch(channel=channel,args=[
                "--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
            page=page_for(browser,errors)
            if mode=="exact":
                result=exact(page,channel)
            elif mode=="controls":
                page.goto(URL,wait_until="networkidle")
                box=page.locator("#citizen-message")
                page.locator(".send-button").click()
                expect(page.locator("#message-error")).to_be_visible()
                box.fill("Hello")
                def delayed(route):
                    expect(page.locator(".assistant-processing")).to_be_visible()
                    route.continue_()
                page.route("**/api/v1/chat",delayed,times=1)
                with page.expect_response("**/api/v1/chat") as answer:
                    box.press("Enter")
                assert answer.value.ok
                expect(page.locator(".assistant-message")).to_have_count(2)
                page.route("**/api/v1/chat", lambda r:r.fulfill(json={}), times=1)
                box.fill("School fees")
                box.press("Enter")
                expect(page.locator(".chat-error")).to_be_visible()
                page.locator(".retry-button").click()
                expect(page.locator(".assistant-message")).to_have_count(3)
                page.goto(URL+"/evaluation",wait_until="networkidle")
                page.get_by_role("tab",name="Reasoning trace").click()
                page.locator(".ev-stage").first.wait_for()
                page.locator(".ev-stage summary").first.press("Enter")
                expect(page.locator(".ev-stage").first).to_have_attribute("open","")
                result=dict(empty_validation=True,loading=True,invalid_response_injected=True,
                            retry=True,trace_keyboard=True)
            elif mode=="speech":
                result=speech(page)
            else:
                page.goto(URL,wait_until="networkidle")
                expect(page.locator("#citizen-message")).to_be_visible()
                page.locator("#citizen-message").fill("Hello")
                page.locator("#citizen-message").press("Enter")
                page.locator(".assistant-message").last.wait_for()
                page.goto(URL+"/evaluation",wait_until="networkidle")
                page.locator("#ev-benchmarks").click()
                panel=page.locator(".ev-context")
                panel.locator("table").wait_for()
                panel.locator("select").select_option("f")
                expect(panel).to_contain_text("/45")
                panel.screenshot(path=SHOTS/"dashboard.png")
                page.set_viewport_size(dict(width=390,height=844))
                check_width(page)
                page.set_viewport_size(dict(width=1360,height=960))
                prior.lab(page)
                result=dict(dashboard=True,lab=True)
            print(channel,mode,errors,flush=True)
            assert not errors
            (ROOT/f"step19_7c_{channel}_{mode}.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
            browser.close()


if __name__=="__main__":
    main(sys.argv[1])
