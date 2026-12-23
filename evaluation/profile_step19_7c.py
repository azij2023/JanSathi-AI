"""Process-local inclusive timers. Run separately from accuracy replay."""
from run_step19_7c import Workflow, asyncio, json, median, perf_counter, ROOT
from collections import defaultdict
from functools import wraps
from backend.reports.builder import build_case_file
from backend.workflow import nodes, interactive, documents
from backend.retrieval import hybrid
from backend.intelligence import llm, semantics


def instrument(module, name, samples):
    original = getattr(module, name)

    @wraps(original)
    def measure(*args, **kwargs):
        start = perf_counter()
        try:
            return original(*args, **kwargs)
        finally:
            samples[name].append((perf_counter()-start)*1000)
    setattr(module, name, measure)


async def run():
    samples = defaultdict(list)
    for module, names in [(semantics, ["find_numeric_mentions"]), (llm, ["extract_deterministic_facts"]),
                          (nodes, ["merge", "assess_documents","evaluate_service_requirements"]),
                          (interactive, ["retrieve_evidence","finish","evaluate_service_requirements"]),
                          (hybrid, ["search_semantic","search_graph"]), (documents, ["observe"])]:
        for name in names:
            instrument(module, name, samples)
    wf = Workflow(development=True, interactive=True)
    cases = json.loads((ROOT/"step19_7c_cases.json").read_text(encoding="utf8"))
    for i in range(7):
        sid = None
        for msg in [cases[10]["turns"][0], "Yes", "Yes", "I do not have an income certificate."]:
            start = perf_counter()
            t = await wf.run("synthetic", msg, "en", sid)
            sid = t.session_id
            end = perf_counter()
            build_case_file(t, development=True)
            samples["report"].append((perf_counter()-end)*1000)
            samples["workflow"].append((end-start)*1000)
            samples["combined"].append((perf_counter()-start)*1000)
        if not i:
            print("cold journey", {k:round(sum(v),3) for k,v in samples.items()})
            samples.clear()
    print("warm median per call", {k:round(median(v),3) for k,v in samples.items()})


if __name__ == "__main__":
    asyncio.run(run())
