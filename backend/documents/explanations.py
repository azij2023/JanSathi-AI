"""Keep direct evidence separate from citizen observations and derived counts."""
from functools import lru_cache

from backend.knowledge import graph_queries as graph
from backend.knowledge.graph_builder import _shared
from .schemas import Citation


@lru_cache(maxsize=512)
def _trace(g, service, kind, key):
    trace = graph.trace_evidence(service, kind, key)
    node = g.nodes[f"{kind}:{key}"]
    if trace["status"] != "available" or any(trace[k] != v for k, v in g.graph.items()):
        return ()
    sources = trace["sources"]
    if set(node["source_ids"]) != {s["source_id"] for s in sources} or any(
        not s["original_text"].strip() or any(s.get(k) != v for k, v in g.graph.items())
        or s != g.nodes.get("source:" + s["source_id"]) for s in sources
    ):
        return ()
    return tuple(Citation(direct_for=f"{kind}:{key}", **{
        field: s[field] for field in Citation.model_fields if field != "direct_for"
    }) for s in sources)


def citations(service, kind, key):
    return [ref.model_copy() for ref in _trace(_shared(), service, kind, key)]


def explain(obligation, applicability, outcome, accepted):
    if not obligation.mandatory:
        reason = "optional"
    elif applicability.exempt or outcome == "NOT_APPLICABLE":
        reason = outcome.lower()
    elif applicability.applicability_status == "UNKNOWN":
        reason = "unresolved_applicability"
    else:
        reason = "fulfilled" if outcome.startswith("SATISFIED_") else "unfulfilled"
    return dict(explanation_code=reason, explanation_parameters={
        "basis": "self_report", "outcome": outcome, "alternative": accepted,
        "requirements": obligation.associated_requirement_ids,
        "condition": obligation.applicable_when, "exceptions": applicability.exception_ids,
    })
