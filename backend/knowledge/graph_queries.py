"""Read-only candidate queries. Paths follow a finite relationship grammar."""
from collections import deque
from copy import deepcopy
from typing import Literal, TypedDict

import networkx as nx

from .graph_builder import Data, _shared, get_node


class Hop(TypedDict):
    source: str
    target: str
    relationship: str
    reverse: bool


class EvidenceTrace(TypedDict):
    knowledge_pack_id: str
    knowledge_version: str
    knowledge_mode: str
    fictional: bool
    approval_status: str
    service_id: str
    target_id: str
    target_type: str
    status: Literal["available", "evidence_unavailable"]
    evidence_kind: Literal["direct"] | None
    paths: list[list[Hop]]
    sources: list[Data]
    source_ids: list[str]


def get_node_summary(node_type: str, node_id: str) -> Data | None:
    return get_node(f"{node_type}:{node_id}")


def _neighbors(kind: str, raw: str, relation: str, reverse: bool = False) -> list[Data]:
    g = _shared()
    n = f"{kind}:{raw}"
    if n not in g:
        return []
    edges = g.in_edges if reverse else g.out_edges
    return [deepcopy(dict(g.nodes[u if reverse else v], edge=d))
            for u, v, k, d in edges(n, keys=True, data=True) if k == relation]


def get_service_requirements(service_id: str) -> list[Data]:
    return _neighbors("service", service_id, "REQUIRES")


def _scope_document(doc: Data, members: set[str]) -> None:
    for field, kind in (("associated_requirement_ids", "requirement"), ("alternative_document_ids", "document")):
        doc[field] = [raw for raw in doc[field] if f"{kind}:{raw}" in members]


def get_service_documents(service_id: str) -> list[Data]:
    docs = _neighbors("service", service_id, "NEEDS_DOCUMENT")
    if docs:
        members = set(_shared().successors("service:" + service_id))
        for doc in docs:
            _scope_document(doc, members)
    return docs


def get_service_rules(service_id: str) -> list[Data]:
    return _neighbors("service", service_id, "HAS_RULE")


def get_service_exceptions(service_id: str) -> list[Data]:
    return _neighbors("service", service_id, "HAS_EXCEPTION")


def get_service_actions(service_id: str) -> list[Data]:
    return _neighbors("service", service_id, "HAS_ACTION")


def get_requirement_rules(requirement_id: str) -> list[Data]:
    return _neighbors("requirement", requirement_id, "GOVERNED_BY")


def get_requirement_documents(requirement_id: str) -> list[Data]:
    return _neighbors("requirement", requirement_id, "VERIFIED_BY")


def get_document_requirements(document_id: str) -> list[Data]:
    return _neighbors("document", document_id, "VERIFIED_BY", True)


def get_document_alternatives(document_id: str) -> list[Data]:
    return _neighbors("document", document_id, "HAS_ALTERNATIVE")


def get_document_exceptions(document_id: str) -> list[Data]:
    return _neighbors("document", document_id, "AFFECTS_DOCUMENT", True)


def get_related_services(document_id: str) -> list[Data]:
    return _neighbors("document", document_id, "NEEDS_DOCUMENT", True)


def get_supporting_sources(node_type: str, node_id: str) -> list[Data]:
    return _neighbors(node_type, node_id, "SUPPORTED_BY")


def get_service_subgraph(service_id: str) -> nx.MultiDiGraph:
    g = _shared()
    root = "service:" + service_id
    if root not in g:
        return nx.MultiDiGraph()
    members = {root, *g.successors(root)}
    evidence = {v for n in members for _, v, k in g.out_edges(n, keys=True) if k == "SUPPORTED_BY"}
    scoped = deepcopy(g.subgraph(members | evidence).copy())
    for n in members:
        if n.startswith("document:"):
            _scope_document(scoped.nodes[n], members)
    return scoped


def get_service_evidence(service_id: str) -> list[Data]:
    g = get_service_subgraph(service_id)
    return [dict(g.nodes[n], direct=g.has_edge("service:" + service_id, n, "SUPPORTED_BY"))
            for n in sorted(g) if g.nodes[n]["node_type"] == "source"]


# A leading minus explicitly requests an incoming edge. No shared-document pivot
# from one service to another, and no treating a citation as a dependency.
ROUTES = (
    ("REQUIRES", "GOVERNED_BY", "SUPPORTED_BY"),
    ("REQUIRES", "VERIFIED_BY", "HAS_ALTERNATIVE"),
    ("REQUIRES", "VERIFIED_BY", "SUPPORTED_BY"),
    ("HAS_EXCEPTION", "AFFECTS_DOCUMENT", "SUPPORTED_BY"),
    ("HAS_EXCEPTION", "AFFECTS_REQUIREMENT", "SUPPORTED_BY"),
    ("HAS_EXCEPTION", "PERMITS_ALTERNATIVE", "SUPPORTED_BY"),
    ("NEEDS_DOCUMENT", "HAS_ALTERNATIVE"),
    ("-VERIFIED_BY", "-REQUIRES"),
    *((k, "SUPPORTED_BY") for k in ("REQUIRES", "HAS_RULE", "HAS_ACTION", "HAS_EXCEPTION", "NEEDS_DOCUMENT")),
)


_ROUTE_SUFFIXES = frozenset(route[i:] for route in ROUTES for i in range(len(route)))
_NEXT_STEPS = {
    prefix: sorted({route[len(prefix)] for route in _ROUTE_SUFFIXES
                    if route[:len(prefix)] == prefix and len(route) > len(prefix)})
    for prefix in {r[:i] for r in _ROUTE_SUFFIXES for i in range(len(r))}
}


def dependency_paths(source_node: str, target_node: str, max_depth: int = 3,
                     limit: int = 10, *, _graph: nx.MultiDiGraph | None = None) -> list[list[Hop]]:
    g = _shared() if _graph is None else _graph
    if source_node not in g or target_node not in g or limit <= 0:
        return []
    queue: deque[tuple[str, tuple[str, ...], list[Hop]]] = deque([(source_node, (), [])])
    seen = {(source_node, ())}
    results = []
    while queue and len(results) < limit:
        n, prefix, path = queue.popleft()
        if len(path) >= max_depth:
            continue
        options = _NEXT_STEPS.get(prefix, ())
        for step in options:
            reverse = step.startswith("-")
            edges = g.in_edges if reverse else g.out_edges
            for u, v, k in edges(n, keys=True):
                if k != step.lstrip("-"):
                    continue
                dest = u if reverse else v
                if source_node.startswith("service:") and dest.startswith("document:") and not g.has_edge(
                    source_node, dest, "NEEDS_DOCUMENT"
                ):
                    continue
                state = (dest, prefix + (step,))
                hop = Hop(source=u, target=v, relationship=k, reverse=reverse)
                if dest == target_node:
                    results.append(path + [hop])
                    if len(results) == limit:
                        return results
                elif state not in seen:
                    seen.add(state)
                    queue.append((*state, path + [hop]))
    return results


def get_dependency_path(source_node: str, target_node: str, max_depth: int = 3) -> list[Hop]:
    return next(iter(dependency_paths(source_node, target_node, max_depth, 1)), [])


def trace_evidence(service_id: str, target_type: str, target_id: str) -> EvidenceTrace:
    g = _shared()
    root, target = "service:" + service_id, f"{target_type}:{target_id}"
    result: EvidenceTrace = {
        **g.graph, "service_id": service_id, "target_type": target_type, "target_id": target_id,
        "status": "evidence_unavailable", "evidence_kind": None, "paths": [], "source_ids": [], "sources": [],
    }
    if root not in g or (root != target and not g.has_edge(root, target)):
        return result
    # Only the first admissible evidence path is displayed. Rules need the
    # deeper requirement link even when a direct service edge exists.
    limit = 10 if target_type == "rule" else 1
    paths = dependency_paths(root, target, limit=limit, _graph=g) if root != target else [[]]
    # Explain a rule through its own requirement rather than only its owner.
    if target_type == "rule":
        paths = [p for p in paths if p[-1]["relationship"] == "GOVERNED_BY"]
    if not paths:
        return result
    for _, v, k in g.out_edges(target, keys=True):
        if k == "SUPPORTED_BY":
            result["sources"].append(deepcopy(g.nodes[v]))
            result["source_ids"].append(g.nodes[v]["source_id"])
            result["paths"].append(paths[0] + [Hop(source=target, target=v, relationship=k, reverse=False)])
    if result["sources"]:
        result.update(status="available", evidence_kind="direct")
    return result
