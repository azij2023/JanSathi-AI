"""Pair the fixed recordings and produce aggregate metrics without transcripts or audio."""
from collections import Counter, defaultdict
import json
from math import ceil
from statistics import median
import sys

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evaluation.prepare_step19_6 import CACHE, FLEURS, ROOT
from backend.voice.scoring import compare, errors

NUMERIC = {"income_amount", "education_level", "previous_exam_level", "marks_percentage"}
TAGS = {"income": {"income_amount"}, "period": {"income_period"}, "beneficiary": {"beneficiary"},
        "education": {"education_level", "previous_exam_level"}, "marks": {"marks_percentage"}}


def ratio(n, d):
    return [n, d, round(100*n/d, 2) if d else None]


def metrics(pairs):
    scores = defaultdict(Counter)
    count = len(pairs)
    failed = defaultdict(list)
    times, factors = [], []
    tp = predicted = required = 0
    for case, row in pairs:
        text = row["transcript"]
        key = row["id"]
        ref = case.get("reference")
        issues = row["review_reasons"]
        if not row["cold"]:
            times.append(row["processing_time_ms"])
            factors.append(times[-1] / (1000 * row["audio_duration_seconds"]))

        def check(label, correct):
            scores[label]["n"] += int(correct)
            scores[label]["d"] += 1

        for issue in ["unexpected_script", "repetition", "empty"]:
            check(issue, issue in issues)
            if issue in issues:
                failed[issue].append(key)
        if not ref:
            check("hallucination", bool(text))
            if text:
                failed["hallucination"].append(key)
            continue
        if row["condition"] == "repeated":
            ref = " ".join([ref] * 5)
        diffs = errors(ref, text)
        for field, (n, d) in diffs.items():
            scores[field].update(n=n, d=d)
        if diffs["wer"][0]:
            failed["raw_transcript"].append(key)
        if diffs["normalized_wer"][0]:
            failed["normalized_transcript"].append(key)
        if "expected" not in case or row["condition"] == "repeated":
            continue
        expected = case["expected"]
        result = compare(case, text)
        actual = result["extracted"]
        tp += len(actual.items() & expected.items())
        predicted += len(actual)
        required += len(expected)
        check("exact", actual == expected)
        if actual != expected:
            failed["entities"].append(key)
            if compare(case, ref)["mismatches"]:
                failed["reference_extraction"].append(key)
            if not diffs["normalized_wer"][0]:
                failed["extraction_after_normalized_match"].append(key)
        for k, value in expected.items():
            hit = actual.get(k) == value
            if k in NUMERIC or (k == "answer" and value.isdigit()):
                check("numeric", hit)
            for name, fields in TAGS.items():
                if k in fields:
                    check(name, hit)
            if k.startswith("doc:"):
                check("documents", hit)
                if value == "missing":
                    check("negation", hit)
        if expected.get("correction"):
            check("correction", actual.get("correction") and all(
                actual.get(k) == expected[k] for k in NUMERIC & expected.keys()) or False)

    rates = {k: ratio(v["n"], v["d"]) for k, v in scores.items()}
    rates.update(precision=ratio(tp, predicted), recall=ratio(tp, required), f1=ratio(2*tp, predicted+required))
    return dict(count=count, warm=len(times), median_ms=median(times) if times else None,
                p95_ms=sorted(times)[ceil(.95*len(times))-1] if times else None,
                rtf=round(median(factors), 3) if factors else None, rates=rates,
                failures=dict(failed))


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def rows(name):
    return [json.loads(s) for s in (CACHE / (name+".jsonl")).read_text(encoding="utf8").splitlines()]


def main():
    cases = {r["id"]: r for r in read("step19_6_references.json")}
    manifests = [r for lang in ("hi_in", "en_us") for r in json.loads(
        (CACHE / (lang+".json")).read_text(encoding="utf8"))]
    cases.update({r["id"]: r for r in manifests})
    runs, groups, startup = {}, [], {}
    fingerprints = {}
    for model in ("base", "small"):
        tests = rows(model)
        assert len(tests) == 208, len(tests)
        paired = {(r["id"], r["condition"], r["mode"]): r["pcm"] for r in tests}
        assert len(paired) == len(tests) and all(r["model"] == model for r in tests)
        if fingerprints:
            assert fingerprints == paired
        fingerprints = paired
        first = tests[0]
        startup[model] = dict(initialization_ms=first["initialization_ms"], first_ms=first["wall_ms"],
                              peak_mib=max(r["peak_mib"] for r in tests), count=len(tests))
        batches = defaultdict(list)
        for row in tests:
            case = cases.get(row["id"], {})
            lang = case.get("language", "none")
            source = "human" if "filename" in case else "synthetic" if case else "control"
            condition = row["condition"]
            def add(effect):
                batches[source, lang, row["mode"], effect].append((case, row))
            add(condition)
            if source == "synthetic" and condition == "clean":
                add(case["split"])
                if row["id"] in {"hi02", "hinglish03", "en03", "hi17", "hinglish19", "en18"}:
                    add("paired_clean")
            if condition.startswith("noise"):
                add("noisy")
        for (source, lang, mode, effect), pairs in batches.items():
            group = dict(model=model, source=source, language=lang, mode=mode, condition=effect, **metrics(pairs))
            groups.append(group)
            if effect == "clean":
                print(model, source, lang, mode, *(group["rates"].get(k, [None])[-1]
                      for k in ["wer", "normalized_wer", "f1", "numeric", "unexpected_script"]), group["median_ms"])
        runs[model] = tests
    options, interruptions = [], []
    if (CACHE / "base_options.jsonl").exists():
        profiles = rows("base_options")
        jobs = defaultdict(list)
        for trial in profiles:
            if trial["wall_ms"] > 1200000:
                interruptions.append({k: trial[k] for k in ("id", "condition", "profile", "wall_ms")})
            case = cases.get(trial["id"], {})
            source = case.get("language", "control")
            split = case.get("split", "human" if case else "control")
            jobs[source, split, trial["condition"], trial["profile"]].append((case, trial))
        for (lang, split, condition, setting), items in jobs.items():
            def paired(trial):
                return next(row for row in runs["base"] if row["id"] == trial["id"]
                            and row["condition"] == trial["condition"]
                            and (row["mode"] == trial["mode"] or condition == "control"))
            baseline = [(case, paired(row)) for case, row in items]
            if setting != "gain":
                assert [r["pcm"] for _, r in baseline] == [r["pcm"] for _, r in items]
            options.append(dict(language=lang, split=split, condition=condition, profile=setting,
                                baseline=metrics(baseline), trial=metrics(items)))
    reference_only = [dict(id=r["id"], fields=compare(r, r["reference"])["mismatches"])
                      for r in cases.values() if "expected" in r]
    # The documented choice for this evaluation, independent of the user's deployment override.
    result = dict(recommendation="base", hardware="Core i5-13420H · 16 GB · CPU INT8 · 4 threads · beam 5", startup=startup,
                  groups=groups, options=options, supplementary_wall_gaps=interruptions, paired=True, reference_failures=[r for r in reference_only if r["fields"]],
                  fingerprints={key+"."+effect: digest for (key, effect, mode), digest in fingerprints.items()},
                  fleurs_revision=FLEURS, public=[{k: v for k, v in r.items() if k != "reference"} for r in manifests])
    (ROOT / "step19_6_results.json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    print(startup)


if __name__ == "__main__":
    main()
