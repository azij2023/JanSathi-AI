"""Run from repository root: python -m evaluation.run_step11_graph_demo."""
import json
import sys
from pathlib import Path
from statistics import median
from timeit import repeat

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend import config
from backend.knowledge import graph_queries as q
from backend.knowledge.graph_builder import build_knowledge_graph, get_graph, get_graph_summary, get_node
from backend.knowledge.graph_export import export_graph
from backend.knowledge.graph_validation import validate_graph
from backend.knowledge.loader import load_knowledge_pack


def ids(rows):
    return [row["original_record_id"] for row in rows]


def main():
    if config.KNOWLEDGE_MODE != "demo" or config.KNOWLEDGE_PACK_PATH:
        raise SystemExit("Requires bundled demo mode with no external path.")
    pack = load_knowledge_pack("demo").pack
    g = get_graph()
    if validate_graph(g, pack) or not g.graph["fictional"]:
        raise SystemExit("Refusing to export an unverified graph.")
    a, b = "demo-student-support-a", "demo-student-support-b"
    rule = "rule-a-marks-floor"
    docs = q.get_service_documents(a)
    print("FICTIONAL ONLY", get_graph_summary(g))
    print("1", [n for n in g if n.startswith("service:")])
    print("2", ids(q.get_service_requirements(a)))
    print("3", ids(docs))
    print("4", [(r["rule_id"], r["operator"], r["expected_value"], r["unit"])
                for r in q.get_requirement_rules("req-a-marks")])
    trace = q.trace_evidence(a, "rule", rule)
    print("5", trace["sources"][0]["original_text"])
    print("6", ids(q.get_document_requirements("doc-income")))
    print("7", {d["document_id"]: ids(q.get_document_alternatives(d["document_id"]))
                for d in docs if d["alternative_document_ids"]})
    print("8", {d["document_id"]: d["applicable_when"] for d in docs if d.get("applicable_when")})
    print("9", ids(q.get_document_exceptions("doc-bank")))
    print("10", trace["paths"])
    print("11", {s: [(r["requirement_id"], r["field_name"]) for r in q.get_service_requirements(s)]
                 for s in (a, b)})
    print("12", get_node("service:absent"))
    output = Path(__file__).with_name("step11_demo_graph.json")
    output.write_text(json.dumps(export_graph(g), ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    for name, task in {
        "build": lambda: build_knowledge_graph(pack),
        "service": lambda: get_node("service:" + a),
        "document": lambda: get_node("document:doc-income"),
        "trace": lambda: q.trace_evidence(a, "rule", rule),
        "subgraph": lambda: q.get_service_subgraph(a),
        "export": lambda: json.dumps(export_graph(g), ensure_ascii=False),
    }.items():
        print(name, round(median(repeat(task, repeat=5, number=100))*10000, 2), "us/call")


if __name__ == "__main__":
    main()
