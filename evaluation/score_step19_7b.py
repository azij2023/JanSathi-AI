"""Rescore retained outputs alongside fresh trials. Publish no audio or decoded text."""
from collections import defaultdict
import json
from statistics import median

from run_step19_7b_audio import CASES, ROOT, references, sample, jobs, sha256
from score_step19_6 import metrics, ratio, rows
from backend.voice.scoring import compare
from backend.intelligence.normalization import normalize_income_details, normalize_indian_number


def extra(case, row):
    if "expected" not in case:
        return {}
    result = compare(case,row["transcript"])
    expected, actual = case["expected"],result["extracted"]
    flags = dict(false_fact=bool(actual.items()-expected.items()),
                 false_zero=actual.get("income_amount")==0 and expected.get("income_amount")!=0,
                 review=bool(row["review_reasons"] or row.get("signal_warnings") or
                             result["income_status"] not in {"valid","absent"}))
    if "income_owner" in expected:
        flags["owner"] = expected["income_owner"] == actual.get("income_owner")
    if "income_amount" in expected:
        flags["currency"] = result["currency"] == "INR"
    return flags


def summarize(pairs):
    scores = metrics([(c,dict(r,cold=True) if r.get("error") else r) for c,r in pairs])
    checks = defaultdict(list)
    for c,r in pairs:
        for k,v in extra(c,r).items():
            checks[k].append(v)
        checks["failure"].append(bool(r.get("error")))
    for k,v in checks.items():
        scores["rates"][k] = ratio(sum(v),len(v))
    scores["seconds"] = round(sum(r["audio_duration_seconds"] for _,r in pairs),2)
    return scores


def aggregate(model, refs):
    old = rows(model)
    fresh = rows("b_"+model+"_4")
    two = rows("b_"+model+"_2")
    def index(records):
        return {(r["id"],r["condition"],r["mode"]):r for r in records}
    assert set(index(fresh)) == set(jobs(refs,4)) and len(fresh)==len(index(fresh))
    assert set(index(two)) == set(jobs(refs,2))
    full = index(old)
    for key,row in index(fresh).items():
        if key in full:
            assert row["pcm"] == full[key]["pcm"]
        full[key] = row
    bins = defaultdict(list)
    for key,c in refs.items():
        lang = c["language"]
        source = "human" if "filename" in c else "synthetic"
        if key=="paragraph":
            continue
        for mode in (["hi","auto","en"] if lang=="hinglish" else ["en" if lang=="en" else "hi","auto"]):
            if (key,"clean",mode) not in full:
                continue
            row = full[key,"clean",mode]
            for group in [source,"all"]:
                bins[group,lang,mode,"clean"].append((c,row))
            if source=="synthetic":
                bins[source,lang,mode,c["split"]].append((c,row))
    for r in old:
        if r["condition"] in {"noise10","noise20","fast","slow","leading","trailing","quiet"}:
            c = refs[r["id"]]
            bins["synthetic",c["language"],r["mode"],r["condition"]].append((c,r))
    groups = [dict(model=model,source=s,language=l,mode=m,condition=e,**summarize(pairs))
              for (s,l,m,e),pairs in bins.items() if e!="clean" or m!="auto" or l=="hinglish"]
    cases = {}
    for letter,key in dict(**CASES, paragraph="paragraph").items():
        r = full[key,"clean","en" if key=="en02" else "hi"]
        score = compare(refs[key],r["transcript"])
        cases[letter] = dict(missing_or_wrong=score["mismatches"], currency=score["currency"],
                             script=r.get("output_script"), review=r["review_reasons"],
                             error=r.get("error"), ms=r["processing_time_ms"])
        if letter=="G":
            n = normalize_income_details(r["transcript"])
            prior = normalize_indian_number(n.previous_value_text) if n and n.previous_value_text else None
            cases[letter]["previous_correct"] = bool(prior and prior.value==150000)
    options = {}
    for effect in ("clean","noisy","filtered","threads2"):
        selection = two if effect=="threads2" else [full[k,effect,m] for k,_,m in jobs(refs,2)]
        options[effect] = summarize([(refs[r["id"]],r) for r in selection])
    successful = [r for r in fresh if not r.get("error")]
    first = fresh[0]
    startup = dict(first_ms=first.get("wall_ms"),initialization_ms=first.get("initialization_ms"),
                   peak_mib=max((r["peak_mib"] for r in successful),default=None),
                   median_cpu=round(median(r["cpu"] for r in successful),2) if successful else None,
                   median_prep_ms=median(r["prep_ms"] for r in fresh),count=len(fresh)+len(two),
                   failures=sum(bool(r.get("error")) for r in fresh+two))
    return groups, startup, cases, options, {k:r["pcm"] for k,r in full.items()}


def main():
    refs = references()
    result = dict(groups=[],startup={},cases={},options={},recommendation="base",
                  hardware="Core i5-13420H · 16 GB · CPU INT8 · 4 threads · beam 5",
                  unavailable=["IndicConformer Hindi","IndicConformer Multilingual"])
    previous = None
    for model in ("base","small"):
        groups,start,cases,options,digests = aggregate(model,refs)
        if previous is not None:
            assert previous == digests
        previous = digests
        result["groups"].extend(groups)
        result["startup"][model] = start
        result["cases"][model] = cases
        result["options"][model] = options
        print(model,start)
        for g in groups:
            if g["condition"]=="clean" and g["source"]=="all":
                print(g["language"],g["mode"],g["count"],g["median_ms"],
                      *(g["rates"].get(k) for k in ["wer","normalized_wer","numeric","f1"]))
    result["fingerprints"] = {k:sha256(sample(k,"clean").samples.tobytes()).hexdigest() for k in refs}
    assert all(previous[k,"clean","en" if c["language"]=="en" else "hi"]==result["fingerprints"][k]
               for k,c in refs.items())
    (ROOT/"step19_7b_results.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
