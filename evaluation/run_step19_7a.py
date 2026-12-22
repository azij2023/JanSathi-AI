"""Offline comparison. Use --before only against the original 0de91c6 checkout."""
import json
import sys
from collections import Counter
from pathlib import Path
from statistics import median
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from backend.voice.scoring import entities
from evaluation.score_step19_6 import metrics, ratio, rows, read
from evaluation.prepare_step19_6 import CACHE

before = "--before" in sys.argv
if not before:
    from backend.intelligence.normalization import interpret_income


def evaluate(cases):
    scores = Counter()
    totals = Counter()
    failures = {}
    latency = []
    for case in cases:
        text = ("income " if case["short"] else "") + case["text"]
        start = perf_counter_ns()
        facts = entities(text)
        latency.append((perf_counter_ns()-start)/1000)
        amount = facts.get("income_amount")
        status = "valid" if amount is not None else "absent"
        actual = dict(amount=amount, currency="INR" if amount is not None else None,
                      period=facts.get("income_period"), owner=facts.get("income_owner"))
        if not before:
            decision = interpret_income(text)
            status = decision.status
            if status in ("unsupported", "ambiguous") and decision.candidate:
                n = decision.candidate
                actual.update(amount=n.amount, currency=n.currency, period=n.period, owner=n.owner)
        def check(key, ok):
            scores[key] += int(ok)
            totals[key] += 1
        errors = []
        for key, value in actual.items():
            if case[key] is not None:
                check(key, value == case[key])
            if value != case[key]:
                errors.append(key)
            if value is not None:
                check("precision", value == case[key])
            if case[key] is not None:
                check("recall", value == case[key])
        if case["correction"]:
            check("correction", amount == case["amount"] and facts.get("correction") is True)
        if case["status"] != "valid":
            check("false_extraction", amount is not None)
        if case["amount"] != 0:
            check("false_zero", amount == 0)
        if case["status"] == "unsupported":
            check("unsupported", status == "unsupported" and amount is None)
        check("ambiguity", (status == "ambiguous") == (case["status"] == "ambiguous"))
        check("clarification", (status not in ("valid","absent")) == (case["status"] not in ("valid","absent")))
        if status != case["status"]:
            errors.append("status")
        if errors:
            failures[case["id"]] = errors
    return dict(count=len(cases), median_us=round(median(latency), 2), failures=failures,
                rates={k: ratio(scores[k], totals[k]) for k in totals},
                f1=ratio(2*scores["precision"], totals["precision"]+totals["recall"]))


def replay():
    refs = {r["id"]: r for r in read("step19_6_references.json")}
    for lang in ("hi_in","en_us"):
        for r in json.loads((CACHE/(lang+".json")).read_text(encoding="utf8")):
            refs[r["id"]] = r
    result = {}
    for name in ("base","small","base_options"):
        batch = rows(name)
        assert len(batch) == (121 if name == "base_options" else 208)
        pairs = [(refs.get(row["id"], {}),row) for row in batch]
        group = metrics(pairs)
        labeled = [(c,r) for c,r in pairs if "income_amount" in c.get("expected",{})]
        owner = [entities(r["transcript"]).get("income_owner") == c["expected"]["income_owner"]
                 for c,r in labeled if "income_owner" in c["expected"]]
        result[name] = dict(count=len(batch), rates=group["rates"], owner=ratio(sum(owner),len(owner)),
                            currency_accuracy=None, clarification_accuracy=None)
        if not before:
            result[name]["income_status"] = Counter(interpret_income(r["transcript"]).status for _,r in labeled)
    return result


if __name__ == "__main__":
    cases = read("step19_7a_cases.json")
    result = {k:evaluate([c for c in cases if k in ("all",c["language"],c["split"])])
              for k in ("en","hi","hinglish","dev","held","all")}
    result["speech"] = replay()
    path = ROOT/("step19_7a_before.json" if before else "step19_7a_results.json")
    with path.open("x" if before else "w", encoding="utf8") as out:
        json.dump(result,out,indent=2)
        out.write("\n")
    print(result["all"]["rates"],result["all"]["median_us"])
