"""Internal exports only. No passage text or automatic persistence."""
import json
from copy import deepcopy

import networkx as nx

from .graph_builder import Data, _shared
from .graph_queries import get_service_subgraph, trace_evidence


def export_graph(graph: nx.MultiDiGraph | None = None) -> Data:
    g = _shared() if graph is None else graph
    nodes, edges = [], []
    for n in sorted(g):
        data = deepcopy(g.nodes[n])
        data.pop("original_text", None)
        label = data["display_name"]
        nodes.append(dict(id=n, label=label["en"] if isinstance(label, dict) else label,
                          type=data["node_type"], metadata=data))
    for u, v, k in sorted(g.edges(keys=True)):
        edges.append(dict(id=json.dumps([u, k, v], ensure_ascii=False, separators=(",", ":")),
                          source=u, target=v, label=k, **deepcopy(g[u][v][k])))
    return dict(metadata=deepcopy(g.graph), nodes=nodes, edges=edges)


def export_service(service_id: str) -> Data:
    return export_graph(get_service_subgraph(service_id))


def export_evidence_path(service_id: str, target_type: str, target_id: str) -> Data:
    trace = trace_evidence(service_id, target_type, target_id)
    keys = [(h["source"], h["target"], h["relationship"]) for p in trace["paths"] for h in p]
    result = export_graph(_shared().edge_subgraph(keys))
    result["metadata"]["status"] = trace["status"]
    return result
