"""No network, model loading or generated citizen data."""
from dataclasses import replace

import pytest

from backend import config
from backend.knowledge.graph_builder import _shared
from backend.retrieval import hybrid as h
from backend.retrieval.corpus import chunks, corpus
from backend.retrieval.evidence import valid
from backend.retrieval.fusion import fuse
from backend.retrieval.lexical import build_lexical_index, refresh_lexical_index, search_lexical
from backend.retrieval.normalization import normalize
from backend.retrieval.schemas import Hit

A = "demo-student-support-a"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "demo")
    monkeypatch.setattr(config, "KNOWLEDGE_PACK_PATH", None)

    def unavailable(*args):
        raise RuntimeError("offline")

    monkeypatch.setattr(h, "search_semantic", unavailable)


def test_corpus_identity():
    g = _shared()
    rows, _ = corpus(g)
    assert len({r.source_id for r in rows}) == len(rows) == 8
    for r in rows:
        source = g.nodes["source:" + r.source_id]
        assert r.original_text == source["original_text"]
        assert r.page_number == source["page_number"] and r.section_id == source["section_id"]
    assert any("काल्पनिक" in r.original_text for r in rows)
    text = "नमस्ते test " * 500
    assert "".join(chunks(text)) == text


@pytest.mark.parametrize("text, expected", [
    ("  INCOME, Certificate!", "income certificate"), ("आय प्रमाण पत्र", "income certificate"),
    ("kamai ka proof", "income certificate"), ("income ka certificate", "income certificate"),
    ("कागज़", "documents"), ("अंकपत्र", "marksheet"), ("३ लाख", "300000"),
    ("2,50,000", "250000"), ("७०%", "70 %"), ("नहीं", "नहीं"), ("nahi", "nahi"),
    ("don't", "do not"),
])
def test_terms(text, expected):
    assert normalize(text, corpus(_shared())[1]) == expected


def test_lexical():
    rows, _ = corpus(_shared())
    idx = refresh_lexical_index(rows + rows)
    assert len(idx.rows) == len(rows)
    hits = search_lexical(idx, "income certificate", 1)
    assert len(hits) == 1 and hits[0].passage_id.startswith("src-documents:")
    assert hits[0].score > 0 and hits[0].rank == 1
    for text in ("", "zxqw", "a"):
        assert not search_lexical(idx, text)
    assert not search_lexical(build_lexical_index(()), "marks")


def test_fusion():
    a, b = Hit("a", 0.1, 1), Hit("b", 100, 2)
    assert fuse([a, a, b], [], [b]) == {"b": 1/62 + 1/61, "a": 1/61}
    assert list(fuse([b], [a])) == ["a", "b"]
    assert fuse([a], k=0) == {"a": 1}
    assert fuse() == {}


@pytest.mark.parametrize("change", [
    {"source_id": "absent"}, {"knowledge_version": "stale"}, {"fictional": False},
    {"knowledge_mode": "approved"}, {"original_text": "changed"}, {"page_number": 888},
    {"section_id": "other"}, {"knowledge_pack_id": "other"},
])
def test_reject_mismatches(change):
    row = corpus(_shared())[0][0]
    assert valid(row, _shared(), None)
    assert not valid(replace(row, **change), _shared(), None)


def test_scope_and_fallback():
    result = h.retrieve_evidence("minimum marks", A, top_k=1)
    assert result.retrieval_status == "evidence_found"
    assert result.retrieval_methods_used == ["lexical", "graph"]
    assert "semantic unavailable" in result.warnings
    assert len(result.evidence_passages) == 1
    assert result.source_references == [("src-rule-a", 4, "pathway-a-values")]
    assert "src-rule-b:0" not in result.fusion_scores
    assert result.query == "minimum marks" and result.supporting_graph_paths["src-rule-a"]
    assert h.retrieve_evidence("pathway B marks", A).clarification_required
    assert h.retrieve_evidence("marks", A, entities={"requirement_id": "req-b-marks"}).clarification_required


@pytest.mark.parametrize("entities, expected", [
    ({"rule_id": "rule-a-income-band"}, "src-rule-a"),
    ({"marks_percentage": 72}, "src-rule-a"),
    ({"income_amount": 100}, "src-rule-a"),
    ({"exception_id": "exception-minor-bank-proof"}, "src-exception"),
    ({"document_id": "doc-income"}, "src-documents"),
])
def test_graph_context(entities, expected):
    r = h.retrieve_evidence("details", A, entities=entities, methods=["graph"])
    assert expected in r.supporting_graph_paths


def test_directed_alternatives_and_conditions():
    r = h.retrieve_evidence("alternative", A, entities={"document_id": "doc-bank"})
    edges = [hop for path in r.supporting_graph_paths["src-documents"] for hop in path]
    alt = next(hop for hop in edges if hop["relationship"] == "HAS_ALTERNATIVE")
    assert alt["target"] == "document:doc-guardian-bank"
    assert _shared()[alt["source"]][alt["target"]]["HAS_ALTERNATIVE"]["conditional"]


def test_safe_outcomes(monkeypatch):
    assert h.retrieve_evidence(" ").clarification_required
    assert h.retrieve_evidence("minimum marks").clarification_required
    assert h.retrieve_evidence("marks", "unknown").retrieval_status == "unsupported_request"
    assert h.retrieve_evidence("zxqw").retrieval_status == "insufficient_evidence"
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "approved")
    assert h.retrieve_evidence("marks").retrieval_status == "knowledge_unavailable"
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "demo")
    monkeypatch.setattr(h, "corpus", lambda g: ((), {}))
    assert h.retrieve_evidence("marks").retrieval_status == "knowledge_unavailable"
