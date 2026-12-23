"""Score local synthetic decodes against a fresh copy of each pending question."""
from run_step19_7d import ROOT, asyncio, offline, seeds, observed, perf_counter, json, median
from backend.voice.scoring import errors
from backend.voice.roman import roman_hindi
from prepare_step19_6 import CACHE
from backend.workflow.suggestions import expected, Selection, resolve
from backend.workflow.graph import compile_graph
from backend.workflow.service import offline as generator
from backend.workflow.recovery import classify_status


def timed_node(name,handler):
    async def measured(state):
        start=perf_counter()
        result=await handler(state)
        timings.setdefault(name,[]).append(1000*(perf_counter()-start))
        return result
    return measured


timings = {}


async def assist(wf, state, key, target):
    # Scripted user knows the intended answer. Only use options actually offered.
    q = expected(state)
    if not q:
        return False
    value = {"yes":"correct","pending":"waiting","no":"change_income"}.get(target,target)
    if q.field=="status_candidate" and target=="enrolled":
        value="yes"
    if value not in {o.value for o in q.options}:
        return False
    answer=resolve(state,Selection(question_id=q.question_id,value=value))
    turn=await wf._turn(state.snapshot(),answer,"hinglish",perf_counter())
    return observed(key,turn)==target


async def main():
    wf = offline()
    states = await seeds(wf)
    cases = {c["id"]:c for c in json.loads((ROOT/"step19_7d_audio_cases.json").read_text(encoding="utf8"))}
    wf.graph = compile_graph(generator,instrument=timed_node)
    groups = {}
    button_hits=[]
    normalization=[]
    for path in sorted(CACHE.glob("d19_*.jsonl")):
        for line in path.read_text(encoding="utf8").splitlines():
            r = json.loads(line)
            group = "/".join(r[k] for k in ("model","mode","variant"))
            case = cases[r["id"]]
            n = int(r["id"].split("_")[1])
            key = "d" if n in (9,10,17) else "i" if n in (11,12,18,20) else "s"
            t = None
            actual = "open"
            if group=="indic_multi_rnnt/hi/clean" and key=="s":
                text=(roman_hindi(r["text"]) or r["text"]).casefold()
                start=perf_counter()
                for _ in range(100):
                    classify_status(text)
                normalization.append(10*(perf_counter()-start))
            if r["text"].strip() and len(r["text"])<=2000:
                t = await wf._turn(states[key].model_copy(deep=True), roman_hindi(r["text"]) or r["text"],
                                   "hinglish", perf_counter())
                actual = observed(key,t)
            target = case["expected"] if r["variant"]!="silence" else "open"
            if group=="indic_multi_rnnt/hi/clean" and actual!=target and t:
                if await assist(wf,t,key,target):
                    button_hits.append(n)
            groups.setdefault(group,{})[n] = dict(id=n,task=key,actual=actual,target=target,
                correct=actual==target,errors=errors(case["reference"],r["text"]),ms=r["ms"],
                peak=r["peak_mib"],init=r["init_ms"])
    metrics = {}
    primary = groups["indic_multi_rnnt/hi/clean"]
    uncertain = {"open","propose","stopped"}
    for name,items in groups.items():
        if name.endswith("silence"):
            continue
        rows = list(items.values())
        times = sorted(r["ms"] for r in rows)
        def count(test):
            return sum(test(r) for r in rows)
        def rate(key):
            return round(sum(r["errors"][key][0] for r in rows)/sum(r["errors"][key][1] for r in rows),4)
        hits = count(lambda r:r["correct"])
        attempted = count(lambda r:r["actual"] not in uncertain)
        retries = [r for i,r in items.items() if primary[i]["actual"] in uncertain]
        metrics[name] = dict(n=len(rows),hits=hits,wer=rate("wer"),normalized=rate("normalized_wer"),
            f1=round(2*hits/(attempted+len(rows)),4), enrollment=count(lambda r:r["task"]=="s" and r["correct"]),
            negatives=count(lambda r:r["target"]=="missing" and r["correct"]),
            false_positive=count(lambda r:not r["correct"] and r["actual"] in ("yes","enrolled","available")),
            wrong_confirm=count(lambda r:not r["correct"] and r["actual"]=="yes"),
            recovered=sum(r["correct"] for r in retries),retry_candidates=len(retries),
            median=median(times),p95=times[(95*len(times)-1)//100],peak=max(r["peak"] for r in rows),
            init=rows[0]["init"])
        print(name, hits,len(rows),metrics[name]["recovered"])
    metrics["indic_multi_rnnt/hi/clean"]["button_recoveries"]=len(button_hits)
    profile={k:round(median(v),4) for k,v in timings.items()}
    profile["status_classifier"]=round(median(normalization),4)
    print("Additional assisted answers",button_hits,profile)
    (ROOT/"step19_7d_audio.json").write_text(json.dumps(dict(metrics=metrics,groups=groups,assisted=button_hits,median_ms=profile),indent=2),encoding="utf8")


if __name__=="__main__":
    asyncio.run(main())
