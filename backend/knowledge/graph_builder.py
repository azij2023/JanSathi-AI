"""One-way projection of validated policy records. Never add session data."""
from collections import Counter
from copy import deepcopy
from functools import lru_cache
from typing import Any

import networkx as nx

from backend import config
from .loader import load_knowledge_pack, KnowledgePackValidationError
from .schemas import KnowledgePack
from .validator import validate_knowledge_pack

Data = dict[str, Any]
KINDS = ("service", "requirement", "rule", "document", "exception", "action", "source")
# Reference field, endpoint type, edge key, reverse the stored reference?
LINKS = {
    "service": [
        ("requirement_ids", "requirement", "REQUIRES", False),
        ("document_ids", "document", "NEEDS_DOCUMENT", False),
        ("exception_ids", "exception", "HAS_EXCEPTION", False),
        ("action_ids", "action", "HAS_ACTION", False),
    ],
    "rule": [("service_id", "service", "HAS_RULE", True),
             ("requirement_id", "requirement", "GOVERNED_BY", True)],
    "document": [("associated_requirement_ids", "requirement", "VERIFIED_BY", True),
                 ("alternative_document_ids", "document", "HAS_ALTERNATIVE", False)],
    "exception": [("affected_requirement_ids", "requirement", "AFFECTS_REQUIREMENT", False),
                  ("affected_document_ids", "document", "AFFECTS_DOCUMENT", False),
                  ("alternative_document_ids", "document", "PERMITS_ALTERNATIVE", False)],
}


def _project(pack: KnowledgePack) -> nx.MultiDiGraph:
    m = pack.manifest
    g = nx.MultiDiGraph(knowledge_pack_id=m.pack_id, knowledge_version=m.version,
                        knowledge_mode=m.knowledge_mode, fictional=m.fictional,
                        approval_status=m.approval_status)
    for kind in KINDS:
        for record in getattr(pack, kind + "s"):
            data = record.model_dump(mode="json", exclude_none=True)
            raw = data[kind + "_id"]
            key = f"{kind}:{raw}"
            if key in g:
                raise ValueError(f"Duplicate node: {key}")
            data.setdefault("display_name", data.get(kind + "_name") or data.get("section_title")
                            or data.get("action_type") or raw)
            data.setdefault("description", data.get("explanation") or data.get("section_title", ""))
            data.setdefault("source_ids", [])
            data.update(g.graph)
            g.add_node(key, node_id=key, original_record_id=raw, node_type=kind, **data)

    for key, data in g.nodes(data=True):
        links = [*LINKS.get(data["node_type"], []), ("source_ids", "source", "SUPPORTED_BY", False)]
        for field, kind, relation, reverse in links:
            ids = data[field]
            for raw in ids if isinstance(ids, list) else [ids]:
                other = f"{kind}:{raw}"
                if other not in g:
                    raise ValueError(f"Missing endpoint: {other}")
                u, v = (other, key) if reverse else (key, other)
                subject = data if relation.startswith(("AFFECTS_", "PERMITS_", "SUPPORTED_")) else g.nodes[v]
                conditions = {name: subject[name] for name in ("condition", "applicable_when", "mandatory")
                              if name in subject}
                g.add_edge(u, v, key=relation, relationship=relation, reference_field=field,
                           derived=reverse, source_ids=data["source_ids"],
                           conditional=bool(conditions.keys() - {"mandatory"}), **conditions)
    return g


def build_knowledge_graph(pack: KnowledgePack | None = None) -> nx.MultiDiGraph:
    from .graph_validation import integrity_errors

    if pack is None:
        pack = load_knowledge_pack().pack
    pack = KnowledgePack.model_validate(pack.model_dump())
    errors = validate_knowledge_pack(pack)
    if errors:
        raise KnowledgePackValidationError(errors)
    graph = _project(pack)
    if errors := integrity_errors(graph):
        raise KnowledgePackValidationError(errors)
    return graph


@lru_cache(maxsize=1)
def _cached(mode: str, path: str | None) -> nx.MultiDiGraph:
    return nx.freeze(build_knowledge_graph(load_knowledge_pack(mode, path).pack))


def _shared() -> nx.MultiDiGraph:
    return _cached(config.KNOWLEDGE_MODE, config.KNOWLEDGE_PACK_PATH)


def get_graph() -> nx.MultiDiGraph:
    return deepcopy(_shared())


def refresh_graph() -> nx.MultiDiGraph:
    _cached.cache_clear()
    return get_graph()


def get_node(node_id: str) -> Data | None:
    return deepcopy(_shared().nodes.get(node_id))


def get_node_relationships(node_id: str) -> list[Data]:
    g = _shared()
    if node_id not in g:
        return []
    return [dict(deepcopy(d), source=u, target=v)
            for edges in (g.in_edges, g.out_edges) for u, v, d in edges(node_id, data=True)]


def get_graph_summary(graph: nx.MultiDiGraph | None = None) -> Data:
    g = _shared() if graph is None else graph
    material = [n for n in g if g.nodes[n]["node_type"] != "source"]
    covered = sum(any(k == "SUPPORTED_BY" and g.nodes[v]["node_type"] == "source"
                      for _, v, k in g.out_edges(n, keys=True)) for n in material)
    docs = [d for _, d in g.nodes(data=True) if d["node_type"] == "document"]
    return dict(nodes=len(g), edges=g.size(), nodes_by_type=dict(Counter(nx.get_node_attributes(g, "node_type").values())),
                relationships=dict(Counter(k for _, _, k in g.edges(keys=True))),
                average_degree=2*g.size()/len(g) if g else 0,
                maximum_degree=max(dict(g.degree()).values(), default=0),
                isolates=nx.number_of_isolates(g), components=nx.number_weakly_connected_components(g),
                covered=covered, expected=len(material), coverage=covered/len(material) if material else None,
                conditional_documents=sum("applicable_when" in d for d in docs),
                documents_with_alternatives=sum(bool(d["alternative_document_ids"]) for d in docs))
