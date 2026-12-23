"""Loopback only, synthetic fixtures and fake media devices."""
from verify_step19_7c_browser import (URL, ROOT, EXACT, page_for, prior, sync_playwright, expect,
                                     check_width, PdfReader, BytesIO, b64encode, json, sys, perf_counter)
SHOTS = ROOT.parent/"docs"/"step19-7d"
BAD="Stoodent olaredi enarold hai"
SEVERE="Stoodent an hain. Stoodent olaredi inad hain"
CHANGE="Actually meri family ki saalana income dedh lakh nahi chaar lakh bees hazaar rupaye hai."


def send(page, text=None, value=None, lang="hinglish"):
    page.select_option("#response-language",lang)
    count=page.locator(".assistant-message").count()
    if value:
        buttons=page.locator(".answer-options button")
        expect(buttons.first).to_be_visible()
        index=next(i for i,o in enumerate(page.question["options"]) if o["value"]==value)
        button=buttons.nth(index)
        label=button.inner_text()
    else:
        box=page.locator("#citizen-message")
        box.fill(text)
    start=perf_counter()
    with page.expect_response("**/api/v1/demo/chat",timeout=120000) as reply:
        if value:
            if value=="enrolled":
                button.evaluate("b => { b.click(); b.click() }")
            else:
                button.press("Enter")
        else:
            box.press("Enter")
    assert reply.value.ok,reply.value.status
    payload=reply.value.request.post_data_json
    assert payload["message"]==(label if value else text)
    data=reply.value.json()
    page.question=data["expected_answer"]
    expect(page.locator(".assistant-message")).to_have_count(count+1)
    if page.question and page.question["options"]:
        expect(page.locator(".answer-options button")).to_have_count(len(page.question["options"]))
    report=data["journey"]["report"]
    t=dict(answer=value or text,ms=round(1000*(perf_counter()-start)),response=data["response"],
           pending=data["journey"]["pending_field"],options=[o["value"] for o in (page.question or {}).get("options",[])],
           service=report["metadata"]["service_id"],facts={f["field"]:f["value"] for f in report["citizen_information"]},
           readiness=report["readiness"],documents={d["name"]:d["citizen_reported_status"] for d in report["checklist"]},
           evidence=[e["source_id"] for e in report["evidence"]],requirements=[r["assessment_status"] for r in report["requirements"]])
    print(t["answer"],t["response"],t["pending"],flush=True)
    page.turns.append(t)
    return t


def capture(page,name):
    check_width(page)
    page.screenshot(path=SHOTS/(name+".png"),full_page=True)


def pdf(page,letter):
    report=prior.open_report(page)
    assert report["metadata"]["service_id"].endswith("-"+letter)
    page.locator(".case-sheet").screenshot(path=SHOTS/("report-"+letter+".png"))
    doc=PdfReader(BytesIO(page.pdf(prefer_css_page_size=True,print_background=True,outline=True,tagged=True)))
    pages=[p.extract_text() for p in doc.pages]
    compact="".join("".join(pages).split())
    assert all("FICTIONAL" in t for t in pages)
    assert all(word in compact for word in ("78%","Class11","Class10","4,20,000" if letter=="b" else "1,50,000"))
    assert letter!="b" or "1,50,000" not in compact
    assert report["evidence"] and doc.outline and any("/Annots" in p for p in doc.pages)
    page.locator(".demo-actions button").click()
    return dict(pages=len(pages),outline=len(doc.outline),sources=len(report["evidence"]))


def demo(page,voice=False):
    page.goto(URL+"/demo",wait_until="networkidle")
    page.on("dialog",lambda d:d.accept())
    page.select_option("#microphone-language","hinglish")
    page.select_option("#transcript-display","both")
    if voice:
        first=prior.record(page,prior.paragraph(),"hinglish","hi")
        print(first["model"],first.get("fallback_reason"),flush=True)
        assert first["model"]=="indic_multi_rnnt"
    first_turn=send(page,EXACT)
    assert first_turn["pending"]=="income_amount"
    assert first_turn["facts"]==dict(beneficiary="son", education_level="Class 11",
        previous_exam_level="Class 10",marks_percentage=78,income_amount=150000,
        income_period="annual",income_owner="family",support_requested="Padhai ka kharch")
    if voice:
        send(page,value="correct")
        send(page,value="correct")
    else:
        send(page,"Ji haan")
        send(page,"Ji haan")
    assert page.question["field"]=="student_status"
    capture(page,"enrollment")
    if voice:
        result=prior.record(page,prior.fixture("d19_1"),"hinglish","hi")
        assert result["model"]=="indic_multi_rnnt"
        box=page.locator("#citizen-message")
        initial=box.input_value()
        with page.expect_response("**/api/v1/transcribe",timeout=96000) as alt:
            page.locator(".english-retry").click()
        assert alt.value.ok and alt.value.json()["effective_language"]=="en"
        expect(box).to_have_value(initial)
        page.locator(".transcript-actions").wait_for()
        capture(page,"retry")
        page.locator(".transcript-actions button").last.click()
        expect(box).to_have_value(initial)
        page.audio=dict(paragraph=first["roman_transcript"],model=result["model"],
                        raw=result["transcript"],seconds=result["audio_duration_seconds"],
                        initial=initial,alternative=alt.value.json()["transcript"],
                        retry_ms=alt.value.json()["processing_time_ms"],reviewed=BAD)
    proposal=send(page,BAD)
    assert proposal["pending"]=="status_candidate" and proposal["facts"].get("student_status") is None
    capture(page,"confirm")
    if not voice:
        assert send(page,SEVERE)["pending"]=="student_status"
        page.set_viewport_size(dict(width=390,height=844))
        capture(page,"mobile")
        page.set_viewport_size(dict(width=1360,height=980))
        state=send(page,value="enrolled")
    else:
        state=send(page,value="yes")
    assert state["facts"]["student_status"]=="enrolled"
    capture(page,"documents")
    state=send(page,"Mere paas aay pramaan patra nahi hai.")
    assert state["documents"]["Income certificate"]=="missing"
    for _ in range(6):
        if not state["pending"].startswith("document:"):
            break
        state=send(page,value="available")
    assert state["service"].endswith("-a")
    a=pdf(page,"a")
    assert not send(page,CHANGE)["service"]
    state=send(page,value="correct")
    assert state["facts"]["income_amount"]==420000 and state["service"].endswith("-b")
    if state["pending"]=="academic_record_state":
        send(page,value="yes")
    b=pdf(page,"b")
    with page.expect_response("**/api/v1/demo/reset") as reset:
        page.locator(".restart-button").click()
    assert reset.value.status==204
    expect(page.locator(".answer-options")).to_have_count(0)
    return dict(turns=page.turns,pdf_a=a,pdf_b=b,voice=getattr(page,"audio",None))


def extras(page, mode):
    import verify_step19_7c_browser as previous
    previous.SHOTS = prior.SHOTS = SHOTS
    if mode=="lab":
        prior.lab(page)
        return previous.speech(page)
    page.goto(URL+"/evaluation",wait_until="networkidle")
    page.locator("#ev-benchmarks").click()
    panel=page.locator(".ev-recovery")
    expect(panel).to_contain_text("121/150",timeout=20000)
    panel.screenshot(path=SHOTS/"dashboard.png")
    page.set_viewport_size(dict(width=390,height=844))
    check_width(page)
    panel.screenshot(path=SHOTS/"dashboard-mobile.png")
    page.set_viewport_size(dict(width=1360,height=960))
    page.goto(URL+"/",wait_until="networkidle")
    field=page.locator("#citizen-message")
    field.fill("My son is in Class 11, scored 78 percent and our annual family income is 150000.")
    with page.expect_response("**/api/v1/chat",timeout=90000) as reply:
        field.press("Enter")
    data=reply.value.json()
    assert data["expected_answer"]["field"]=="marks_percentage"
    panel=page.locator(".saved-progress")
    panel.locator(".progress-actions button").first.click()
    with page.expect_response("**/save") as saved:
        panel.locator("dialog .primary").click()
    assert saved.value.ok
    page.reload(wait_until="networkidle")
    panel.locator(".progress-actions button").nth(1).click()
    panel.locator("dialog .resume").click()
    with page.expect_response("**/resume") as resume:
        panel.locator("dialog .primary").click()
    assert resume.value.ok
    result=resume.value.json()
    assert result["session_id"]==data["session_id"]
    q=result["expected_answer"]
    assert q["field"]=="marks_percentage" and q["revision"]==result["revision"] and q["options"]
    capture(page,"resumed")
    if q and q["options"]:
        calls=[]
        page.on("request",lambda req:calls.append(1) if req.url.endswith("/api/v1/chat") else None)
        with page.expect_response("**/api/v1/chat") as accepted:
            page.locator(".answer-options button").first.evaluate("b => { b.click(); b.click() }")
        assert accepted.value.ok and len(calls)==1
    panel.locator(".progress-actions button").first.click()
    panel.locator("dialog article .delete").click()
    with page.expect_response("**/api/v1/sessions/*") as removed:
        panel.locator("dialog .progress-actions .delete").click()
    assert removed.value.ok and removed.value.request.method=="DELETE"
    return dict(saved=True,resumed=True,deleted=True,duplicate_checked=bool(q and q["options"]))


def main(mode):
    SHOTS.mkdir(exist_ok=True)
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="msedge" if mode=="voice" else "chrome",args=[
            "--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
        page=page_for(browser,errors)
        page.turns=[]
        result=demo(page,mode=="voice") if mode in {"typed","voice"} else extras(page,mode)
        print(mode,errors,flush=True)
        assert not errors
        (ROOT/f"step19_7d_{mode}.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
        browser.close()


if __name__=="__main__":
    main(sys.argv[1])
