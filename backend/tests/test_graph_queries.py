from backend.knowledge import graph_queries as q

A = "demo-student-support-a"
B = "demo-student-support-b"
ROOT = "service:" + A
RULE = "rule-a-marks-floor"


def test_service_scope():
    for fn, count in [(q.get_service_requirements, 4), (q.get_service_actions, 2),
                      (q.get_service_exceptions, 1), (q.get_service_rules, 2)]:
        rows = fn(A)
        assert len(rows) == count and all(r["service_id"] == A for r in rows)
    docs = q.get_service_documents(A)
    assert len(docs) == 7
    income = next(d for d in docs if d["document_id"] == "doc-income")
    assert income["edge"]["conditional"] and len(income["applicable_when"]["all"]) == 2
    assert income["associated_requirement_ids"] == ["req-a-income"]
    assert {r["service_id"] for r in q.get_document_requirements("doc-income")} == {A, B}
    assert {r["service_id"] for r in q.get_related_services("doc-income")} == {A, B}
    assert q.get_requirement_documents("req-a-income")[0]["document_id"] == "doc-income"
    assert q.get_document_exceptions("doc-bank")[0]["service_id"] == A
    assert q.get_document_alternatives("doc-admission")[0]["document_id"] == "doc-enrollment-letter"
    assert not q.get_document_alternatives("doc-enrollment-letter")


def test_evidence():
    assert q.get_requirement_rules("req-a-marks")[0]["expected_value"] == 70
    trace = q.trace_evidence(A, "rule", RULE)
    assert [h["relationship"] for h in trace["paths"][0]] == ["REQUIRES", "GOVERNED_BY", "SUPPORTED_BY"]
    source = q.get_supporting_sources("rule", RULE)[0]
    assert trace["sources"][0]["original_text"] == source["original_text"]
    assert source["page_number"] == 4 and trace["fictional"]
    assert q.trace_evidence(B, "rule", RULE)["status"] == "evidence_unavailable"
    assert {s["source_id"] for s in q.get_service_evidence(A) if s["direct"]} == {"src-overview"}


def test_bounded_routes():
    target = "source:src-rule-a"
    assert not q.dependency_paths(ROOT, target, max_depth=1)
    assert len(q.dependency_paths(ROOT, target, limit=1)) == 1
    assert not q.dependency_paths(ROOT, target, limit=0)
    assert not q.get_dependency_path(ROOT, "requirement:req-b-income")
    assert not q.get_dependency_path("source:src-overview", ROOT)
    reverse = q.get_dependency_path("document:doc-income", ROOT)
    assert len(reverse) == 2 and all(h["reverse"] for h in reverse)
    for dest, middle in [("document:doc-enrollment-letter", "VERIFIED_BY"),
                         ("source:src-documents", "AFFECTS_DOCUMENT")]:
        assert any(len(p) == 3 and p[1]["relationship"] == middle for p in q.dependency_paths(ROOT, dest))


def test_unknown():
    assert q.get_node_summary("service", "none") is None
    assert not q.get_service_documents("none")
    assert not q.get_service_subgraph("none")
    assert not q.get_dependency_path(ROOT, "none")
