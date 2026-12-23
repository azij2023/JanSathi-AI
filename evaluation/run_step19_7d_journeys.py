"""Fresh isolated conversations. The # prefix simulates a validated UI choice."""
from run_step19_7d import offline, EXACT, ROOT, json, asyncio, perf_counter
from backend.workflow.suggestions import Selection, expected

BAD = "Stoodent olaredi enarold hai"
SEVERE = "Stoodent an hain. Stoodent olaredi inad hain"
CHANGE = "Actually meri family ki saalana income dedh lakh nahi chaar lakh bees hazaar rupaye hai."
CASES = [
    ([BAD,"#yes"],"enrolled"), ([SEVERE,"#enrolled"],"enrolled"),
    (["#enrolled"],"enrolled"), (["वह स्कूल जाता है"],"enrolled"),
    (["Already enrolled"],"enrolled"), (["School mein padhta hai"],"enrolled"),
    (["#applying"],"applying"),(["#unknown"],"unknown"),
    (["#enrolled",CHANGE,"#correct"],"420000"),
    (["enrolled","Income certificate nahi hai"],"missing"),
    (["enrolled","Income certificate nahi hai","I now have an income certificate"],"available"),
    (["enrolled","My income certificate has expired"],"expired"),
    (["enrolled","I applied for an income certificate"],"pending"),
    (["enrolled","haaee pramaan patra"],"proof_candidate"),
    (["enrolled",CHANGE],"income_amount"),
    (["enrolled",CHANGE,"#correct"],"420000"),
    ([BAD,"#no","#applying"],"applying"),([SEVERE,SEVERE,"#unknown"],"unknown"),
    (["#unknown","Already enrolled"],"enrolled"),
    (["#waiting"],"pending"),(["#not_enrolled"],"not_enrolled"),
    (["enrolled","haaee pramaan patra","#yes","#missing"],"missing"),
    (["enrolled","haaee pramaan patra","#yes","#available"],"available"),
    (["enrolled","haaee pramaan patra","#yes","#expired"],"expired"),
    (["enrolled","haaee pramaan patra","#yes","#pending"],"pending"),
    (["enrolled","haaee pramaan patra","#another"],"proof_name"),
    (["He dropped out last year"],"previous"),(["Admission lena hai"],"applying"),
    (["Admission pending hai"],"pending"),(["Abhi nahi"],"not_enrolled"),
    (["Ji haan"],"enrolled"),(["He is currently attending school"],"enrolled"),
    (["Admission ho gaya hai"],"enrolled"),([BAD],"status_candidate"),
    ([SEVERE],"student_status"),([BAD,"#unknown"],"unknown"),
]


async def main():
    wf = offline()
    rows = []
    for steps,target in CASES:
        t = None
        start = perf_counter()
        for i,answer in enumerate([EXACT,"Ji haan","Ji haan",*steps]):
            selection = None
            if answer.startswith("#"):
                q = expected(t)
                selection = Selection(question_id=q.question_id,value=answer[1:])
            t = await wf.run("fixture",answer,["hinglish","hi","en"][i%3],
                             t.session_id if t else None,selection=selection)
        facts = t.collected_facts
        status = facts.get("admission_context",facts.get("student_status"))
        if target in {"missing","available","expired","pending"} and "enrolled" in steps:
            actual = t.document_statuses.get("income certificate")
        elif target=="420000":
            actual = str(int(facts["income_amount"])) if "income_amount" in t.confirmed_facts else None
        elif target in {"income_amount","status_candidate","proof_candidate","proof_name","student_status"}:
            actual = t.pending_field
        elif target=="unknown":
            actual = "unknown" if "student_status" in t.deferred_fields else status
        else:
            actual = status
        rows.append(dict(steps=steps,target=target,actual=actual,assisted=any(s.startswith("#") for s in steps),
                         correct=target==actual,ms=round(1000*(perf_counter()-start))))
        if actual!=target:
            print(steps,target,actual,t.pending_field,flush=True)
    summary = {key:[sum(r["correct"] for r in subset),len(subset)] for key,subset in
               [("all",rows),("buttons",[r for r in rows if r["assisted"]])]}
    print(summary)
    (ROOT/"step19_7d_journeys.json").write_text(json.dumps(dict(summary=summary,rows=rows),
                                                        ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    asyncio.run(main())
