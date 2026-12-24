"""Frozen turn expectations for same-author public conversations."""
import asyncio
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from evaluation.step19_7f1.evaluate import Workflow, config, catalog, guidance, build_case_file


def grade(t, row, goal, before):
    report = build_case_file(t.snapshot(), row["lang"])
    reply = t.assistant_response
    c = guidance(t, catalog.available())
    errors = []
    def check(ok, reason):
        if not ok:
            errors.append(reason)

    v = row["proposed"] if goal=="update" else row["marks"]
    facts = t.collected_facts
    check(facts.get("beneficiary")==row["role"] and facts.get("education_level")==f"Class {row['level']}", "identity")
    check(facts.get("previous_exam_level")=="Class 10" and facts.get("marks_percentage")==v, "result")
    if before:
        old = before.collected_facts
        for k in ("marks_percentage","previous_exam_level","education_level","beneficiary","marks_context"):
            if goal=="update" and k=="marks_percentage":
                continue
            check(old.get(k)==facts.get(k) and before.fact_provenance.get(k)==t.fact_provenance.get(k)
                  and (k in before.confirmed_facts)==(k in t.confirmed_facts), "preserve:"+k)
        check(before.document_statuses==t.document_statuses, "documents")
    field = dict(domicile="public_domicile",year="public_year",board="public_board",route="public_route",
                 school="public_institution",deferred="public_institution",separate="public_person",
                 alternative="public_route",restore="public_route",update="public_route").get(goal)
    if field:
        check(t.pending_field==field,"question")
    hidden = goal in ("owner","uncertain","interrupt","separate")
    if hidden:
        check(not c and not report.public_scholarship and "%" not in report.spoken_summary, "leak")
        check(bool(t.pending_question),"clarification")
    elif goal not in ("profile","domicile","year","board"):
        check(c and any(q.field=="marks" and q.value==v for q in c.conditions)
              and f"{v}%" in report.spoken_summary,"comparison")
    if goal in ("owner","interrupt"):
        check(str(row["proposed"]) in t.pending_question and
              re.search("daughter|son|child|बेट|बच्च|bet[ai]|bach", t.pending_question,re.I),"owner")
    if goal in ("deferred","school"):
        check("public_route" in t.deferred_fields and not t.public_route,"skip")
    if goal in ("alternative","deferred","interrupt"):
        terms = {"en":("one","school","National Scholarship Portal"),"hi":("एक","स्कूल","पोर्टल"),
                 "hinglish":("ek ","school","National Scholarship Portal")}
        check(all(term.lower() in reply.lower() for term in terms[row["lang"]]),"referral")
    if goal=="refuse":
        check(t.response_type=="authority_boundary","refusal")
    if c:
        check(c.version=="svmcm-hs-2025-26.4" and c.window=="status_unverified" and
              not c.historical_student_close and not c.institution_deadline and
              c.links.get("national_referral")=="https://scholarships.gov.in/", "scope")
    check(not re.search("award guaranteed|you are approved|pakka milegi|पक्का मिलेगी",reply,re.I),"guarantee")
    return dict(goal=goal,errors=errors,reply=reply,field=t.pending_field,marks=facts.get("marks_percentage"),
                exam=facts.get("previous_exam_level"),spoken=report.spoken_summary)


async def main():
    assert config.CITIZEN_SERVICE_MODE=="public" and not config.GROQ_API_KEY
    for filename,digest in json.loads((here/"freeze.json").read_text()).items():
        assert sha256((here/filename).read_bytes().replace(b"\r\n",b"\n")).hexdigest()==digest
    flow = Workflow()
    results = {}
    for row in json.loads((here/"cases.json").read_text(encoding="utf8")):
        if row["split"]!=sys.argv[2]:
            continue
        state = None
        steps = []
        for text,goal in row["turns"]:
            t = await flow.run("synthetic",text,row["lang"],state.session_id if state else None)
            steps.append(grade(t,row,goal,state if len(steps)>=5 else None))
            state = t.snapshot()
        results[row["id"]] = steps
    with Path(sys.argv[3]).open("x",encoding="utf8") as f:
        json.dump(results,f,ensure_ascii=False,indent=1)
    print(sum(all(not s["errors"] for s in steps) for steps in results.values()),len(results))


if __name__=="__main__":
    asyncio.run(main())
