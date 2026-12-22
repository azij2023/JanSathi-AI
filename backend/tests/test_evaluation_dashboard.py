import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from backend import config
from backend.evaluation import benchmarks
from backend.knowledge.graph_builder import _shared
from backend.main import app
from evaluation.run_step18_traces import hybrid_regressions, record

BASE = "/api/v1/evaluation/"
LOCAL = "http://127.0.0.1:8000"
A = "demo-student-support-a"
B = "demo-student-support-b"


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(config, "EVALUATION_ENABLED", True)
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "demo")
    monkeypatch.setattr(config, "KNOWLEDGE_PACK_PATH", None)
    return TestClient(app, base_url=LOCAL, client=("127.0.0.1", 53125))


@pytest.mark.parametrize("path", ["overview", "benchmarks", "graph", "graph/nodes/rule:rule-a-income-band?service="+A,
                                  "failures", "evidence", "evidence/src-rule-a", "scenarios", "scenarios/complete"])
def test_boundary(client, path, monkeypatch):
    url = BASE + path
    r = client.get(url, headers={"Origin": "http://localhost:5173", "Cookie": "owner=never-echo-this"})
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    assert "set-cookie" not in r.headers
    for private in ["never-echo-this", "request_id", "req_01", "provider_diagnostic", "session_id", "owner_id",
                    "gsk_", "api_key", "system_prompt", "user_profile", "C:\\", "sqlite"]:
        assert private.lower() not in r.text.lower()
    assert client.get(url, headers={"Origin": "https://example.org"}).status_code == 404
    assert client.get(url, headers={"Host": "example.org"}).status_code == 404
    assert TestClient(app, base_url=LOCAL, client=("192.0.2.20", 301)).get(url).status_code == 404
    monkeypatch.setattr(config, "KNOWLEDGE_PACK_PATH", "custom")
    assert client.get(url).status_code == 404
    monkeypatch.setattr(config, "KNOWLEDGE_PACK_PATH", None)
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "approved")
    assert client.get(url).status_code == 404
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "demo")
    monkeypatch.setattr(config, "EVALUATION_ENABLED", False)
    assert client.get(url).status_code == 404


@pytest.mark.parametrize("path,code", [("scenarios/missing", 404), ("evidence/.env", 422), ("graph?service=unknown", 404),
    ("evidence?q=" + "z"*101, 422), ("graph/nodes/invalid?service=" + A, 422),
    ("graph/nodes/rule:rule-a-income-band?service=" + B, 404), ("graph?service=..", 422)])
def test_invalid_urls(client, path, code):
    assert client.get(BASE + path).status_code == code


@pytest.mark.parametrize("service", [A, B])
def test_graph_is_scoped_with_real_edges_and_evidence(client, service):
    graph = client.get(BASE + "graph", params={"service": service}).json()
    ids = {n["id"] for n in graph["nodes"]}
    assert graph["service"] == "service:" + service
    assert len([n for n in ids if n.startswith("service:")]) == 1
    assert "original_text" not in json.dumps(graph)
    edges = {(e["source"], e["target"], e["relationship"]) for e in graph["edges"]}
    assert edges == set(_shared().subgraph(ids).edges(keys=True))
    for node in ids:
        data = client.get(BASE + "graph/nodes/" + node, params={"service": service}).json()
        assert data["id"] == node
        for path in data["paths"]:
            assert path[0]["source"] == graph["service"]
            assert path[-1]["relationship"] == "SUPPORTED_BY"
            assert all((e["source"], e["target"], e["relationship"]) in edges for e in path)
    assert any(len(path) == 3 for path in client.get(
        BASE + "graph/nodes/service:" + service, params={"service": service}).json()["paths"])


def test_source_wording_and_scope(client):
    for source in client.get(BASE + "evidence").json():
        key = source["source_id"]
        assert source["original_text"] == _shared().nodes["source:" + key]["original_text"]
        assert client.get(BASE + "evidence/" + key).json() == source
    assert client.get(BASE + "evidence", params={"q": "src-rule-a", "service": B}).json() == []
    assert len(client.get(BASE + "evidence", params={"q": "src-rule-a", "service": A}).json()) == 1


def test_metrics_use_their_own_denominators(client):
    rows = client.get(BASE + "overview").json()
    by_name = {r["name"]: r for r in rows}
    assert by_name["Graph nodes"]["value"] == len(_shared())
    assert by_name["Relationships"]["value"] == _shared().size()
    assert by_name["Hit rate @1"]["denominator"] == 34
    assert by_name["MRR"]["value"] == pytest.approx(33.5/34)
    assert by_name["Entity F1"]["value"] == pytest.approx(126/144*100)
    assert by_name["Evaluated scenarios"]["value"] == 256
    assert all(r["definition"] and r["mode"] and r["dataset"] and r["limitation"] for r in rows)
    data = client.get(BASE + "benchmarks").json()
    languages = [r for r in data if r["group"] == "Language"]
    assert sum(r["size"] for r in languages) == 36
    assert sum(r["numerator"] for r in languages) == 32
    held = [r for r in data if r["group"] == "Legacy" and r["series"] == "held out" and r["name"] == "Intent accuracy"]
    assert [r["numerator"] for r in held] == [4, 9]
    assert next(r for r in data if r["name"] == "API cost")["value"] is None
    assert len([r for r in data if r["name"] == "MRR"]) == 15


@pytest.mark.parametrize("raw", [None, "{}", "[]", "invalid"])
def test_missing_empty_or_invalid_measurements(client, monkeypatch, tmp_path, raw):
    if raw:
        (tmp_path / "step12_retrieval_results.json").write_text(raw)
    with monkeypatch.context() as patch:
        patch.setattr(benchmarks, "ROOT", tmp_path)
        benchmarks.artifact.cache_clear()
        data = client.get(BASE + "overview").json()
        assert any(r["dataset"] == benchmarks.RETRIEVAL and r["value"] is None for r in data)
        assert all(r["group"] == "Knowledge" or r["value"] is None for r in data)
    benchmarks.artifact.cache_clear()


def test_recordings_are_bounded_and_not_sessions(client, monkeypatch):
    from backend.api.routes import workflow
    before = list(workflow.memory.entries)
    monkeypatch.setattr(workflow, "run", lambda *args, **kwargs: pytest.fail("live workflow"))
    scenarios = client.get(BASE + "scenarios").json()
    assert len(scenarios) == 13
    assert all("turns" not in row for row in scenarios)
    for row in scenarios:
        item = client.get(BASE + "scenarios/" + row["id"]).json()
        assert item["synthetic"] and item["version"] == _shared().graph["knowledge_version"]
        for t in item["turns"]:
            ran = [s for s in t["stages"] if s["status"] != "skipped"]
            assert [s["outputs"]["next"] for s in ran] == [s["node"] for s in ran[1:]] + ["end"]
            assert all(s["ms"] >= 0 for s in ran)
            assert all("source:" + key in _shared() for s in ran for key in s["sources"])
        if row["id"] == "authority":
            assert len(ran) == 2 and not t["decisions"]
        if row["id"] == "income":
            assert t["readiness"]["percentage"] is None
    assert before == list(workflow.memory.entries)
    assert client.post(BASE + "scenarios", json={"message": "private"}).status_code == 405


def test_real_offline_replay_matches_recorded_decisions(client):
    replay = asyncio.run(record("correction", "Correction", "income correction"))
    saved = client.get(BASE + "scenarios/correction").json()
    for i, turn in enumerate(replay.turns):
        assert saved["turns"][i]["decisions"] == turn.model_dump(mode="json")["decisions"]
    assert [t.decisions[1].value for t in replay.turns] == [150000, 450000]
    assert [t.decisions[1].outcome for t in replay.turns] == ["APPEARS_SATISFIED", "APPEARS_UNSATISFIED"]


def test_archived_hybrid_misses_replayed_offline():
    replay = hybrid_regressions()
    assert replay == benchmarks.artifact("step18_extraction")["hybrid_regressions"]
    assert set(replay) == {"T6", "T8", "T9", "T10"}
    assert all(all(fields.values()) for fields in replay.values())


def test_history_keeps_negative_results(client):
    rows = client.get(BASE + "failures").json()
    assert any(r["scenario"] == "18 · F33" and r["actual"] == "Omitted" for r in rows)
    assert any(r["category"] == "Structured output" for r in rows)
    assert any(r["component"] == "Speech" and r["status"] == "Not yet evaluated" for r in rows)
