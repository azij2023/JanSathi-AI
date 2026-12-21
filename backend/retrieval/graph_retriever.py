"""Rank explicit graph links, not arbitrary paths or citizen eligibility."""
from collections import defaultdict
from functools import lru_cache

from backend.knowledge import graph_queries as q
from .lexical import ranked
from .normalization import normalize, terms
from .corpus import corpus


@lru_cache(maxsize=1)
def _labels(g):
    _, aliases = corpus(g)
    result = {}
    for n, d in g.nodes(data=True):
        name = d["display_name"]
        labels = list(name.values()) if isinstance(name, dict) else [name]
        labels += [v for values in d.get("aliases", {}).values() for v in values]
        labels.extend([d.get("field_name") or d.get("field", ""), d.get("action_type", ""),
                       d.get("condition", {}).get("field", "")])
        result[n] = [terms(normalize(label, aliases)) for label in labels]
    return result


def search_graph(g, rows, query, service, intent, entities, top_k):
    words = terms(query)
    scores = defaultdict(float)
    paths = defaultdict(list)
    allowed = {r.source_id for r in rows}
    context = entities or {}
    members = set(g.successors("service:" + service)) if service else set(g)
    if service:
        members.add("service:" + service)

    def link(node, weight, hops=()):
        if node not in members:
            return
        for _, dest, key in g.out_edges(node, keys=True):
            sid = g.nodes[dest]["source_id"] if key == "SUPPORTED_BY" else None
            if sid not in allowed:
                continue
            scores[sid] = max(scores[sid], weight)
            prefix = []
            if service and node != "service:" + service and not hops:
                prefix = q.get_dependency_path("service:" + service, node)
            paths[sid].append([*prefix, *hops, dict(source=node, target=dest, relationship=key, reverse=False)])

    for n in sorted(members):
        d = g.nodes[n]
        kind = d["node_type"]
        if kind == "source":
            continue
        field = d.get("field_name") or d.get("field") or ""
        overlap = max(len(words & label) for label in _labels(g)[n])
        explicit = context.get(kind + "_id") == d["original_record_id"]
        if kind == "document":
            explicit |= d["original_record_id"] in (context.get("document_states") or {})
            overlap += int("documents" in words or intent == "document_inquiry")
        extracted = {"previous_marks": "marks_percentage", "annual_family_income": "income_amount"}
        if field and (context.get(field) is not None or context.get(extracted.get(field, field)) is not None):
            explicit = True
        if not overlap and not explicit:
            continue
        weight = 5 if explicit else overlap
        link(n, weight)
        follow = []
        if kind == "requirement":
            follow = ["GOVERNED_BY"]
        if kind == "document":
            if "alternative" in words:
                follow.append("HAS_ALTERNATIVE")
            for exc in q.get_document_exceptions(d["document_id"]):
                if words & {"minor", "guardian", "exception", "alternative", "ambiguous", "review"}:
                    link(exc["node_id"], weight + 1)
        for _, v, k in g.out_edges(n, keys=True):
            if k in follow:
                prefix = q.get_dependency_path("service:" + service, n) if service else []
                link(v, weight + 1, [*prefix, dict(source=n, target=v, relationship=k, reverse=False)])
    hits = ranked(((r.passage_id, scores[r.source_id]) for r in rows if scores[r.source_id]), top_k)
    return hits, dict(paths)
