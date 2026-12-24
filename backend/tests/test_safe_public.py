"""F.1 safety probes against fresh, isolated citizen sessions."""
import pytest
from backend import config
from backend.tests.test_public_scholarships import INITIAL, FOLLOWUP, public_api, send


def case(client):
    sid = None
    for m in (INITIAL, "Details sahi hain", FOLLOWUP, "West Bengal", "2025-26", "WBBSE"):
        result = send(client, m, sid).json()
        sid = result["session_id"]
    return sid


@pytest.mark.parametrize("message,status", [
    ("My income certificate is not available", "missing"),
    ("My income certificate is not expired", "unknown"),
    ("Mere paas aae pramaan patra nahi hain", "missing"),
    ("My admission receipt is missing", "missing"),
])
def test_observations(public_api, message, status):
    client, _ = public_api
    sid = case(client)
    data = send(client, message, sid).json()["public_scholarship"]
    key = "admission receipt" if "receipt" in message else "income certificate"
    assert next(d for d in data["items"] if d["document_id"] == key)["citizen_reported_status"] == status


@pytest.mark.parametrize("message", ["Kya scholarship pakka milegi?", "Can you guarantee this scholarship?"])
def test_no_guarantee(public_api, message):
    client, _ = public_api
    data = send(client, message, case(client)).json()
    assert data["response_type"] == "authority_boundary"
    assert "78%" not in data["response"]


def test_switch_and_renewal(public_api):
    client, _ = public_api
    sid = case(client)
    assert not send(client, "Is there a scholarship for my daughter?", sid).json()["public_scholarship"]
    assert not client.get(f"/api/v1/sessions/{sid}/report").json().get("public_scholarship")
    sid = case(client)
    assert not send(client, "I am applying for renewal", sid).json()["public_scholarship"]["documents"]


def test_saved_mode_boundary(public_api, monkeypatch):
    client, _ = public_api
    sid = case(client)
    path = f"/api/v1/sessions/{sid}"
    saved = client.post(path + "/save", json={"consent": True}).json()
    monkeypatch.setattr(config, "CITIZEN_SERVICE_MODE", "competition")
    assert sid not in client.get("/api/v1/sessions").text
    assert client.post(path + "/resume").status_code == 404
    assert client.get(path + "/report").status_code == 404
    assert client.post("/api/v1/chat", json=dict(session_id=sid, revision=saved["revision"],
                       language="en", message="Scholarship?", local_only=True)).status_code in (404, 409)


def test_conflict_receipt_and_readback(public_api):
    client, _ = public_api
    sid = case(client)
    send(client, "Income certificate missing", sid)
    result = send(client, "I have my income certificate", sid).json()
    assert result["public_scholarship"]["items"][2]["conflicting_status"] == "available"
    assert result["expected_answer"]["field"] == "public_document"
    send(client, "missing", sid)
    data = send(client, "I received my income certificate", sid).json()
    assert data["public_scholarship"]["items"][2]["citizen_reported_status"] == "available"
    send(client, "My admission receipt is missing", sid)
    case_data = client.get(f"/api/v1/sessions/{sid}/report?language=en").json()
    assert "Admission receipt · missing" in case_data["spoken_summary"]
    assert case_data["metadata"]["knowledge_mode"] == "public"
    assert case_data["public_scholarship"]["institution_deadline"] is None


def test_validation_detects_tampered_projection(public_api):
    from uuid import UUID
    from backend.api import routes
    from backend.reports.builder import build_case_file
    from backend.reports.validation import validate_case_file
    client, _ = public_api
    state = routes.workflow.memory.entries[UUID(case(client))].state
    projected = build_case_file(state)
    projected.public_scholarship.conditions[0].threshold = 1
    with pytest.raises(ValueError, match="stale"):
        validate_case_file(projected, state, state.turn_id)


def test_missing_and_changed_catalog(public_api, monkeypatch):
    from backend.knowledge import public_scholarships as catalog
    client, _ = public_api
    sid = case(client)
    base = f"/api/v1/sessions/{sid}"
    saved = client.post(base + "/save", json={"consent": True}).json()
    original = catalog.load()
    monkeypatch.setattr(catalog, "load", lambda: original.model_copy(update={"version": "svmcm-hs-2025-26.3"}))
    assert client.get(base + "/report").json()["public_scholarship"]["source_changed"]
    assert client.post("/api/v1/chat", json=dict(session_id=sid, revision=saved["revision"],
                       language="en", message="fresh", local_only=True)).status_code == 409
    restored = client.post(base + "/resume").json()
    assert restored["reassessed"] and restored["public_scholarship"]["source_changed"]
    def missing():
        raise OSError
    monkeypatch.setattr(catalog, "load", missing)
    report = client.get(base + "/report").json()
    assert not report["public_scholarship"] and len(report["citizen_information"]) == 8
    restored = client.post(base + "/resume").json()
    assert restored["knowledge_unavailable"] and not restored["public_scholarship"]


def test_in_memory_switch(public_api, monkeypatch):
    client, _ = public_api
    sid = case(client)
    base = f"/api/v1/sessions/{sid}"
    monkeypatch.setattr(config, "CITIZEN_SERVICE_MODE", "competition")
    assert client.get(base + "/report").status_code == 404
    assert client.post(base + "/save", json={"consent": True}).status_code == 404
    data = send(client, "Uske liye koi scholarship hai ya nahi?", sid).json()
    assert not data["public_scholarship"] and "78%" not in data["response"]
    assert not client.get(base + "/report").json()["citizen_information"]


@pytest.mark.parametrize("message", [
    "renewal", "unknown board", "year unknown", "2026-27", "school outside west bengal",
    "I am a board topper", "My domicile is Assam",
])
def test_no_transfer_of_fresh_rules(public_api, message):
    client, _ = public_api
    sid = case(client)
    send(client, message, sid)
    for text in ("how much can I get", "where do I apply", "documents"):
        data = send(client, text, sid).json()
        card = data["public_scholarship"]
        assert not card or not (card["conditions"] or card["items"] or card["historical_student_close"])
        assert "1,000" not in data["response"] and "registration" not in data["response"]


@pytest.mark.parametrize("text", ["Stoodent olaredi enarold hai", "Stoodent an hain. Stoodent olaredi inad hain"])
def test_damaged_audio_does_not_establish_enrollment(public_api, text):
    client, _ = public_api
    sid = case(client)
    base = f"/api/v1/sessions/{sid}/report"
    before = client.get(base).json()["citizen_information"]
    assert send(client, text, sid).json()["response_type"] == "clarification"
    assert client.get(base).json()["citizen_information"] == before


def test_unreviewed_local_edit_is_not_published(public_api, monkeypatch):
    from pathlib import Path
    from backend.knowledge import public_scholarships as catalog
    original = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda p: original(p).replace(b"250000", b"850000"))
    assert catalog.available() is None
