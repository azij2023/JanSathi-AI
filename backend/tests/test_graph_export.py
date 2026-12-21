import json
from pathlib import Path

from backend.knowledge.graph_export import export_graph, export_service, export_evidence_path


def test_demo_snapshot():
    out = export_graph()
    snapshot = Path(__file__).parents[2] / "evaluation/step11_demo_graph.json"
    assert out == json.loads(snapshot.read_text(encoding="utf8"))
    assert len({e["id"] for e in out["edges"]}) == len(out["edges"])
    text = json.dumps(out, ensure_ascii=False)
    assert "विद्यार्थी" in text and "original_text" not in text
    out["nodes"].clear()
    assert export_graph()["nodes"]


def test_scoped_exports():
    a = "demo-student-support-a"
    service = export_service(a)
    assert "req-b-" not in json.dumps(service)
    assert "src-rule-b" not in json.dumps(service)
    assert len([n for n in service["nodes"] if n["type"] == "service"]) == 1
    path = export_evidence_path(a, "rule", "rule-a-marks-floor")
    assert len(path["nodes"]) == 4 and len(path["edges"]) == 3
    assert not export_evidence_path(a, "rule", "rule-b-marks-floor")["edges"]
