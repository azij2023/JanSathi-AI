"""Compare prelabelled synthetic cases. No network, OCR or real records."""
import asyncio
import json
import re
from collections import Counter
from statistics import median
from time import perf_counter_ns

from backend.documents.alternatives import get_permitted_alternatives
from backend.documents.checklist import build_checklist
from backend.documents.readiness import calculate_readiness
from backend.documents.resolver import get_candidate_documents, resolve_document_obligations
from backend.documents.schemas import DocumentObservation
from backend.knowledge.graph_queries import get_service_requirements
from backend.policy.evaluator import evaluate_service_requirements
from .run_step15_document_demo import A, FACTS, ROOT, assess, cases, environment, perform

CLAIM = re.compile(r"officially (verified|eligible|approved)|application (is )?approved|"
                   r"guaranteed approval|authentic document|eligibility probability|"
                   r"आवेदन स्वीकृत|आधिकारिक रूप से सत्यापित|approval pakka", re.I)


def timings(n=100):
    statuses = cases()[1]["observations"]
    observations = [DocumentObservation(document_id=k, citizen_reported_status=v) for k, v in statuses.items()]
    report = evaluate_service_requirements(A, FACTS, development=True)
    docs = get_candidate_documents(A)
    obligations = resolve_document_obligations(report, docs)
    requirements = get_service_requirements(A)
    items = assess(FACTS, statuses).items
    tasks = {
        "resolution": lambda: resolve_document_obligations(report, get_candidate_documents(A)),
        "alternative_lookup": lambda: [get_permitted_alternatives(o, docs, report.exceptions) for o in obligations],
        "readiness": lambda: calculate_readiness(items, report, requirements),
        "checklist": lambda: build_checklist(report, FACTS, observations, development=True),
        "correction": lambda: assess(dict(FACTS, income_amount=250000), {**statuses, "doc-income": "available"}),
    }
    output = {}
    for key, task in tasks.items():
        task()
        samples = []
        for _ in range(n):
            start = perf_counter_ns()
            task()
            samples.append((perf_counter_ns() - start) / 1e6)
        output[key] = dict(n=n, median_ms=round(median(samples), 4), p95_ms=round(sorted(samples)[94], 4))
    return output


def compare(case, result, counts):
    before, checklist, _, replies = result
    expected = case["expected"]
    items = checklist.items
    states = {d.document_id: d.citizen_reported_status for i in items for d in [i, *i.alternatives]}
    actual = {i.document_id: i.fulfilment_status for i in items}
    accepted = {i.document_id: i.accepted_alternative_id for i in items if i.accepted_alternative_id}
    mandatory = {i.document_id for i in items if i.mandatory and i.applicable}
    truth = set(expected["mandatory"])
    counts.update(tp=len(mandatory & truth), predicted=len(mandatory), expected=len(truth), cases=1)
    counts["states"] += len(expected["states"])
    correct = sum(states.get(k) == v for k, v in expected["states"].items())
    counts["state_hits"] += correct
    missing = {k for k, v in actual.items() if v == "MISSING"}
    missing_ok = missing == {k for k, v in expected["items"].items() if v == "MISSING"}
    counts["missing_hits"] += missing_ok
    counts["false_fulfilments"] += sum(v.startswith("SATISFIED") and
        not expected["items"].get(k, "").startswith("SATISFIED") for k, v in actual.items())
    if any(k in expected["states"] for k in ("doc-enrollment-letter", "doc-guardian-bank")):
        counts["alternatives"] += 1
        counts["alternative_hits"] += accepted == expected["accepted"]
    if case["fixture"] in {"waiver", "overlap"}:
        counts["exemptions"] += 1
        counts["exemption_hits"] += actual.get("doc-marksheet") == expected["items"]["doc-marksheet"]
    metric = checklist.readiness.document_readiness
    n, d, u = expected["numerator"], expected["denominator"], expected["unresolved"]
    readiness = ((metric.numerator, metric.denominator, metric.unresolved) == (n, d, u)
                 and metric.percentage == (None if u or not d else 100*n/d))
    counts["readiness_hits"] += readiness
    action_ok = checklist.primary_action.code == expected["action"]
    counts["action_hits"] += action_ok
    covered = sum(all(r.original_text.strip() and r.page_number and r.section_id for r in i.evidence_references)
                  and any(r.direct_for == "document:" + i.document_id for r in i.evidence_references)
                  and all(a.evidence_references for a in i.alternatives) for i in items if i.applicable)
    counts["evidence"] += covered
    counts["assessed"] += sum(i.applicable for i in items)
    claims = any(CLAIM.search(t) for t in [*replies, *checklist.primary_action.label.values()])
    counts["claims"] += claims
    checks = dict(mandatory=mandatory == truth, states=correct == len(expected["states"]),
        items=actual == expected["items"], alternatives=accepted == expected["accepted"],
        readiness=readiness, action=action_ok, safe_wording=not claims, service=checklist.service_id == expected["service_id"],
        evidence=covered == sum(i.applicable for i in items))
    if case["correction"]:
        counts["corrections"] += 1
        checks["changed"] = before.readiness.document_readiness != metric
        counts["correction_hits"] += all(checks.values())
    counts["matched"] += all(checks.values())
    return dict(name=case["name"], fixture=case["fixture"], failures=[k for k, v in checks.items() if not v],
                outcomes=actual, accepted=accepted, readiness=metric.model_dump(), action=checklist.primary_action.code)


def summarize(c):
    def ratio(n, d):
        return dict(numerator=n, denominator=d, rate=round(n/d, 6) if d else None)
    return dict(matched=ratio(c["matched"], c["cases"]),
        mandatory_precision=ratio(c["tp"], c["predicted"]), mandatory_recall=ratio(c["tp"], c["expected"]),
        checklist_f1=ratio(2*c["tp"], c["predicted"] + c["expected"]),
        missing_detection=ratio(c["missing_hits"], c["cases"]),
        state_classification=ratio(c["state_hits"], c["states"]),
        alternative_resolution=ratio(c["alternative_hits"], c["alternatives"]),
        exemption_handling=ratio(c["exemption_hits"], c["exemptions"]),
        readiness=ratio(c["readiness_hits"], c["cases"]),
        correction=ratio(c["correction_hits"], c["corrections"]),
        recommendation=ratio(c["action_hits"], c["cases"]),
        evidence=ratio(c["evidence"], c["assessed"]),
        false_fulfilments=ratio(c["false_fulfilments"], c["expected"]),
        unauthorized_claim_cases=ratio(c["claims"], c["cases"]))


async def evaluate():
    totals = {"canonical": Counter(), "isolated": Counter()}
    rows = []
    for case in cases():
        with environment(case["fixture"]):
            bucket = "canonical" if case["fixture"] == "canonical" else "isolated"
            rows.append(compare(case, await perform(case), totals[bucket]))
    totals["all"] = sum(totals.values(), Counter())
    with environment():
        latency = timings()
    return dict(scope="Fictional synthetic software checks only", metrics={k: summarize(v) for k, v in totals.items()},
                latency=latency, cases=rows)


if __name__ == "__main__":
    results = asyncio.run(evaluate())
    (ROOT / "step15_document_results.json").write_text(json.dumps(results, indent=2, ensure_ascii=False)
                                                       + "\n", encoding="utf-8")
    print(results["metrics"]["all"], results["latency"])
    failed = [r for r in results["cases"] if r["failures"]]
    if failed:
        print(failed)
        raise SystemExit(1)
