"""Audit a complete graph against the pack, not against guessed edge counts."""
import networkx as nx

from .graph_builder import _project
from .schemas import KnowledgePack
from .validator import validate_knowledge_pack


def integrity_errors(g: nx.MultiDiGraph) -> list[str]:
    errors = []
    alternatives = nx.DiGraph()
    for u, v, k in g.edges(keys=True):
        if k == "HAS_ALTERNATIVE":
            alternatives.add_edge(u, v)
    if not nx.is_directed_acyclic_graph(alternatives):
        errors.append("Circular document alternatives")
    for n, d in g.nodes(data=True):
        kind = d.get("node_type")
        if d.get("node_id") != n or any(d.get(k) != value for k, value in g.graph.items()):
            errors.append(f"Inconsistent node identity or pack: {n}")
        if kind == "source":  # A reference-only appendix can be unlinked.
            continue
        if not any(k == "SUPPORTED_BY" and g.nodes[v].get("node_type") == "source"
                   for _, v, k in g.out_edges(n, keys=True)):
            errors.append(f"Missing evidence: {n}")
        if kind in {"requirement", "rule", "action", "exception"}:
            owner = "service:" + str(d.get("service_id"))
            if not g.has_edge(owner, n):
                errors.append(f"Missing service membership: {n}")
            if kind == "requirement":
                for _, v, k in g.out_edges(n, keys=True):
                    if k == "VERIFIED_BY" and not g.has_edge(owner, v, "NEEDS_DOCUMENT"):
                        errors.append(f"Document outside service: {v}")
    return errors


def validate_graph(g: nx.MultiDiGraph, pack: KnowledgePack) -> list[str]:
    errors = validate_knowledge_pack(pack)
    if errors:
        return errors
    if not isinstance(g, nx.MultiDiGraph):
        return ["Expected a directed multigraph"]
    expected = _project(pack)
    if g.graph != expected.graph:
        errors.append("Pack metadata mismatch")
    for label, actual, wanted in (("node", g.nodes, expected.nodes), ("edge", g.edges, expected.edges)):
        for key in wanted:
            if key not in actual:
                errors.append(f"Missing {label}: {key}")
            elif actual[key] != wanted[key]:
                errors.append(f"Invalid {label} metadata: {key}")
        for key in actual:
            if key not in wanted:
                errors.append(f"Unexpected {label}: {key}")
    return errors + integrity_errors(g)
