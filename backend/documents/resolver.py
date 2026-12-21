import networkx as nx

from backend.knowledge import graph_queries as graph
from backend.knowledge.graph_builder import _shared
from backend.knowledge.loader import KnowledgeUnavailableError
from .explanations import citations
from .schemas import DocumentObligation


def get_candidate_documents(service_id):
    return {d["document_id"]: d for d in graph.get_service_documents(service_id)}


def get_document_dependencies(service_id, document_id):
    doc = get_candidate_documents(service_id).get(document_id, {})
    return sorted(set(doc.get("associated_requirement_ids", [])))


def resolve_document_obligations(report, candidates):
    service = report.service_id
    meta = _shared().graph
    requirements = {r.requirement_id: r for r in report.requirements}
    if any(r.service_id != service or r.knowledge_version != meta["knowledge_version"]
           or r.knowledge_pack_id != meta["knowledge_pack_id"] for r in report.requirements):
        raise KnowledgeUnavailableError("Inconsistent assessment scope")
    dependencies = nx.DiGraph()
    dependencies.add_edges_from((key, a) for key, doc in candidates.items() for a in doc["alternative_document_ids"])
    dependencies.add_edges_from((key, a) for e in report.exceptions
                                for key in e.affected_document_ids for a in e.alternative_document_ids)
    if not nx.is_directed_acyclic_graph(dependencies):
        raise KnowledgeUnavailableError("Circular document dependencies")
    obligations = []
    for key, doc in candidates.items():
        linked = sorted(set(doc["associated_requirement_ids"]))
        # A substitute has a separate task only for an explicitly distinct obligation.
        if key in dependencies and dependencies.in_degree(key):
            parents = [candidates[k] for k in dependencies.predecessors(key)]
            if not doc["mandatory"] or any(set(linked) == set(d["associated_requirement_ids"]) for d in parents):
                continue
        relevant = [e for e in report.exceptions if key in e.affected_document_ids]
        alternatives = set(doc["alternative_document_ids"])
        alternatives.update(a for e in relevant for a in e.alternative_document_ids)
        refs = citations(service, "document", key)
        for rid in linked:
            refs.extend(citations(service, "requirement", rid))
        for e in relevant:
            refs.extend(citations(service, "exception", e.exception_id))
        obligations.append(DocumentObligation(
            service_id=service, document_id=key, obligation_id=f"{service}:{key}",
            document_name=doc["document_name"], associated_requirement_ids=linked,
            mandatory=doc["mandatory"], applicable_when=doc.get("applicable_when"),
            conditional=bool(doc.get("applicable_when") or any(requirements[r].applicable_when for r in linked)),
            alternative_document_ids=sorted(alternatives), knowledge_pack_version=meta["knowledge_version"],
            supporting_source_ids=sorted({r.source_id for r in refs}), evidence_references=refs))
    return sorted(obligations, key=lambda o: (not o.mandatory, o.document_id))


def get_mandatory_documents(checklist):
    return [i for i in checklist.items if i.mandatory and i.applicable]


def get_conditional_documents(checklist):
    return [i for i in checklist.items if i.conditional]


def get_optional_documents(checklist):
    return [i for i in checklist.items if not i.mandatory]


def get_exempt_documents(checklist):
    return [i for i in checklist.items if i.exempt]


def get_unresolved_documents(checklist):
    return [i for i in checklist.items if i.applicability_status == "UNKNOWN" or
            i.fulfilment_status in {"UNKNOWN", "HUMAN_REVIEW", "CLARIFICATION_REQUIRED"}]
