"""Exercise the real HTTP boundary with isolated owners and no provider or model downloads."""
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from backend import config
from backend.api import demo, routes
from backend.main import app
from backend.workflow import interactive
from backend.workflow.service import Workflow

BASE = demo.BASE
HELP = "I need financial assistance for my son's education."


def browser(host="127.0.0.1"):
    return TestClient(app, base_url="http://127.0.0.1:8000", client=(host, 52161))


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(config, "APP_ENV", "development")
    monkeypatch.setattr(config, "DEMO_JOURNEY_ENABLED", True)
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "demo")
    monkeypatch.setattr(config, "KNOWLEDGE_PACK_PATH", None)
    monkeypatch.setattr(demo, "workflow", Workflow(development=True, interactive=True))
    monkeypatch.setattr(routes, "workflow", Workflow(repository=routes.workflow.repository))
    retrieve = interactive.retrieve_evidence
    monkeypatch.setattr(interactive, "retrieve_evidence",
                        lambda *a, **kw: retrieve(*a, **kw, methods=["lexical", "graph"]))
    return browser()


def start(api):
    r = api.post(BASE + "/start")
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    assert "HttpOnly" in r.headers.get("set-cookie", "") or demo.COOKIE in api.cookies
    return {**r.json(), "language": "en"}


def say(api, ref, message):
    response = api.post(BASE + "/chat", json={**ref, "message": message})
    assert response.status_code == 200, response.text
    return response.json()["journey"]


@pytest.mark.parametrize("setting,value", [
    ("APP_ENV", "production"), ("DEMO_JOURNEY_ENABLED", False), ("KNOWLEDGE_MODE", "approved"),
    ("KNOWLEDGE_PACK_PATH", "custom"),
])
def test_closed(api, monkeypatch, setting, value):
    ref = start(api)
    monkeypatch.setattr(config, setting, value)
    assert api.get("/api/v1/features").json() == {"interactive_demo": False}
    for path in ("start", "chat", "reset", "report"):
        assert api.post(BASE + "/" + path, json=ref).status_code == 404


def test_only_local_browser(api):
    for headers in ({"Origin": "https://example.org"}, {"Host": "example.org"}, {"Sec-Fetch-Site": "cross-site"}):
        assert api.post(BASE + "/start", headers=headers).status_code == 404
    assert browser("192.0.2.1").post(BASE + "/start").status_code == 404
    assert BASE not in api.get("/openapi.json").text


def test_storage_separation(api):
    with pytest.raises(ValueError):
        Workflow(interactive=True)
    assert demo.workflow.repository is None
    ref = start(api)
    public = api.post("/api/v1/chat", json={"message": HELP, "language": "en"}).json()
    sid = public["session_id"]
    case = api.get(f"/api/v1/sessions/{sid}/report").json()
    assert not case["metadata"]["fictional"] and not case["evidence"] and not case["checklist"]
    assert "Pathway" not in public["response"]
    assert say(api, ref, HELP)["candidate_evidence"]
    assert api.get(f"/api/v1/sessions/{ref['session_id']}/report").status_code == 404
    foreign = {**ref, "session_id": sid}
    assert api.post(BASE + "/report", json=foreign).status_code == 404
    assert api.post(BASE + "/chat", json={**foreign, "message": "summary"}).status_code == 404
    assert UUID(sid) not in demo.workflow.memory.entries
    assert UUID(ref["session_id"]) not in routes.workflow.memory.entries


def test_ownership_restart_expiry(api):
    ref = start(api)
    assert api.post(BASE + "/report", json=ref).status_code == 404
    say(api, ref, HELP)
    stranger = browser()
    start(stranger)
    for path, data in (("chat", {**ref, "message": "yes"}), ("reset", {"session_id": ref["session_id"]}),
                       ("report", ref)):
        assert stranger.post(BASE + "/" + path, json=data).status_code == 404
    second = start(api)
    assert not say(api, second, "summary")["report"]["citizen_information"]
    assert api.post(BASE + "/reset", json={"session_id": ref["session_id"]}).status_code == 204
    assert api.post(BASE + "/report", json=ref).status_code == 404
    assert api.post(BASE + "/report", json=second).status_code == 200
    memory = demo.workflow.memory
    memory.entries[UUID(second["session_id"])].touched -= memory.timeout + 5
    assert api.post(BASE + "/report", json=second).status_code == 404


@pytest.mark.parametrize("query", ["My daughter cannot afford school fees.", HELP,
    "मुझे अपने बेटे की पढ़ाई के लिए आर्थिक सहायता चाहिए।", "Mujhe scholarship ke liye help chahiye."])
def test_two_candidates_before_confirmation(api, query):
    ref = start(api)
    j = say(api, ref, query)
    assert len(j["candidates"]) == 2 and j["pending_field"] == "income_amount"
    assert j["processing_route"] == "local_fallback"
    assert all(e["original_text"] and e["fictional"] for e in j["candidate_evidence"])
    assert j["report"]["readiness"] is None
    j = say(api, ref, "1.5 lakh")
    assert not j["report"]["metadata"]["service_id"]
    assert set(j["pending_confirmations"]) == {"income_amount", "income_period", "income_owner"}
    assert say(api, ref, "हाँ")["report"]["metadata"]["service_id"].endswith("-a")


@pytest.mark.parametrize("query", ["I need a college scholarship.", "Help me get a housing loan.", "Can I get a passport?"])
def test_scope(api, query):
    j = say(api, start(api), query)
    assert not j["candidates"] and not j["report"]["metadata"]["service_id"]
    assert not j["report"]["readiness"] and not j["report"]["evidence"]


def test_reassess_after_corrections(api):
    ref = start(api)
    for message in (HELP, "1.5 lakh", "Yes", "Class 11", "78%", "Yes", "enrolled",
                    "I have my identity proof and marksheet, but I don't have an income certificate."):
        j = say(api, ref, message)
    assert j["report"]["readiness"]["document_readiness"]["numerator"] == 2
    assert j["linked_rules"] and all(r["sources"] for r in j["report"]["requirements"])
    assert say(api, ref, "Actually I lost my marksheet.")["report"]["readiness"]["document_readiness"]["numerator"] == 1
    say(api, ref, "No, I meant 68%, not 78%.")
    j = say(api, ref, "Yes")
    assert any(r["assessment_status"] == "APPEARS_UNSATISFIED" for r in j["report"]["requirements"])
    pending = say(api, ref, "Actually our annual family income is 420000.")
    assert not pending["report"]["metadata"]["service_id"] and pending["report"]["readiness"] is None
    assert not pending["report"]["requirements"] and not pending["report"]["checklist"]
    new = say(api, ref, "Haan")["report"]
    assert new["metadata"]["service_id"].endswith("-b")
    assert all(s["source_id"] != "src-rule-a" for s in new["evidence"])
    assert api.post(BASE + "/report", json=ref).json()["checklist"] == new["checklist"]


def test_private_input_not_used_or_logged(api, caplog):
    ref = start(api)
    say(api, ref, HELP)
    j = say(api, ref, "My bank account number is 123456789")
    assert "123456789" not in str(j) + caplog.text
    assert j["current_stage"] == "unsupported_request"
    assert j["pending_field"] == "income_amount"
    assert not j["pending_confirmations"]
    assert "income_amount" in say(api, ref, "1.5 lakh")["pending_confirmations"]


def test_unavailable_retrieval_withholds_pathways(api, monkeypatch):
    def missing(*args, **kwargs):
        raise interactive.KnowledgeUnavailableError
    monkeypatch.setattr(interactive, "retrieve_evidence", missing)
    j = say(api, start(api), HELP)
    assert j["current_stage"] == "knowledge_unavailable"
    assert not j["candidates"] and j["report"]["readiness"] is None


def test_college_correction_reopens_discovery_without_stale_course(api):
    ref = start(api)
    assert not say(api, ref, "I need a college scholarship")["candidates"]
    j = say(api, ref, "Actually I need help for Class 11.")
    assert j["pending_field"] == "income_amount" and len(j["candidates"]) == 2
    assert "education_stage" not in {f["field"] for f in j["report"]["citizen_information"]}


def test_confirmed_scope_and_score_are_required(api):
    ref = start(api)
    for message in (HELP, "1.5 lakh", "No", "420000", "Yes", "Class 11", "78%"):
        j = say(api, ref, message)
    assert j["report"]["metadata"]["service_id"].endswith("-b")
    assert j["pending_confirmations"] == ["marks_percentage"]
    assert not any(r["field"] == "marks_percentage" and r["assessment_status"].startswith("APPEARS")
                   for r in j["report"]["requirements"])
    say(api, ref, "No")
    say(api, ref, "72%")
    j = say(api, ref, "Yes")
    assert any(f["field"] == "marks_percentage" and f["value"] == 72 and f["status"] == "confirmed"
               for f in j["report"]["citizen_information"])


def test_contextual_alternative_and_missing_doc(api):
    ref = start(api)
    for message in (HELP, "1.5 lakh", "Yes", "Class 11", "78%", "Yes", "enrolled", "No"):
        j = say(api, ref, message)
    assert j["pending_field"] == "document:school letter"
    say(api, ref, "Mere paas hai")
    j = say(api, ref, "Abhi nahi hai")
    docs = {d["document_id"]: d for d in j["report"]["checklist"]}
    assert docs["doc-admission"]["citizen_reported_status"] == "missing"
    assert docs["doc-admission"]["accepted_alternative_id"] == "doc-enrollment-letter"
    assert docs["doc-bank"]["fulfilment_status"] == "MISSING"


def test_repeated_unclear_answers_are_bounded(api):
    ref = start(api)
    for message in (HELP, "yes", "yes"):
        j = say(api, ref, message)
    assert not j["question"] and j["current_stage"] == "human_referral"
    assert not j["report"]["readiness"]
