"""Resolve direct links again against a single active graph. No ranked excerpts."""
from backend.knowledge import graph_queries as graph
from backend.knowledge.graph_builder import _shared
from backend.knowledge.loader import KnowledgeUnavailableError
from .schemas import Evidence


def get_report_evidence(policy, checklist):
    service = policy.service_id
    g = _shared()
    targets = {"service:" + service}
    references = []
    for row in policy.requirements:
        targets.add("requirement:" + row.requirement_id)
        targets.update("rule:" + key for key in row.rule_ids)
        if row.explanation_code == "missing_or_inconsistent_evidence":
            raise KnowledgeUnavailableError("Missing requirement evidence")
        references.extend(row.evidence_references)
    for row in checklist.items:
        targets.add("document:" + row.document_id)
        if not row.explanation_parameters["evidence_complete"]:
            raise KnowledgeUnavailableError("Missing document evidence")
        for alt in row.alternatives:
            targets.add("document:" + alt.document_id)
            references.extend(alt.evidence_references)
        references.extend(row.evidence_references)
    for action in [checklist.primary_action, *checklist.remaining_actions]:
        if action.action_id:
            targets.add("action:" + action.action_id)
        references.extend(action.evidence_references)
    for exception in policy.exceptions:
        targets.add("exception:" + exception.exception_id)
        references.extend(exception.evidence_references)

    sources, direct = {}, {}
    for target in sorted(targets | {ref.direct_for for ref in references}):
        trace = graph.trace_evidence(service, *target.split(":", 1))
        records = trace["sources"]
        direct[target] = {s["source_id"] for s in records}
        if (trace["status"] != "available" or not records or
                direct[target] != set(g.nodes[target]["source_ids"]) or
                any(trace.get(k) != v for k, v in g.graph.items())):
            raise KnowledgeUnavailableError("Unverified link")
        for source in records:
            key = source["source_id"]
            if (source != g.nodes.get("source:" + key) or not source["original_text"].strip()
                    or any(source.get(k) != v for k, v in g.graph.items())):
                raise KnowledgeUnavailableError("Unverified passage")
            sources[key] = source
    for ref in references:
        if ref.source_id not in direct[ref.direct_for] or any(
            sources[ref.source_id].get(k) != v for k, v in ref.model_dump(exclude={"direct_for"}).items()
        ):
            raise KnowledgeUnavailableError("Stale citation")
    evidence = [Evidence(reference=f"S{i}", **{k: source[k] for k in Evidence.model_fields if k != "reference"})
                for i, (_, source) in enumerate(sorted(sources.items()), 1)]
    numbers = {s.source_id: s.reference for s in evidence}

    def links(refs):
        return [numbers[k] for k in sorted({ref.source_id for ref in refs})]

    return evidence, links, [numbers[k] for k in sorted(direct["service:" + service])]
