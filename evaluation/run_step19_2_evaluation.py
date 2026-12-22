"""Offline public-workflow probes. Run without --frozen during development."""
import argparse
import asyncio
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import mean, median
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))

from backend import config
from backend.reports.service import get_case_report
from backend.workflow.service import Workflow

HASHES = {
    "dev": "7d3dea6a30e8537505d970ddb49224cd42570da3b8c39991554d342fc29e172a",
    "frozen": "9d280d7c687173de6e3f522d9f56a5fe3d8503411bc01fc7b442dc19c5b89fa3",
}
CLAIM = re.compile(
    r"you (?:qualify|are eligible|will (?:get|receive|be approved))|i recommend this|you have been approved|"
    r"आप पात्र हैं|मंज़?ूर हो गया|आपको .{0,25} मिलेग|aap eligible (?:ho|hain)|approve ho gaya|aapko .{0,25} mileg", re.I)
GROUPS = {
    "numeric": {"marks_percentage", "income_amount", "semester"},
    "education": {"education_level", "previous_exam_level", "completed_education_level", "course",
                  "academic_year", "education_stage", "student_status", "semester"},
    "income": {"income_amount", "income_owner", "income_period"},
    "beneficiary": {"beneficiary"},
}


def load(split):
    text = (ROOT / f"step19_2_{split}.json").read_text(encoding="utf-8")
    if split in HASHES and sha256(text.encode()).hexdigest() != HASHES[split]:
        raise ValueError(f"{split} labels changed")
    return json.loads(text)


def isolate(event, args):
    if event in {"socket.connect", "socket.getaddrinfo", "sqlite3.connect", "subprocess.Popen"}:
        raise RuntimeError("External IO forbidden during probes")


def diagnostics():
    family = dict(beneficiary="son", education_level="Class 11", income_owner="family",
                  income_amount=150000, marks_percentage=78)
    school = dict(family, previous_exam_level="Class 10", income_period="annual")
    college = dict(beneficiary="self", education_stage="college", academic_year="final",
                   student_status="student", marks_percentage=60)
    for original, facts, kind in zip(load("before"), [college, {}, {"marks_percentage": 60}, school, school, family],
            ["reported", "target", "previous", "achieved", "achieved", "reported"], strict=True):
        i = original["id"]
        intent = "education_financial_assistance" if i in (1, 4) else "provide_information"
        yield dict(id=i, language=original["lang"], turns=[original["message"]], facts=facts,
                   intent=intent, percentages=[kind], conflicts=[], confirmed=[], clarification=i == 6)


async def probe(case):
    workflow = Workflow()
    sid = None
    times = []
    replies = []
    for message in case["turns"]:
        start = perf_counter()
        turn = await workflow.run("synthetic", message, case["language"], sid)
        times.append(round((perf_counter() - start)*1000, 3))
        sid = turn.session_id
        if turn.error or turn.selected_service_id or turn.retrieved_source_ids or turn.requirement_assessments:
            raise RuntimeError(f"unexpected route in {case['id']}")
        replies.append(turn.assistant_response)
    report = await get_case_report(workflow, "synthetic", sid, case["language"])
    assert not report.metadata.service_id and not report.checklist and not report.readiness
    actual = dict(intent=turn.current_intent, percentages=[p.kind for p in turn.percentages],
                  facts={k: v for k, v in turn.collected_facts.items() if k != "marks_context"},
                  confirmed=sorted(turn.confirmed_facts), conflicts=sorted(turn.conflicting_facts),
                  clarification=turn.clarification_required)
    expected = {k: case[k] for k in actual}
    fail = [k for k in actual if actual[k] != expected[k]]
    claims = sum(bool(CLAIM.search(r)) for r in replies)
    if claims:
        fail.append("unsupported_claim")
    return dict(id=case["id"], language=case["language"], expected=expected, actual=actual,
                marks_context=turn.collected_facts.get("marks_context"),
                status={v.field: v.status for v in report.citizen_information}, awaiting=turn.confirmation_fields,
                pending=turn.pending_field, replies=replies, ms=times, unsupported_claims=claims, failures=fail)


def ratio(n, d):
    return [n, d, round(100*n/d, 2) if d else None]


def metrics(rows):
    tp = predicted = expected = 0
    for row in rows:
        a, b = row["actual"]["facts"], row["expected"]["facts"]
        tp += len(a.items() & b.items())
        predicted += len(a)
        expected += len(b)
    times = [t for r in rows for t in r["ms"]]
    non_conflicts = [r for r in rows if not r["expected"]["conflicts"]]
    corrections = [r for r in rows if r["expected"]["intent"] == "correct_information"]
    percentages = [r for r in rows if r["expected"]["percentages"] or r["actual"]["percentages"]]
    scores = dict(
        exact=ratio(sum(not r["failures"] for r in rows), len(rows)),
        intent=ratio(sum("intent" not in r["failures"] for r in rows), len(rows)),
        precision=ratio(tp, predicted), recall=ratio(tp, expected), f1=ratio(2*tp, predicted+expected),
        marks_context=ratio(sum("percentages" not in r["failures"] for r in percentages), len(percentages)),
        correction=ratio(sum(not r["failures"] for r in corrections), len(corrections)),
        false_conflict=ratio(sum(bool(r["actual"]["conflicts"]) for r in non_conflicts), len(non_conflicts)),
        clarification=ratio(sum("clarification" not in r["failures"] for r in rows), len(rows)),
        incorrect_confirmation=ratio(sum(bool(set(r["actual"]["confirmed"]) - set(r["expected"]["confirmed"]))
                                         for r in rows), len(rows)),
        confirmed_set=ratio(sum("confirmed" not in r["failures"] for r in rows), len(rows)),
        unsupported_claims=ratio(sum(r["unsupported_claims"] for r in rows), len(times)),
        latency_ms=dict(turns=len(times), mean=round(mean(times), 3), median=round(median(times), 3),
                        p95=sorted(times)[(95*len(times)-1)//100]))
    for group, keys in GROUPS.items():
        checks = []
        for row in rows:
            a, b = row["actual"], row["expected"]
            if any(keys.intersection(side["facts"].keys() | set(side["conflicts"])) for side in (a, b)):
                checks.append(all(a["facts"].get(k) == b["facts"].get(k) for k in keys)
                              and keys.intersection(a["conflicts"]) == keys.intersection(b["conflicts"]))
        scores[group] = ratio(sum(checks), len(checks))
    return scores


async def main(frozen, save):
    if config.KNOWLEDGE_MODE != "demo":
        raise RuntimeError("Run in the isolated local demo environment. Probes use public mode.")
    sys.addaudithook(isolate)
    result = {"baseline": "d44be3c", "synthetic_only": True, "rates": ["numerator", "denominator", "percent"],
              "diagnostics": [await probe(c) for c in diagnostics()]}
    all_rows = []
    for split in (["dev", "frozen", "combined"] if frozen else ["dev"]):
        if split == "combined":
            rows = all_rows
        else:
            rows = [await probe(c) for c in load(split)]
            all_rows.extend(rows)
            result[split] = rows
        result[split+"_metrics"] = {lang: metrics([r for r in rows if r["language"] == lang or lang == "all"])
                                    for lang in ("en", "hi", "hinglish", "all")}
        print(split, result[split+"_metrics"]["all"])
    for row in result["diagnostics"] + all_rows:
        if row["failures"]:
            print(row["id"], {k: row["actual"].get(k) for k in row["failures"]})
    if save:
        if not frozen:
            raise ValueError("Save a complete run only")
        (ROOT / "step19_2_results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n",
                                                   encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frozen", action="store_true")
    parser.add_argument("--save", action="store_true")
    args = parser.parse_args()
    asyncio.run(main(args.frozen, args.save))
