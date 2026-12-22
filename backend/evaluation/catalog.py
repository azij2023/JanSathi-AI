"""Bounded projections over the validated Step 11 graph."""
from fastapi import HTTPException

from backend.knowledge.graph_builder import _shared
from backend.knowledge.graph_queries import get_service_subgraph, trace_evidence
from .schemas import Details, Evidence, Graph, Link, Node, Reference


def english(value):
    return value.get("en", "") if isinstance(value, dict) else value


def node(g, key):
    data = g.nodes[key]
    label = english(data["display_name"])
    if data["node_type"] == "rule":
        label = f'{data["field"]} · {data["operator"]}'
    return Node(id=key, kind=data["node_type"], label=label.replace("_", " "))


def services(g):
    return [node(g, k) for k in sorted(g) if k.startswith("service:")]


def pathway(service):
    choices = services(_shared())
    if not choices:
        raise HTTPException(503, "No demonstration services")
    root = "service:" + service if service else choices[0].id
    scoped = get_service_subgraph(root.split(":")[1])
    if not scoped:
        raise HTTPException(404, "Unknown service")
    return Graph(services=choices, service=root, nodes=[node(scoped, k) for k in sorted(scoped)],
                 edges=[Link(source=u, target=v, relationship=r) for u, v, r in sorted(scoped.edges(keys=True))])


def reference(data):
    return Reference(**{key: data[key] for key in Reference.model_fields})


def details(service, key):
    g = get_service_subgraph(service)
    if key not in g:
        raise HTTPException(404, "Unknown pathway node")
    kind = g.nodes[key]["node_type"]
    data = g.nodes[key]
    refs = [data] if kind == "source" else [g.nodes[v] for _, v, r in g.out_edges(key, keys=True)
                                            if r == "SUPPORTED_BY"]
    paths = []
    targets = [key]
    if kind in {"requirement", "service"}:
        targets = [v for v in g.successors(key) if v.startswith("rule:")] + targets
    for target in targets:
        for path in trace_evidence(service, *target.split(":"))["paths"]:
            paths.append([Link(source=h["source"], target=h["target"], relationship=h["relationship"])
                          for h in path])
    desc = english(data["description"])
    if kind == "rule":
        desc = f'{data["field"]} {data["operator"]} {data["expected_value"]} {data.get("unit", "")}. {desc}'
    return Details(**node(g, key).model_dump(), description=desc or english(data["display_name"]),
                   references=list(map(reference, refs)), paths=paths)


def evidence(service=None, source=None, query=""):
    g = _shared()
    paths = {s.id: get_service_subgraph(s.id.split(":")[1]) for s in services(g)}
    root = "service:" + service if service else None
    if root and root not in paths:
        raise HTTPException(404, "Unknown service")
    rows = []
    for k in sorted(paths[root] if root else g):
        if not k.startswith("source:") or (source and k != "source:" + source):
            continue
        data = g.nodes[k]
        linked = paths[root] if root else g
        row = Evidence(**reference(data).model_dump(), document_id=data["document_id"],
                       document_version=data["document_version"], knowledge_mode=data["knowledge_mode"],
                       original_text=data["original_text"], services=[node(g, p) for p in paths if k in paths[p]],
                       linked=[node(g, v) for v in sorted(linked.predecessors(k))])
        if query.strip().casefold() in row.model_dump_json().casefold():
            rows.append(row)
    return rows
