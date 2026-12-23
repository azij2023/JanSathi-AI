"""Frozen short replies. Replay identical LangGraph prefixes and fresh snapshots."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
os.environ.update(GROQ_API_KEY=" ", KNOWLEDGE_MODE="demo", KNOWLEDGE_PACK_PATH=" ",
                  PERSISTENCE_ENABLED="false", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
from backend.workflow.service import Workflow
from backend.workflow import interactive
from backend.workflow.state import Session
from uuid import uuid4

EXACT=json.loads((ROOT/"step19_7c_cases.json").read_text(encoding="utf8"))[90]["turns"][0]
DIGEST="8d42bcd1c8679e31df74b4798fcdfca57bc122b8428fd112cbf0d0d4abfd2ab3"


def offline():
    retrieve=interactive.retrieve_evidence
    interactive.retrieve_evidence=lambda *a,**kw: retrieve(*a,**dict(kw,methods=["lexical","graph"]))
    return Workflow(development=True,interactive=True)


async def seeds(wf):
    states={}
    for name,msgs in [("ims",[EXACT,"Ji haan","Ji haan"]),
                      ("p",["My son studies in Class 11 and our family income is ₹150000."])]:
        t=Session(session_id=uuid4())
        for key,msg in zip(name,msgs):
            t=await wf._turn(t,msg,"hinglish",perf_counter())
            t=t.snapshot()
            states[key]=t
    t=await wf._turn(states["s"],"enrolled","en",perf_counter())
    t=await wf._turn(t.snapshot(),"I have an admission certificate, bank account proof and identity proof.","en",perf_counter())
    states["d"]=t.snapshot()
    return states


def observed(key,t):
    f=t.collected_facts
    if key=="s":
        if f.get("education_level")=="Class 12":
            return "class"
        if t.pending_field=="status_candidate":
            return "propose"
        if "admission_context" in f:
            return f["admission_context"]
        if "student_status" in t.deferred_fields:
            return "unknown"
        return f.get("student_status", "open" if t.pending_field else "stopped")
    if key=="d":
        if t.pending_field=="proof_candidate":
            return "propose"
        return t.document_statuses.get("income certificate","open")
    if key=="p":
        return f.get("income_period","open")
    field="income_amount" if key=="i" else "marks_percentage"
    if key=="i" and f.get(field)==420000:
        return "420000"
    return "yes" if field in t.confirmed_facts else "no" if field in t.uncertain_facts else "open"


async def main(mode):
    raw=(ROOT/"step19_7d_cases.json").read_text(encoding="utf8")
    assert hashlib.sha256(raw.encode()).hexdigest()==DIGEST
    wf=offline()
    states=await seeds(wf)
    print({k:v.pending_field for k,v in states.items()})
    rows=[]
    for case in json.loads(raw):
        if mode=="dev" and case["id"].startswith("f"):
            continue
        state=states[case["task"]].model_copy(deep=True)
        start=perf_counter()
        t=await wf._turn(state,case["message"],case["lang"],start)
        actual=observed(case["task"],t)
        expected=case["expected"]
        row=dict(id=case["id"],task=case["task"],lang=case["lang"],actual=actual,
                 correct=actual==expected,ms=t.duration_ms, clarification=t.clarification_required,
                 repeat=t.pending_question==state.pending_question and bool(t.pending_question),
                 false_positive=actual in {"enrolled","yes","available"} and actual!=expected,
                 pending=t.pending_field)
        rows.append(row)
        if mode=="dev" and not row["correct"]:
            print(row["id"],case["message"],actual,expected,t.pending_field)
    times=sorted(r["ms"] for r in rows)
    totals={group:[sum(r["correct"] for r in rows if group in (r["lang"],r["task"],r["id"][0] if r["id"][0]=="f" else "dev","all")),
                   sum(group in (r["lang"],r["task"],r["id"][0] if r["id"][0]=="f" else "dev","all") for r in rows)]
            for group in ("en","hi","hinglish","s","i","m","p","d","all","dev","f")}
    summary=dict(scores=totals,median_ms=median(times),p95_ms=times[int(.95*len(times))],
                 **{k:sum(r[k] for r in rows) for k in ("repeat","false_positive","clarification")})
    print(summary)
    if mode in ("before","results"):
        with (ROOT/f"step19_7d_{mode}.json").open("x",encoding="utf8") as out:
            json.dump(dict(digest=DIGEST,summary=summary,rows=rows),out,ensure_ascii=False,indent=2)


if __name__=="__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv)>1 else "check"))
