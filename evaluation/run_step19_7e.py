"""Paired offline LangGraph runs. Shared fact scoring is independent of demo policy."""
import asyncio
import hashlib
import json
import sys
from statistics import median
from run_step19_7d import ROOT, Workflow, offline, Session, uuid4, perf_counter
from backend.reports.builder import build_case_file

RAW=(ROOT/"step19_7e_cases.json").read_text(encoding="utf8")
assert hashlib.sha256(RAW.encode()).hexdigest()=="c4acc8f37e8a475114e0c72f84fdb4f7138b8c9deba4b4206a30c19fd777635f"
CASES=json.loads(RAW)
FIELDS=set().union(*(r["facts"] for r in CASES)) | {"student_status","course","cgpa"}


def project(t):
    data={k:v for k,v in t.collected_facts.items() if k in FIELDS}
    if t.support_requested:
        data["support_requested"]=True
    data.update({"document:"+k:v for k,v in t.document_statuses.items() if v!="unknown"})
    return data


async def replay(wf,case):
    state=Session(session_id=uuid4())
    times=[]
    routes=[]
    repeated=0
    for msg in case["turns"]:
        t=await wf._turn(state,msg,case["language"],perf_counter())
        times.append(t.duration_ms)
        routes.append(t.processing_route)
        repeated+=int(bool(t.pending_question) and t.pending_question==state.pending_question)
        state=t.snapshot()
    actual=project(t)
    expected=case["facts"]
    report=build_case_file(state,"en",development=wf.development)
    fields={r.field:r.value for r in report.citizen_information if r.value is not None}
    if fields.get("support_requested")=="Education expenses":
        fields["support_requested"]=True
    leaked=bool(t.selected_service_id or t.candidate_service_ids or t.retrieved_source_ids or
                report.metadata.fictional or report.evidence or report.requirements or report.checklist or
                "pathway" in t.assistant_response.lower())
    return dict(actual=actual,exact=actual==expected,hits=sum(actual.get(k)==v for k,v in expected.items()),
                conflicts=sorted(t.conflicting_facts),conflict_match=sorted(t.conflicting_facts)==sorted(case["conflicts"]),
                intent=t.current_intent,route=routes,repeat=repeated,ms=times,service_data=leaked,
                report_match=all(fields.get(k)==v for k,v in actual.items() if not k.startswith("document:")),
                wrong_positive=sum(v in ("available","enrolled") and expected.get(k)!=v for k,v in actual.items()),
                pending=t.pending_field)


def summarize(rows):
    summary={"paired":[sum(r["same"] for r in rows),len(rows)]}
    for mode in ["citizen","demo"]:
        a=[r[mode] for r in rows]
        hits=sum(r["hits"] for r in a)
        observed=sum(len(r["actual"]) for r in a)
        expected=sum(len(r["expected"]) for r in rows)
        times=sorted(t for r in a for t in r["ms"])
        groups={}
        for key,subset in [("all",rows),("held",[r for r in rows if r["id"].startswith("f")]),
                           ("eight",[r for r in rows if len(r["expected"])==8]),
                           ("corrections",[r for r in rows if r["correction"]])]+[
                           (lang,[r for r in rows if r["language"]==lang]) for lang in ("en","hi","hinglish")]:
            groups[key]=[sum(r[mode]["exact"] for r in subset),len(subset)]
        summary[mode]=dict(groups=groups,precision=[hits,observed],recall=[hits,expected],
             f1=round(2*hits/(observed+expected),4),turns=len(times),median_ms=median(times),
             p95_ms=times[(95*len(times)-1)//100],first_ms=a[0]["ms"][0],
             **{field:sum(r[field] for r in a) for field in
                ["report_match","conflict_match","repeat","service_data","wrong_positive"]})
    return summary


async def profile():
    from backend.api.schemas import ChatRequest
    from backend.intelligence.normalization import interpret_income
    from backend.workflow.graph import compile_graph
    from backend.workflow.service import offline as generate
    from backend.workflow.suggestions import expected

    timing={}
    trace=[]
    def instrument(name,handler):
        async def measured(state):
            start=perf_counter()
            result=await handler(state)
            timing.setdefault(name,[]).append(1000*(perf_counter()-start))
            turn=result["turn"]
            if not trace or trace[-1]["node"]!="finalize":
                trace.append(dict(node=name,incoming=turn.incoming.copy(),state=project(turn),
                                  conflicts=sorted(turn.conflicting_facts),intent=turn.current_intent))
            return result
        return measured

    text=CASES[56]["turns"][0]
    req=ChatRequest(message=text,language="hinglish",local_only=True)
    assert req.message==text
    income=interpret_income(req.message)
    assert income.status=="valid" and income.candidate.currency=="INR"
    wf=Workflow()
    wf.graph=compile_graph(generate,instrument=instrument)
    times=[]
    for _ in range(21):
        turn=await wf.run("profile",req.message,req.language)
        times.append(turn.duration_ms)
        stored=wf.memory.entries[turn.session_id].state
        assert project(stored)==CASES[56]["facts"] and not stored.retrieved_source_ids
        assert set(expected(stored).confirmations)==set(project(stored))
    assert "retrieve" not in timing
    data=dict(currency=income.candidate.currency,amount=income.candidate.amount,trace=trace,
              first_ms=times[0],warm_median_ms=median(times[1:]),
              node_median_ms={k:round(median(v),4) for k,v in timing.items()})
    print(data["first_ms"],data["warm_median_ms"],data["node_median_ms"])
    (ROOT/"step19_7e_trace.json").write_text(json.dumps(data,indent=2,default=float),encoding="utf8")


async def main(mode):
    if mode=="profile":
        return await profile()
    citizen=Workflow()
    demo=offline()
    rows=[]
    for c in CASES:
        if mode=="dev" and c["id"].startswith("f"):
            continue
        a=await replay(citizen,c)
        b=await replay(demo,c)
        rows.append(dict(id=c["id"],language=c["language"],expected=c["facts"],correction=c.get("correction",False),
                         citizen=a,demo=b,same=a["actual"]==b["actual"]))
    summary=summarize(rows)
    print(summary)
    if mode in ("baseline","results"):
        with (ROOT/f"step19_7e_{mode}.json").open("x",encoding="utf8") as out:
            json.dump(dict(summary=summary,rows=rows),out,ensure_ascii=False,indent=2,default=float)


if __name__=="__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv)>1 else "check"))
