"""Identity and scope checks are distinct from relevance and entailment."""
from .schemas import Passage


def valid(row: Passage, graph, service: str | None) -> bool:
    node = "source:" + row.source_id
    source = graph.nodes.get(node)
    if not source or not row.original_text.strip() or row.original_text not in source["original_text"]:
        return False
    fields = ("source_id", "document_id", "document_title", "page_number", "section_id",
              "section_title", "language", "fictional", "knowledge_pack_id", "knowledge_version", "knowledge_mode")
    if any(getattr(row, key) != source[key] for key in fields):
        return False
    if service is None:
        return True
    root = "service:" + service
    return service in row.service_ids and any(
        n == root or graph.has_edge(root, n) for n in graph.predecessors(node)
    )
