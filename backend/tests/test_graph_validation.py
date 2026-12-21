import pytest

from backend.knowledge.graph_builder import build_knowledge_graph
from backend.knowledge.graph_validation import validate_graph
from backend.knowledge.loader import load_knowledge_pack, KnowledgePackValidationError


@pytest.fixture
def pack():
    return load_knowledge_pack("demo").pack


@pytest.mark.parametrize("change", [
    lambda g: g.remove_node("source:src-rule-a"),
    lambda g: g.add_node("unexpected"),
    lambda g: g.add_edge("document:doc-income", "phantom", key="BAD"),
    lambda g: g.add_edge("requirement:req-a-income", "service:demo-student-support-a", key="REQUIRES"),
    lambda g: g.add_edge("service:demo-student-support-b", "requirement:req-a-income", key="REQUIRES"),
    lambda g: g.remove_edge("rule:rule-a-marks-floor", "source:src-rule-a"),
    lambda g: g.add_edge("document:doc-enrollment-letter", "document:doc-admission", key="HAS_ALTERNATIVE"),
    lambda g: g.nodes["document:doc-bank"].update(knowledge_mode="approved"),
    lambda g: g.graph.update(fictional=False),
])
def test_audit_detects_corruption(pack, change):
    g = build_knowledge_graph(pack)
    assert not validate_graph(g, pack)
    change(g)
    assert validate_graph(g, pack)


def test_no_implicit_nodes(pack):
    pack.services[0].document_ids.append("missing")
    with pytest.raises(KnowledgePackValidationError):
        build_knowledge_graph(pack)


def test_duplicate_record(pack):
    pack.actions.append(pack.actions[0])
    with pytest.raises(KnowledgePackValidationError):
        build_knowledge_graph(pack)
