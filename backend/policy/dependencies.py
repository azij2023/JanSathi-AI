from collections import defaultdict
from backend.knowledge import graph_queries as graph
from .conditions import FIELD


def fields(expr):
    if not expr:
        return set()
    if "field" in expr:
        return {expr["field"]}
    return {f for child in expr.get("all", expr.get("any", [])) for f in fields(child)}


def dependencies(service_id):
    """Reverse reference map for impact inspection, not a second fact store."""
    index = defaultdict(set)
    for get in (graph.get_service_requirements, graph.get_service_rules,
                graph.get_service_documents, graph.get_service_exceptions):
        for node in get(service_id):
            keys = fields(node.get("condition")) | fields(node.get("applicable_when"))
            keys.update(node[k] for k in ("field", "field_name") if k in node)
            for key in keys:
                index[key].add(node["node_id"])
                if key in FIELD:
                    index[FIELD[key]].add(node["node_id"])
                if key == "annual_family_income":
                    for name in ("income_period", "income_owner", "income_approximate", "conversion_confirmed"):
                        index[name].add(node["node_id"])
    return dict(index)
