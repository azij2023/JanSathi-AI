from dataclasses import dataclass, field
from typing import Literal

from backend.knowledge.graph_queries import Hop


@dataclass(frozen=True)
class Passage:
    source_id: str
    passage_id: str
    document_id: str
    document_title: str
    service_ids: tuple[str, ...]
    related_node_ids: tuple[str, ...]
    page_number: int
    section_id: str
    section_title: str
    original_text: str
    searchable_text: str
    language: str
    fictional: bool
    knowledge_pack_id: str
    knowledge_version: str
    knowledge_mode: str


@dataclass(frozen=True)
class Hit:
    passage_id: str
    score: float
    rank: int


Status = Literal["evidence_found", "insufficient_evidence", "clarification_required",
                 "knowledge_unavailable", "unsupported_request"]


@dataclass
class Retrieval:
    query: str = field(repr=False)
    normalized_query: str = field(repr=False)
    selected_service: str | None
    active_knowledge_mode: str
    retrieval_status: Status = "insufficient_evidence"
    evidence_passages: list[Passage] = field(default_factory=list, repr=False)
    source_references: list[tuple[str, int, str]] = field(default_factory=list)
    retrieval_methods_used: list[str] = field(default_factory=list)
    lexical_ranks: list[Hit] = field(default_factory=list)
    semantic_ranks: list[Hit] = field(default_factory=list)
    graph_ranks: list[Hit] = field(default_factory=list)
    fusion_scores: dict[str, float] = field(default_factory=dict)
    supporting_graph_paths: dict[str, list[list[Hop]]] = field(default_factory=dict)
    clarification_required: bool = False
    processing_time_ms: float = 0
    warnings: list[str] = field(default_factory=list)
