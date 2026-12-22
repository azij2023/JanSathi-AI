"""Project fixed, synthetic benchmark artifacts into comparable measurement series."""
import json
from functools import lru_cache
from math import ceil
from statistics import mean, median

from backend import config
from backend.knowledge.graph_builder import get_graph_summary
from .schemas import Metric

ROOT = config.ROOT / "evaluation"
HYBRID = "lexical+semantic+graph"
METHODS = {"lexical": "BM25", "semantic": "E5", "graph": "Graph",
           "lexical+graph": "BM25 + graph", HYBRID: "Hybrid RRF"}
RETRIEVAL = "Step 12 · retrieval"
EXTRACTION = "Step 18 · 7.5 rerun"
POLICY = "Step 14 · policy"
DOCUMENTS = "Step 15 · documents"
LIVE = "Step 7.4 · hybrid"
WORKFLOW = "Step 13 · workflow"


@lru_cache(maxsize=20)
def artifact(name):
    # Called with module constants only. Never resolve a URL parameter as a file.
    try:
        return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def measure(dataset, mode, size, limitation, timestamp=None):
    def metric(group, name, value, definition, unit="%", series=""):
        num = den = None
        if isinstance(value, (list, tuple)):
            num, den = value[:2]
            if not 0 <= num <= den:
                raise ValueError("Invalid ratio")
            value = (num / den * (100 if unit == "%" else 1)) if den else None
        return Metric(group=group, name=name, unit=unit, value=value, definition=definition,
                      numerator=num, denominator=den, dataset=dataset, mode=mode, size=size,
                      timestamp=timestamp, limitation=limitation, series=series)
    return metric


def graph_metrics():
    g = get_graph_summary()
    m = measure("Step 11 · demo graph", "Fictional · deterministic", g["nodes"],
                "A citation link alone cannot establish factual entailment.")
    yield m("Knowledge", "Graph nodes", g["nodes"], "Validated records across all services.", "count")
    yield m("Knowledge", "Relationships", g["edges"], "Directed, typed NetworkX edges.", "count")
    yield m("Knowledge", "Evidence coverage", [g["covered"], g["expected"]],
            "Material nodes with a direct supporting source.")


def retrieval():
    data = artifact("step12_retrieval_results")
    if data["fictional"] is not True:
        raise ValueError
    for split in ("overall", "development", "held_out"):
        baseline = None
        for key, label in METHODS.items():
            run = data["methods"][key]
            cases = [(c["id"], c["expected"]) for c in run["cases"] if split == "overall" or c["split"] == split]
            r = run["overall"] if split == "overall" else run["groups"][split]
            if not cases or r["n"] != len(cases) or (baseline is not None and baseline != cases):
                raise ValueError
            baseline = cases
            m = measure(RETRIEVAL, "Synthetic · " + split.replace("_", " "), r["n"],
                        "Ranks use answerable queries only. Timings include rejection cases. Small fictional corpus.")
            for field, name, note in [("hit1", "Hit rate @1", "Expected source ranked first."),
                                      ("hit3", "Hit rate @3", "Expected source among first three."),
                                      ("mrr", "MRR", "Mean reciprocal rank of the first expected source.")]:
                yield m("Retrieval", name, r[field], note, "ratio" if field == "mrr" else "%", label)
            for name, ms in zip(("Mean", "Median", "P95"), r["latency_ms"], strict=True):
                yield m("Retrieval", name, ms, name + " query latency.", "ms", label)
    for phase, size in [("cold", 1), ("warm", 30)]:
        for component, ms in data[phase + "_ms"].items():
            m = measure(RETRIEVAL, "Synthetic · " + phase, size, "Machine-specific component timings.")
            yield m("Performance", component.upper() + " · " + phase, ms,
                    "Startup step." if phase == "cold" else "Median of three ten-call batch means.", "ms")


def extraction():
    d = artifact("step18_extraction")
    n = len(d["cases"])
    if not n or not d["synthetic_only"] or d["case_count"] != n or d["live_calls"] != 0:
        raise ValueError
    m = measure(EXTRACTION, "Synthetic · offline deterministic", n, "Repeated synthetic test set. No provider inference.", d["recorded"])
    x = d["metrics"]
    for key, name, total, note in [
        ("deterministic_intent_accuracy", "Intent accuracy", "total", "Correct deterministic intent."),
        ("entity_precision", "Entity precision", "predicted", "Exact matches per predicted field."),
        ("entity_recall", "Entity recall", "expected", "Exact matches per expected field."),
        ("correction_accuracy", "Correction handling", "total", "Matches on the correction subset."),
        ("document_state_accuracy", "Document states", "total", "Correct extracted document states.")]:
        yield m("Understanding", name, (x[key]["correct"], x[key][total]), note)
    p, r = x["entity_precision"], x["entity_recall"]
    yield m("Understanding", "Entity F1", (2*p["correct"], p["predicted"] + r["expected"]),
            "Twice exact matches divided by predicted plus expected fields.")
    labels = {c["id"]: c["language"] for c in artifact("step7_5_fresh_cases")["cases"]}
    for lang, title in (("en", "English"), ("hi", "Hindi"), ("hinglish", "Hinglish")):
        rows = [c for c in d["cases"] if labels[c["id"]] == lang]
        language_metric = measure(EXTRACTION, "Synthetic · offline deterministic", len(rows),
                                  "Small authored language subset.", d["recorded"])
        yield language_metric("Language", "Intent accuracy",
                [sum(c["expected_intent"] == c["actual_deterministic_intent"] for c in rows), len(rows)],
                "Intent matches grouped by authored language label.", series=title)


def legacy():
    d = artifact("step18_extraction")
    archive = artifact("step7_3_offline_results")
    if not d["synthetic_only"] or not archive["synthetic_data_only"]:
        raise ValueError
    for split in ("development", "held_out"):
        for run, label in [(d["legacy"], "Rerun"), (archive, "Original")]:
            summary = run[split]
            m = measure("Step 7.3 · " + label, "Synthetic · offline · " + split.replace("_", " "),
                        summary["intent_rule_accuracy"]["total"],
                        "Historical split reused for regression. Unknown intents count as misses.",
                        d["recorded"] if label == "Rerun" else None)
            for field, name in [("intent_rule_accuracy", "Intent accuracy"), ("field_level_precision", "Precision"),
                                ("field_level_recall", "Recall")]:
                x = summary[field]
                yield m("Legacy", name, (x["correct"], x["total"]),
                        "Exact rule intent or original Step 7.3 field set.", series=split.replace("_", " "))


def archived_extraction():
    d = artifact("step7_5_reliability_results")
    if not d["synthetic_only"] or not d["cases"]:
        raise ValueError
    m = measure("Step 7.5 · original", "Historical · offline", len(d["cases"]),
                "Same cases as the Step 18 rerun. Do not count twice.")
    x = d["metrics"]
    for key, name, total in [("entity_precision", "Entity precision", "predicted"),
                             ("entity_recall", "Entity recall", "expected"),
                             ("document_state_accuracy", "Document states", "total")]:
        yield m("Archive", name, (x[key]["correct"], x[key][total]), "Original exact matches.")


def policy():
    p = artifact("step14_policy_results")
    x = p["metrics"]
    n = len(p["cases"])
    if not n or x["overall"][1] != n or not p["fictional"]:
        raise ValueError
    m = measure(POLICY, "Synthetic · deterministic", n, "Includes isolated fixtures. No official decisions.")
    yield m("Assessments", "Policy accuracy", x["overall"], "Cases matching predefined outcomes.")
    for label, count in [("Total", n), ("Passed", x["overall"][0]), ("Failed", len(p["failures"])),
                         ("Human review", sum(c["actual"] == "HUMAN_REVIEW" for c in p["cases"])),
                         ("Missing information", sum(c["actual"] == "INFORMATION_MISSING" for c in p["cases"])),
                         ("Exception group", x["exception"][1])]:
        yield m("Policy", label, count, "Case count. Groups and actual outcomes can overlap.", "count")
    m = measure(POLICY, "Synthetic · deterministic", 250, "Repeated on the same fixture.")
    yield m("Performance", "Policy service", p["latency_ms"]["service"], "Median of five 50-call batch means.", "ms")


def documents():
    d = artifact("step15_document_results")
    x = d["metrics"]["all"]
    n = len(d["cases"])
    if not n or x["matched"]["denominator"] != n:
        raise ValueError
    m = measure(DOCUMENTS, "Synthetic · deterministic", n,
                "Self-reports and isolated fixtures. Exemptions use test fixtures only.")
    for key, label, note in [
        ("matched", "Document accuracy", "All expected case checks matched."),
        ("state_classification", "Document states", "Exact citizen-reported state matches."),
        ("alternative_resolution", "Alternatives", "Alternative resolution subset."),
        ("exemption_handling", "Exemptions", "Exemption subset."),
        ("missing_detection", "Missing documents", "Correct missing set per case.")]:
        yield m("Assessments" if key == "matched" else "Documents", label,
                (x[key]["numerator"], x[key]["denominator"]), note)
    expected = {c["name"]: c["expected"]["items"] for c in artifact("step15_document_cases")
                if c["fixture"] == "threshold"}
    checks = [c["outcomes"].get("doc-income") == expected[c["name"]]["doc-income"]
              for c in d["cases"] if c["name"] in expected]
    yield m("Documents", "Conditional income", [sum(checks), len(checks)], "Income outcome on threshold fixtures.")
    timing = d["latency"]["checklist"]
    m = measure(DOCUMENTS, "Synthetic · deterministic", timing["n"], "Repeated checklist microbenchmark.")
    for stat in ("median", "p95"):
        yield m("Performance", "Checklist " + stat, timing[stat + "_ms"], "Complete checklist generation.", "ms")


def workflow():
    d = artifact("step13_workflow_results")
    times = sorted(t["ms"] for group in d["scenarios"].values() for t in group)
    if not d["fictional"] or not times or len(times) != d["turns"]:
        raise ValueError
    m = measure(WORKFLOW, "Synthetic · offline", len(times), "Historical workflow turns, including startup. No network.")
    for name, ms in [("Average", mean(times)), ("Median", median(times)), ("P95", times[ceil(.95*len(times))-1])]:
        yield m("Turn latency", name, ms, "Whole workflow turn. P95 uses nearest rank.", "ms")


def live():
    d = artifact("step7_4_live_results")
    if not d["synthetic_data_only"] or not d["hybrid_results"]:
        raise ValueError
    x = d["hybrid_metrics"]
    m = measure(LIVE, "Historical · live provider", len(d["hybrid_results"]),
                "Small synthetic hybrid run. Direct provider probes excluded. Costs unavailable.", d["created_at_utc"])
    for key, label in [("resolved_locally", "Local processing"), ("groq_required", "Groq invocation")]:
        yield m("Routing", label, [x[key]["count"], x[key]["total"]], "Share of historical hybrid cases.")
    yield m("Performance", "API calls", sum(c["groq_invoked"] for c in d["hybrid_results"]),
            "Hybrid requests invoking Groq.", "count")
    yield m("Performance", "Known tokens", x["provider_usage"]["total_tokens_known"],
            f'Usage available for {x["provider_usage"]["calls_with_usage_metadata"]} calls.', "count")
    yield m("Performance", "API cost", None, "No billing data recorded.", "count")


def metrics(overview=False):
    rows = []
    for fn, dataset in [(graph_metrics, "Graph"), (retrieval, RETRIEVAL), (policy, POLICY), (documents, DOCUMENTS),
                        (extraction, EXTRACTION), (legacy, "Step 7.3"), (archived_extraction, "Step 7.5"),
                        (workflow, WORKFLOW), (live, LIVE)]:
        try:
            batch = list(fn())
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            batch = [measure(dataset, "Unavailable", 0, "Missing, empty or incompatible artifact.")(
                "Unavailable", dataset, None, "No valid measurements.", "count")]
        rows.extend(batch)
    if not overview:
        return rows
    result = [r for r in rows if r.group in {"Knowledge", "Assessments", "Understanding", "Routing", "Turn latency",
                                              "Unavailable"} or (r.group == "Retrieval" and r.series == "Hybrid RRF"
                                              and r.mode.endswith("overall") and r.unit != "ms")]
    samples = {r.dataset: r.size for r in result if r.dataset in {RETRIEVAL, EXTRACTION, POLICY, DOCUMENTS}}
    samples["Step 7.3 rerun"] = sum(r.size for r in rows if r.group == "Legacy" and r.name == "Intent accuracy"
                                    and r.dataset.endswith("Rerun"))
    if all(samples.values()) and len(samples) == 5:
        result.insert(3, measure("Steps 7.3, 7.5, 12, 14, 15", "Synthetic · case count", sum(samples.values()),
                                 "Counts case entries, which may overlap. No pooled accuracy.")(
            "Knowledge", "Evaluated scenarios", sum(samples.values()), " + ".join(
                f"{k} ({v})" for k, v in samples.items()), "count"))
    return result
