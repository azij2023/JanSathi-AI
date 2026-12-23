"""HTTP regressions for the reviewed public catalog and saved-state boundaries."""
import pytest
from fastapi.testclient import TestClient

from backend import config
from backend.api import routes
from backend.database.session_repository import SQLiteSessions
from backend.knowledge.public_scholarships import Pack, load
from backend.main import app
from backend.workflow.service import Workflow


INITIAL = ("Mera beta gyarahvin kaksha mein padhta hai mera parivaar ki saalana aay dedh lakh rupaye hai "
           "mera beta ko dasvin mein athattar pratishat ank mile hai mujhe uski padhai ke liye aarthik sahayata chahiye")
FOLLOWUP = "Usamedal ye koee scholarship hai yaa nahi"


@pytest.fixture
def public_api(tmp_path, monkeypatch):
    async def unexpected_provider(*args):
        pytest.fail("Public chat attempted provider inference")

    monkeypatch.setattr(config, "GROQ_API_KEY", None)
    monkeypatch.setattr(config, "PERSISTENCE_ENABLED", True)
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "demo")
    monkeypatch.setattr(config, "KNOWLEDGE_PACK_PATH", None)
    monkeypatch.setattr(config, "CITIZEN_SERVICE_MODE", "public")
    store = SQLiteSessions(tmp_path / "scholarship.db")
    monkeypatch.setattr(routes, "workflow", Workflow(routes._generate, repository=store))
    monkeypatch.setattr(routes, "generate_reply", unexpected_provider)
    with TestClient(app) as client:
        yield client, store


def send(client, message, sid=None, revision=None, language="hinglish"):
    result = client.post("/api/v1/chat", json={"session_id": sid, "revision": revision,
                         "language": language, "message": message, "local_only": True})
    assert result.is_success, result.text
    return result


def test_exact_followup_and_restart(public_api, monkeypatch):
    client, store = public_api
    sid = send(client, INITIAL).json()["session_id"]
    confirm = send(client, "Details sahi hain", sid).json()
    assert "Details confirm ho gayi hain" in confirm["response"]
    assert send(client, FOLLOWUP, sid).json()["expected_answer"]["field"] == "public_domicile"
    for text in ("West Bengal", "2025-26", "WBBSE", "Mere paas aay pramaan patra nahi hai"):
        result = send(client, text, sid).json()
    assert "nahi hai" in result["public_scholarship"]["documents"][2]

    base = f"/api/v1/sessions/{sid}"
    saved = client.post(base + "/save", json={"consent": True})
    assert saved.is_success, saved.text
    monkeypatch.setattr(routes, "workflow", Workflow(routes._generate, repository=store))
    resumed = client.post(base + "/resume")
    assert resumed.is_success, resumed.text
    correction = send(client, "Actually meri family ki saalana income chaar lakh bees hazaar rupaye hai.",
                      sid, resumed.json()["revision"])
    assert "₹4,20,000" in " ".join(correction.json()["public_scholarship"]["comparisons"])
    report = client.get(base + "/report?language=en").json()
    assert not report["metadata"]["fictional"]
    assert len(report["citizen_information"]) == 8
    assert all("1,50,000" not in row for row in report["public_scholarship"]["comparisons"])
    assert "outside standard criterion" in report["public_scholarship"]["comparisons"][1]
    with TestClient(app) as other:
        assert other.get(base + "/report").status_code == 404


def test_future_year_and_competition(public_api, monkeypatch):
    client, _ = public_api
    sid = send(client, FOLLOWUP).json()["session_id"]
    for text in ("West Bengal", "2026-27", "Last date kab hai?"):
        result = send(client, text, sid).json()
    card = result["public_scholarship"]
    assert card["year"] == "2025-26" and not card["comparisons"] and not card["documents"]
    assert "unverified" not in card["next_action"] and "verified nahi hai" in card["status"]
    monkeypatch.setattr(config, "CITIZEN_SERVICE_MODE", "competition")
    assert send(client, FOLLOWUP, sid).json()["public_scholarship"] is None
    assert client.get(f"/api/v1/sessions/{sid}/report").json()["public_scholarship"] is None


def test_reject_non_official_url():
    pack = load().model_dump()
    pack["sources"] = {**pack["sources"], "portal": "https://svmcm.wb.gov.in.example.org/"}
    with pytest.raises(ValueError, match="Unapproved source URL"):
        Pack.model_validate(pack)
