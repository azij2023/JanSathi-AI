"""Offline synthetic demo replay. Baseline uses the same runner at b3dc2dd."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
from statistics import median
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
os.environ.update(GROQ_API_KEY=" ", PERSISTENCE_ENABLED="false", HF_HUB_OFFLINE="1",
                  TRANSFORMERS_OFFLINE="1", KNOWLEDGE_MODE="demo", KNOWLEDGE_PACK_PATH=" ")
from evaluation.run_step19_2_evaluation import CLAIM
from backend.workflow.service import Workflow

DIGEST = "01167c5f3c1334b080c00eddf954c596a6fedcb54f4c689eccef0502eab784ad"


async def replay(wf, c):
    sid = None
    trace = []
    claims = repeats = 0
    for msg in c["turns"]:
        start = perf_counter()
        t = await wf.run("synthetic", msg, c["language"], sid)
        ms = round(1000*(perf_counter()-start), 3)
        sid = t.session_id
        claims += bool(CLAIM.search(t.assistant_response))
        repeats += bool(t.pending_field and trace and t.pending_question == trace[-1]["question"])
        facts = {k: v for k, v in t.collected_facts.items() if k != "marks_context"}
        facts.update({"document:"+k: v for k, v in t.document_statuses.items()})
        trace.append(dict(ms=ms, facts=facts, intent=t.current_intent, confirmed=sorted(t.confirmed_facts),
                          changed=sorted(t.changed), nodes=t.nodes, question=t.pending_question,
                          conflicts=sorted(t.conflicting_facts), path=t.selected_service_id,
                          response=t.assistant_response, checklist=bool(t.document_checklist)))
    expected = c["facts"]
    tp = sum(facts.get(k) == v for k, v in expected.items())
    checks = {"entities": facts == expected, "conflicts": sorted(t.conflicting_facts) == c["conflicts"]}
    if "intent" in c:
        checks["intent"] = t.current_intent == c["intent"]
    if "path" in c:
        checks["path"] = (bool(t.document_checklist and (t.selected_service_id or "").lower().endswith(c["path"].lower()))
                          if len(trace)>1 else t.pending_field == "income_amount" and bool(t.confirmation_fields))
    for k in ("education_level","previous_exam_level","marks_percentage","income_amount"):
        if k in expected:
            checks[k] = facts.get(k) == expected[k]
    if expected.get("document:income certificate") == "missing":
        checks["negation"] = facts.get("document:income certificate") == "missing"
    if c.get("correction"):
        checks["correction"] = checks["entities"] and checks["conflicts"]
    if len(expected)>=3:
        checks["multi_fact"] = checks["entities"]
    if len(trace)>1:
        remembered = {k:v for k,v in trace[0]["facts"].items() if expected.get(k)==v}
        if remembered:
            checks["retention"] = all(facts.get(k)==v for k,v in remembered.items())
    redundant = bool(t.pending_field in expected and not t.confirmation_fields and
                     t.pending_field not in c["conflicts"] and t.pending_field not in t.uncertain_facts)
    checks["complete"] = all(checks.values()) and not (claims or redundant)
    if len(trace)>1:
        checks["journey"] = checks["complete"]
    return dict(id=c["id"], language=c["language"], checks=checks, tp=tp, actual=len(facts),
                expected=len(expected), claims=claims, repeats=repeats, redundant=redundant,
                false_conflict=bool(t.conflicting_facts.keys()-set(c["conflicts"])), trace=trace)


def metrics(rows):
    out = {}
    for k in sorted(set().union(*(r["checks"] for r in rows))):
        vals = [r["checks"][k] for r in rows if k in r["checks"]]
        out[k] = [sum(vals),len(vals)]
    tp, actual, expected = (sum(r[k] for r in rows) for k in ("tp","actual","expected"))
    out.update(precision=[tp,actual], recall=[tp,expected], f1=[2*tp,actual+expected])
    for k in ("false_conflict", "redundant", "repeats", "claims"):
        out[k] = [sum(r[k] for r in rows),sum(len(r["trace"])-(k=="repeats") for r in rows)
                  if k in ("claims","repeats") else len(rows)]
    return out


async def main(mode):
    assert mode in ("before","results","revised","dev","check")
    data = (ROOT/"step19_7c_cases.json").read_text(encoding="utf8")
    assert hashlib.sha256(data.encode()).hexdigest()==DIGEST
    wf = Workflow(development=True,interactive=True)
    rows = [await replay(wf,c) for c in json.loads(data) if mode!="dev" or c["id"].startswith("d")]
    ms = [step["ms"] for row in rows for step in row["trace"]]
    groups = {key:metrics([r for r in rows if key in ("all",r["language"],r["id"][0])])
              for key in ("all","en","hi","hinglish","d","f") if key!="f" or mode!="dev"}
    result = dict(digest=DIGEST, groups=groups, cold_ms=ms[0], warm_ms=median(ms[1:]),
                  p95_ms=sorted(ms[1:])[int(.95*(len(ms)-1))],
                  failures=[r["id"] for r in rows if not r["checks"]["complete"]])
    print(result["groups"]["all"],result["warm_ms"])
    if mode=="dev":
        for r in rows:
            if not r["checks"]["complete"]:
                print(r["id"], r["trace"][-1]["facts"],r["trace"][-1]["conflicts"],r["trace"][-1]["intent"])
    if mode in ("before","results","revised"):
        with (ROOT/f"step19_7c_{mode}.json").open("x",encoding="utf8") as f:
            json.dump(result,f,ensure_ascii=False,indent=2)
        with (ROOT/f"step19_7c_{mode}_trace.jsonl").open("x",encoding="utf8") as f:
            for row in rows:
                print(json.dumps(row,ensure_ascii=False),file=f)


if __name__=="__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv)>1 else "check"))
