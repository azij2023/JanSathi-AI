import pytest
from backend import config
from backend.knowledge import graph_builder as b
from backend.knowledge.loader import load_knowledge_pack, KnowledgeUnavailableError

import networkx as nx


def test_projection():
    pack = load_knowledge_pack("demo").pack
    g = b.build_knowledge_graph(pack)
    assert isinstance(g, nx.MultiDiGraph)
    assert len(g) == 37
    for kind in b.KINDS:
        for r in getattr(pack, kind + "s"):
            assert g.nodes[f"{kind}:{getattr(r, kind + '_id')}"]["node_type"] == kind
    assert all("document_states" not in d and "citizen_id" not in d for _, d in g.nodes(data=True))
    assert b.get_graph_summary(g)["covered"] == 29
    assert list(nx.isolates(g)) == ["source:src-hindi-warning"]
    assert nx.utils.graphs_equal(g, b.build_knowledge_graph(pack))


def test_parallel_edges_and_duplicate_references():
    pack = load_knowledge_pack("demo").pack
    e = pack.exceptions[0]
    e.affected_document_ids.extend(e.alternative_document_ids * 2)
    g = b.build_knowledge_graph(pack)
    assert set(g["exception:" + e.exception_id]["document:doc-guardian-bank"]) == {
        "AFFECTS_DOCUMENT", "PERMITS_ALTERNATIVE"}


def test_cache_and_nested_copy(monkeypatch):
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "demo")
    monkeypatch.setattr(config, "KNOWLEDGE_PACK_PATH", None)
    g = b.refresh_graph()
    first = b._shared()
    n = "document:doc-income"
    g.nodes[n]["aliases"].clear()
    b.get_node(n)["source_ids"].clear()
    b.get_node_relationships(n)[0]["source_ids"].clear()
    assert b.get_node(n)["aliases"] and b.get_node(n)["source_ids"]
    assert b._shared() is first
    with pytest.raises(nx.NetworkXError):
        g.remove_node(n)
    b.refresh_graph()
    assert b._shared() is not first


def test_approved_never_uses_cached_demo(monkeypatch):
    monkeypatch.setattr(config, "KNOWLEDGE_PACK_PATH", None)
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "demo")
    b.get_graph()
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "approved")
    with pytest.raises(KnowledgeUnavailableError):
        b.get_graph()
