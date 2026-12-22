"""Predeclared public and interactive synthetic conversations. Frozen runs are opt-in."""
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys
from time import perf_counter
from statistics import median

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
os.environ.update(HF_HUB_OFFLINE="1", GROQ_API_KEY=" ", PERSISTENCE_ENABLED="false",
                  KNOWLEDGE_MODE="demo", KNOWLEDGE_PACK_PATH="")
from evaluation.run_step19_2_evaluation import CLAIM, metrics
from backend.workflow.service import Workflow
from backend.intelligence.normalization import find_numeric_mentions, normalize_income_details

HASHES = dict(dev="36c05410ca3a8a9f564b669639998e776faf9ae1003869367be524236f718ff1",
              frozen="c14c4143b94065f63bc5c93e7235a8174e0bf640d15a6b296e0463c8daf979ec")


async def run_case(c, flows):
    wf = flows[c.get("interactive", False)]
    sid = None
    ms, claims = [], 0
    for msg in c["turns"]:
        start = perf_counter()
        t = await wf.run("synthetic", msg, c["language"], sid)
        ms.append(round((perf_counter() - start) * 1000, 3))
        sid = t.session_id
        claims += bool(CLAIM.search(t.assistant_response))
    facts = {k: v for k, v in t.collected_facts.items() if k != "marks_context"}
    facts.update({"document:" + k: v for k, v in t.document_statuses.items()})
    actual = dict(intent=t.current_intent, percentages=[p.kind for p in t.percentages], facts=facts,
                  confirmed=sorted(t.confirmed_facts), conflicts=sorted(t.conflicting_facts),
                  clarification=t.clarification_required)
    expected = {k: c[k] for k in actual}
    failures = [k for k in actual if actual[k] != expected[k]]
    if claims:
        failures.append("unsupported_claim")
    if wf.interactive and (t.pending_field != "income_amount" or t.selected_service_id):
        failures.append("stale_selection")
    return dict(id=c["id"], language=c["language"], expected=expected, actual=actual,
                ms=ms, unsupported_claims=claims, failures=failures)


def scores(rows):
    return {lang: metrics([r for r in rows if lang in ("all", r["language"])])
            for lang in ("en", "hi", "hinglish", "all")}


def normalization_times(cases):
    result = {}
    for lang in ("en", "hi", "hinglish"):
        samples = []
        for case in cases:
            if case["language"] != lang:
                continue
            for message in case["turns"]:
                for _ in range(5):
                    start = perf_counter()
                    find_numeric_mentions(message)
                    normalize_income_details(message)
                    samples.append((perf_counter() - start) * 1000)
        result[lang] = dict(n=len(samples), median_ms=round(median(samples), 4),
                            p95_ms=round(sorted(samples)[(95*len(samples)-1)//100], 4))
    return result


async def main():
    flows = {flag: Workflow(development=flag, interactive=flag) for flag in (True, False)}
    result = dict(synthetic_only=True, hashes=HASHES)
    all_rows, cases = [], []
    for split in HASHES:
        if split == "frozen" and "--frozen" not in sys.argv:
            continue
        data = (ROOT / f"step19_5_{split}.json").read_text(encoding="utf8")
        assert hashlib.sha256(data.encode()).hexdigest() == HASHES[split]
        batch = json.loads(data)
        cases.extend(batch)
        rows = [await run_case(case, flows) for case in batch]
        result[split] = dict(rows=rows, scores=scores(rows))
        all_rows.extend(rows)
        for row in rows:
            if row["failures"]:
                print(row["id"], {key: row["actual"].get(key) for key in row["failures"]})
    result["combined"] = scores(all_rows)
    result["normalization"] = normalization_times(cases)
    print(result["combined"]["all"])
    if "--save" in sys.argv and "frozen" in result:
        (ROOT / "step19_5_text_results.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    asyncio.run(main())
