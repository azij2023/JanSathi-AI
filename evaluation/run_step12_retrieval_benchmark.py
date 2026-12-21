"""Synthetic-only offline benchmark. Never persist query strings or passages."""
import json
import sys
from pathlib import Path
from time import perf_counter
from timeit import repeat

import numpy as np

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend import config
from backend.knowledge.graph_builder import _shared
from backend.retrieval.corpus import corpus
from backend.retrieval.fusion import fuse
from backend.retrieval.graph_retriever import search_graph
from backend.retrieval.hybrid import retrieve_evidence
from backend.retrieval.lexical import build_lexical_index, search_lexical
from backend.retrieval.semantic import MODEL, load_embedding_model, build_semantic_index, search_semantic

ROOT = Path(__file__).parent
MODES = ["lexical", "semantic", "graph", "lexical+graph", "lexical+semantic+graph"]


def ratio(n, d):
    return [round(n, 5), d, round(n / d, 5) if d else None]


def metrics(records):
    yes = [r for r in records if r["expected"]]
    no = [r for r in records if not r["expected"]]
    n = len(yes)
    overlaps = [len(set(r["expected"]) & set(r["ids"][:3])) for r in yes]
    ranks = [next((i for i, sid in enumerate(r["ids"], 1) if sid in r["expected"]), 0) for r in yes]
    times = [r["ms"] for r in records]
    return {
        "hit1": ratio(ranks.count(1), n), "hit3": ratio(sum(bool(x) for x in overlaps), n),
        "precision3": ratio(sum(overlaps), 3*n),
        "recall3": ratio(sum(x/len(r["expected"]) for x, r in zip(overlaps, yes)), n),
        "mrr": ratio(sum(1/i for i in ranks if i), n),
        "rejection": ratio(sum(not r["ids"] for r in no), len(no)),
        "contamination": ratio(sum(r["outside"] for r in records), sum(r["scoped"] for r in records)),
        "integrity": ratio(sum(r["valid"] for r in records), sum(len(r["ids"][:3]) for r in records)),
        "latency_ms": [round(float(v), 4) for v in (np.mean(times), np.median(times), np.percentile(times, 95))],
        "n": len(records),
    }


def size(obj, seen):
    if id(obj) in seen:
        return 0
    seen.add(id(obj))
    children = list(obj.items()) if isinstance(obj, dict) else obj if isinstance(obj, (tuple, list)) else ()
    return sys.getsizeof(obj) + sum(size(x, seen) for x in children)


def main():
    if config.KNOWLEDGE_MODE != "demo" or config.KNOWLEDGE_PACK_PATH:
        raise SystemExit("Benchmark requires bundled demo only")
    cases = json.loads((ROOT / "retrieval_test_cases.json").read_text(encoding="utf8"))
    report = {"fictional": True, "model": MODEL, "methods": {}, "cold_ms": {}, "warm_ms": {}}

    def timed(name, fn):
        start = perf_counter()
        value = fn()
        report["cold_ms"][name] = round((perf_counter()-start)*1000, 3)
        return value

    g = timed("graph", _shared)
    rows, aliases = timed("corpus", lambda: corpus(g))
    if not g.graph["fictional"] or any(not r.fictional for r in rows):
        raise SystemExit("Not synthetic")
    index = timed("bm25", lambda: build_lexical_index(rows))
    report["bm25_bytes_approx"] = size(vars(index.model), set())
    semantic = False
    try:
        timed("load", load_embedding_model)
        matrix = timed("matrix", lambda: build_semantic_index(rows))
        report.update(shape=list(matrix.shape), vector_bytes=matrix.nbytes)
        semantic = True
    except (OSError, ValueError, ImportError, RuntimeError):
        report["semantic_unavailable"] = True
    query = "income certificate"
    tasks = {"bm25": lambda: search_lexical(index, query, 8),
             "graph": lambda: search_graph(g, rows, query, None, None, {}, 8)[0]}
    if semantic:
        tasks["semantic"] = lambda: search_semantic(rows, query, 8)
    rankings = [fn() for fn in tasks.values()]
    tasks["rrf"] = lambda: fuse(*rankings)
    for name, fn in tasks.items():
        report["warm_ms"][name] = round(float(np.median(repeat(fn, number=10, repeat=3)))*100, 5)
    for mode in MODES:
        if "semantic" in mode and not semantic:
            continue
        methods = mode.split("+")
        records = []
        for scope in {c["service_id"] for c in cases}:
            retrieve_evidence(query, scope, methods=methods)
        for c in cases:
            timed_result = retrieve_evidence(c["query"], c["service_id"], methods=methods)
            result = retrieve_evidence(c["query"], c["service_id"], methods=methods, top_k=len(rows))
            if timed_result.evidence_passages != result.evidence_passages[:3]:
                raise RuntimeError("Inconsistent top three")
            if any("unavailable" in w for w in result.warnings):
                raise RuntimeError("Component failure; refusing mislabeled benchmark")
            hits = result.evidence_passages
            scope = result.selected_service
            members = set(g.successors("service:" + scope)) if scope else set()
            valid = outside = 0
            for p in hits[:3]:
                s = g.nodes["source:" + p.source_id]
                valid += all(getattr(p, key) == s[key] for key in (
                    "page_number", "section_id", "document_id", "knowledge_version", "fictional",
                    "knowledge_pack_id", "knowledge_mode")) and p.original_text in s["original_text"]
                outside += bool(scope and "source:" + p.source_id not in members
                                and not members.intersection(g.predecessors("source:" + p.source_id)))
            records.append(dict(id=c["id"], split=c["split"], language=c["language"], expected=c["expected"],
                                ids=[p.source_id for p in hits], status=result.retrieval_status,
                                valid=valid, outside=outside, scoped=len(hits[:3]) if scope else 0,
                                ms=round(timed_result.processing_time_ms, 5)))
        groups = {v: metrics([r for r in records if r[key] == v])
                  for key in ("split", "language") for v in sorted({r[key] for r in records})}
        report["methods"][mode] = dict(overall=metrics(records), groups=groups, cases=records)
        print(mode, metrics(records), "held", groups["held_out"]["hit1"])
    print({k: v for k, v in report.items() if k != "methods"})
    (ROOT / "step12_retrieval_results.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False, default=float)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
