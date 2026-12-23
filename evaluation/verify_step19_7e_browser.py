"""Real citizen browser sessions. Synthetic fixtures and ephemeral browser profiles only."""
from verify_step19_7d_browser import (URL, ROOT, prior, page_for, sync_playwright, expect, check_width,
                                      PdfReader, BytesIO, json, sys, perf_counter, CHANGE)
SHOTS=ROOT.parent/"docs"/"step19-7e"
EXACT="Mera beta gyarahvin kaksha mein padhta hai mere parivaar ke saalana aay dedh lakh rupaye hai mere bete ko dasvin mein athattar pratishat ank mile hain mujhe uski padhai ke liye aarthik sahayata chahiye"


def chat(p,text=None,value=None):
    field=p.locator("#citizen-message")
    if text:
        field.fill(text)
    start=perf_counter()
    with p.expect_response("**/api/v1/chat",timeout=90000) as reply:
        if text:
            field.press("Enter")
        else:
            i=next(i for i,o in enumerate(p.question["options"]) if o["value"]==value)
            p.locator(".answer-options button").nth(i).press("Enter")
    assert reply.value.ok
    if text:
        assert reply.value.request.post_data_json["message"]==text
        if not p.baseline:
            assert reply.value.request.post_data_json.get("local_only") is True
    data=reply.value.json()
    p.question=data["expected_answer"]
    if value=="summary":
        return
    expect(p.locator(".assistant-message").last).to_contain_text(data["response"])
    row=dict(ms=round(1000*(perf_counter()-start)),reply=data["response"],route=data["processing_route"],
             label=p.locator(".conversation-local").inner_text(),field=(p.question or {}).get("field"))
    print(row,flush=True)
    p.turns.append(row)


def sheet(p,name,lang="en"):
    p.select_option("#language-select",lang)
    if not name.startswith("before"):
        expect(p.locator(".preparation-values dd")).to_have_count(8)
        expect(p.locator(".preparation-values")).to_contain_text("4,20,000" if "corrected" in name else "1,50,000")
    start=perf_counter()
    with p.expect_response("**/report?language=*") as resp:
        p.locator('a[href="/report"]:visible').first.click()
    data=resp.value.json()
    el=p.locator(".case-sheet")
    el.wait_for()
    check_width(p)
    if "restored" not in name and (not name.startswith("edge") or "corrected" in name):
        el.screenshot(path=SHOTS/(name+"-report.png"))
    facts={r["field"]:r["value"] for r in data["citizen_information"]}
    print(facts,flush=True)
    now=perf_counter()
    pdf=PdfReader(BytesIO(p.pdf(prefer_css_page_size=True,print_background=True,outline=True,tagged=True)))
    pages=[r.extract_text() for r in pdf.pages]
    body="".join("".join(pages).split())
    result=dict(facts=facts,display=el.locator(".case-facts").inner_text(),pages=len(pages),
                pdf_values=[k for k in ["Class11","Class10","78%","1,50,000","4,20,000","Son","Family","Annual","Educationexpenses"] if k in body],
                report_ms=round(1000*(now-start)),pdf_ms=round(1000*(perf_counter()-now)))
    assert not data["metadata"]["fictional"] and not data["evidence"] and not data["requirements"]
    assert "Pathway" not in body and "FICTIONAL" not in body and "demo-student" not in body
    assert not data["readiness"] and not data["checklist"] and not data["metadata"]["service_id"]
    if not name.startswith("before"):
        corrected="corrected" in name
        assert len(facts)==8 and facts["beneficiary"]=="son" and facts["education_level"]=="Class 11"
        assert facts["previous_exam_level"]=="Class 10" and facts["marks_percentage"]==78
        assert facts["income_owner"]=="family" and facts["income_period"]=="annual"
        assert facts["income_amount"]==(420000 if corrected else 150000)
        assert len(el.locator(".case-facts dd").all())==8
        assert all(x in body for x in ("78%","4,20,000" if corrected else "1,50,000","10","11"))
        assert not corrected or "1,50,000" not in body
        assert data["metadata"]["case_reference"] in body and pdf.trailer["/Root"].get("/StructTreeRoot")
        if lang=="en":
            assert len(result["pdf_values"])==8,result
        result["confirmed"]=[f["field"] for f in data["citizen_information"] if f["status"]=="confirmed"]
        result["updated"]=[f["field"] for f in data["citizen_information"] if f["corrected"]]
        if corrected:
            assert "income_amount" in result["updated"] and "income_amount" in result["confirmed"]
            if name=="chrome-corrected":
                p.emulate_media(media="print")
                el.screenshot(path=SHOTS/"corrected-print.png")
                p.emulate_media(media="screen")
    p.locator(".case-tools a").click()
    return result


def speech(p):
    from verify_step19_7c_browser import pending
    out=[]
    field=p.locator("#citizen-message")
    def record(key,lang,effective):
        data=prior.record(p,prior.fixture(key),lang,effective)
        out.append({k:data[k] for k in ("model","processing_time_ms","audio_duration_seconds","effective_language")})
        print(out[-1],flush=True)
        return data
    def clear():
        p.locator(".voice-retry-button").click()
        expect(field).to_have_value("")
    for lang,effective in [("en","en"),("auto","en")]:
        data=record("en01",lang,effective)
        assert data["model"]=="base"
        clear()
    first=record("hi01","hi","hi")
    assert first["model"]=="indic_multi_rnnt" and first["roman_transcript"]
    draft="Mera beta class 11 mein hai."
    field.fill(draft)
    addition=pending(p,"hi02")
    p.get_by_role("button",name="Append to existing message").press("Enter")
    expect(field).to_have_value(draft+" "+addition)
    p.get_by_role("button",name="Undo append").click()
    expect(field).to_have_value(draft)
    pending(p,"hi02")
    p.get_by_role("button",name="Keep current draft").click()
    expect(field).to_have_value(draft)
    replaced=pending(p,"hi01")
    p.get_by_role("button",name="Replace draft with transcript").click()
    expect(field).to_have_value(replaced)
    chat(p,EXACT)
    assert p.question["field"]=="details"
    data=record("d19_1","hinglish","hi")
    assert data["model"]=="indic_multi_rnnt"
    original=field.input_value()
    with p.expect_response("**/api/v1/transcribe",timeout=96000) as retry:
        p.locator(".english-retry").click()
    alt=retry.value.json()
    assert alt["model"]=="base" and alt["effective_language"]=="en"
    p.locator(".transcript-actions").wait_for()
    p.screenshot(path=SHOTS/"voice.png",full_page=True)
    p.locator(".transcript-actions button").last.click()
    expect(field).to_have_value(original)
    chat(p,original)
    assert p.question["field"]=="actions"
    chat(p,value="review")
    p.select_option("#response-language","en")
    chat(p,value="review" if p.question["field"]=="actions" else "confirm_details")
    playback=p.locator(".speech-replay-button").last
    tts=not playback.is_disabled()
    if tts:
        playback.click()
        stop=p.locator(".speech-status button").last
        expect(stop).to_be_visible()
        toggle=p.locator(".speech-status button").first
        initial_label=toggle.get_attribute("aria-label")
        toggle.click()
        expect(toggle).not_to_have_attribute("aria-label",initial_label)
        toggle.click()
        expect(toggle).to_have_attribute("aria-label",initial_label)
        stop.click()
        expect(stop).to_have_count(0)
    expect(p.locator(".preparation-values dd")).to_have_count(8)
    with p.expect_response("**/report?language=*") as printed:
        chat(p,value="summary")
    assert printed.value.ok
    expect(p.locator(".case-facts dd")).to_have_count(8)
    return dict(decodes=out,retry_ms=alt["processing_time_ms"],tts_control=tts,append_undo=True,summary=True)


def dashboard(p):
    p.goto(URL+"/evaluation",wait_until="networkidle")
    p.locator("#ev-benchmarks").click()
    panel=p.locator(".ev-citizen")
    expect(panel).to_contain_text("111/120",timeout=30000)
    panel.screenshot(path=SHOTS/"dashboard.png")
    p.set_viewport_size(dict(width=390,height=844))
    check_width(p)
    panel.screenshot(path=SHOTS/"dashboard-mobile.png")
    return dict(parity=True,mobile=True)


def regression(p):
    import verify_step19_7d_browser as demo
    demo.SHOTS=SHOTS/"demo"
    demo.SHOTS.mkdir(exist_ok=True)
    prior.SHOTS=demo.SHOTS
    data=demo.demo(p)
    prior.lab(p)
    return dict(pathways=[data["pdf_a"],data["pdf_b"]],lab=True,
                ms=[r["ms"] for r in data["turns"]])


def run(p,mode):
    if mode=="dashboard":
        return dashboard(p)
    if mode=="regression":
        return regression(p)
    p.goto(URL,wait_until="networkidle")
    p.select_option("#language-select","en")
    p.select_option("#microphone-language","hinglish")
    p.select_option("#transcript-display","both")
    p.select_option("#response-language","hinglish")
    if mode=="speech":
        return speech(p)
    chat(p,EXACT)
    if mode!="before":
        expect(p.locator(".preparation-values dd")).to_have_count(8)
    p.screenshot(path=SHOTS/(mode+".png"),full_page=True)
    if mode!="before":
        assert p.question["field"]=="details"
        assert "1,50,000" in p.turns[0]["reply"] and "78%" in p.turns[0]["reply"]
        assert p.turns[0]["label"]=="Local rule-based processing"
        p.set_viewport_size(dict(width=390,height=844))
        check_width(p)
        p.screenshot(path=SHOTS/(mode+"-mobile.png"),full_page=True)
        p.set_viewport_size(dict(width=1360,height=960))
        if mode!="edge":
            chat(p,value="confirm_details")
    result=dict(turns=p.turns,initial=sheet(p,mode))
    panel=p.locator(".saved-progress")
    panel.locator(".progress-actions button").first.click()
    with p.expect_response("**/save") as saved:
        panel.locator("dialog .primary").click()
    assert saved.value.ok
    if mode!="before":
        expect(p.locator(".answer-options button").first).to_be_visible()
    sid=saved.value.json()["session_id"]
    p.reload(wait_until="networkidle")
    if mode=="edge":
        # Fresh browser process, retaining only this synthetic profile's consent cookie in memory.
        cookies=p.context.cookies()
        p.context.browser.close()
        p=page_for(p.launch(),p.errors)
        p.context.add_cookies(cookies)
        p.turns=result["turns"]
        p.baseline=False
        p.goto(URL,wait_until="networkidle")
        panel=p.locator(".saved-progress")
    panel.locator(".progress-actions button").nth(1).click()
    panel.locator("dialog .resume").click()
    with p.expect_response("**/resume") as resumed:
        panel.locator("dialog .primary").click()
    data=resumed.value.json()
    assert sid==data["session_id"]
    p.question=data["expected_answer"]
    result["resume"]=data["summary"]
    if mode!="before":
        expect(p.locator(".preparation-values dd")).to_have_count(8)
    p.screenshot(path=SHOTS/(mode+"-resume.png"),full_page=True)
    result["restored"]=sheet(p,mode+"-restored")
    if mode!="before":
        assert result["restored"]["facts"]==result["initial"]["facts"]
        if mode=="edge":
            assert p.question["field"]=="details"
            chat(p,value="confirm_details")
        else:
            assert len(result["initial"]["confirmed"])==8
        p.select_option("#response-language","hinglish")
        chat(p,CHANGE)
        assert p.question["field"]=="income_amount"
        p.screenshot(path=SHOTS/(mode+"-correction.png"),full_page=True)
        chat(p,value="correct")
        result["corrected"]=sheet(p,mode+"-corrected")
        assert result["corrected"]["facts"]==dict(result["initial"]["facts"],income_amount=420000)
        if mode=="chrome":
            for lang in ("hi","hinglish"):
                result[lang]=sheet(p,"corrected-"+lang,lang)
    panel.locator(".progress-actions button").first.click()
    panel.locator("dialog article .delete").click()
    with p.expect_response("**/api/v1/sessions/*") as removed:
        panel.locator("dialog .progress-actions .delete").click()
    assert removed.value.ok and removed.value.request.method=="DELETE"
    result["deleted"]=True
    if mode=="edge":
        p.context.browser.close()
    return result


def main(mode):
    SHOTS.mkdir(exist_ok=True)
    errors=[]
    with sync_playwright() as pw:
        launch=lambda: pw.chromium.launch(channel="msedge" if mode=="edge" else "chrome",args=[
            "--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
        browser=launch()
        p=page_for(browser,errors)
        p.launch=launch
        p.errors=errors
        p.turns=[]
        p.baseline=mode=="before"
        result=run(p,mode)
        print(errors)
        assert not errors
        (ROOT/f"step19_7e_{mode}.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
        browser.close()


if __name__=="__main__":
    main(sys.argv[1])
