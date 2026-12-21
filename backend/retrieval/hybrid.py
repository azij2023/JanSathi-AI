"""Internal candidate retrieval; no query logging, generation or decisions."""
from time import perf_counter
import re

from backend import config
from backend.knowledge.graph_builder import _shared
from backend.knowledge.loader import KnowledgeUnavailableError
from .corpus import corpus
from .evidence import valid
from .fusion import fuse
from .graph_retriever import search_graph
from .lexical import build_lexical_index, search_lexical
from .normalization import normalize, terms
from .schemas import Retrieval, Status
from .semantic import search_semantic

METHODS = ("lexical", "semantic", "graph")


def retrieve_evidence(query: str, service_id: str | None = None, intent: str | None = None,
                      entities: dict | None = None, top_k: int = 3, *,
                      methods=METHODS, k: int = 60) -> Retrieval:
    start = perf_counter()
    out = Retrieval(query, "", service_id, config.KNOWLEDGE_MODE)

    def finish(status: Status):
        out.retrieval_status = status
        out.clarification_required = status == "clarification_required"
        out.processing_time_ms = (perf_counter() - start) * 1000
        return out

    try:
        g = _shared()
        rows, aliases = corpus(g)
    except (KnowledgeUnavailableError, OSError, ValueError):
        return finish("knowledge_unavailable")
    if not rows:
        return finish("knowledge_unavailable")
    text = out.normalized_query = normalize(query, aliases)
    words = terms(text)
    if not words or top_k <= 0:
        return finish("clarification_required")
    if service_id is not None and "service:" + service_id not in g:
        return finish("unsupported_request")
    mentioned = [d["service_id"] for _, d in g.nodes(data=True) if d["node_type"] == "service"
                 and any(re.search(r"\b" + re.escape(clean_name) + r"\b", text)
                         for clean_name in (normalize(name, aliases) for name in d["display_name"].values()))]
    if g.graph["fictional"]:
        suffixes = set(re.findall(r"\bpathway ([a-z0-9]+)\b", text))
        mentioned.extend(d["service_id"] for _, d in g.nodes(data=True) if d["node_type"] == "service"
                         and d["service_id"].split("-")[-1] in suffixes)
    if len(set(mentioned + ([service_id] if service_id else []))) > 1:
        return finish("clarification_required")
    service = out.selected_service = service_id or next(iter(mentioned), None)
    if intent in {"official_approval_request", "unsupported_request"} or words & {
        "approval", "approve", "मंजूरी", "guaranteed", "submit", "eligible", "eligibility"
    }:
        return finish("unsupported_request")
    for kind in ("document", "requirement", "rule", "exception"):
        raw = (entities or {}).get(kind + "_id")
        if not raw:
            continue
        node = f"{kind}:{raw}"
        if node not in g:
            return finish("clarification_required")
        service = out.selected_service = service or g.nodes[node].get("service_id")
    if service and any(not g.has_edge("service:" + service, f"{kind}:{raw}")
                       for kind in ("document", "requirement", "rule", "exception")
                       if (raw := (entities or {}).get(kind + "_id"))):
        return finish("clarification_required")
    if not service and words & {"limit", "minimum", "range", "threshold"}:
        return finish("clarification_required")
    scoped = tuple(r for r in rows if not service or service in r.service_ids)
    active = {r.passage_id: r for r in scoped}
    paths = {}
    depth = len(scoped)
    for method in methods:
        try:
            if method == "lexical":
                out.lexical_ranks = search_lexical(build_lexical_index(scoped), text, depth)
            elif method == "semantic":
                out.semantic_ranks = search_semantic(rows, text, depth, active)
            elif method == "graph":
                out.graph_ranks, paths = search_graph(g, scoped, text, service, intent, entities, depth)
            else:
                raise ValueError("Unknown retrieval method")
            out.retrieval_methods_used.append(method)
        except (ImportError, RuntimeError, OSError, ValueError, TypeError):
            out.warnings.append(method + " unavailable")
    out.fusion_scores = fuse(out.lexical_ranks, out.semantic_ranks, out.graph_ranks, k=k)
    # Similarity alone is not evidence. Require a shared content anchor or
    # explicit graph context. Never present a candidate as an entailed answer.
    anchors = words - {"application", "need", "one", "which", "help", "can", "get", "required"}
    for pid in out.fusion_scores:
        row = active.get(pid)
        if row is None or not valid(row, g, service):
            continue
        if not anchors.intersection(row.searchable_text.split()) and row.source_id not in paths:
            continue
        if any(r.source_id == row.source_id for r in out.evidence_passages):
            continue
        out.evidence_passages.append(row)
        out.source_references.append((row.source_id, row.page_number, row.section_id))
        if row.source_id in paths:
            out.supporting_graph_paths[row.source_id] = paths[row.source_id]
        if len(out.evidence_passages) >= top_k:
            break
    if not out.evidence_passages:
        return finish("insufficient_evidence")
    out.warnings.append("Candidates only; entailment not verified.")
    if g.graph["fictional"]:
        out.warnings.append("Fictional demonstration only.")
    return finish("evidence_found")
