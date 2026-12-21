import asyncio
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend import config
from backend.api import routes
from backend.database.connection import transaction
from backend.database.schemas import RevisionConflict, SavedUnavailable
from backend.database.session_repository import SQLiteSessions
from backend.main import app
from backend.workflow.service import Workflow, offline
from evaluation.run_step15_document_demo import A, environment
from evaluation.run_step16_persistence_demo import exercise

CHAT = "/api/v1/chat"
URL = "/api/v1/sessions"
DETAILS = "My son is in Class 11, scored 78 percent and our annual family income is 150000."


@pytest.fixture(autouse=True)
def local(monkeypatch):
    monkeypatch.setattr(config, "PERSISTENCE_ENABLED", True)
    with environment():
        yield


def test_synthetic_restart_demo(tmp_path):
    asyncio.run(exercise(tmp_path / "demo.db"))


def test_temporary_until_consent_and_restart(monkeypatch):
    store = routes.workflow.repository
    with TestClient(app) as browser:
        first = browser.post(CHAT, json=dict(message=DETAILS, language="hi"))
        sid = first.json()["session_id"]
        assert "max-age" not in first.headers["set-cookie"].lower()
        assert not store.path.exists()
        url = URL + "/" + sid
        for invalid in ({}, {"consent": False}, {"consent": "true"}, {"consent": 1}):
            assert browser.post(url + "/save", json=invalid).status_code == 422
        assert not store.path.exists()
        assert browser.post(CHAT, json=dict(message="I have a marksheet.", language="hi", session_id=sid)).is_success
        result = browser.post(url + "/save", json={"consent": True})
        assert result.status_code == 200 and result.json()["revision"] == 1
        assert all(s in result.headers["set-cookie"].lower() for s in ("max-age", "httponly", "samesite=strict"))
        assert sid not in {str(k) for k in routes.workflow.memory.entries}
        with transaction(store.path) as db:
            dump = "\n".join(db.iterdump())
            assert browser.cookies["jansathi_owner"] not in dump and DETAILS not in dump
            assert "src-documents" not in dump
        monkeypatch.setattr(routes, "workflow", Workflow(repository=SQLiteSessions(store.path)))
        resumed = browser.post(url + "/resume")
        assert resumed.status_code == 200
        body = resumed.json()
        assert body["preferred_language"] == "hi" and "सुधारना" in body["question"]
        assert "Class 11" in body["summary"] and "marksheet" in body["summary"] and "सुरक्षित" in body["summary"]
        assert body["knowledge_unavailable"] and "Fictional" not in resumed.text
        assert body["question"] and body["revision"] == 2
        msg = dict(message="Actually I scored 85 percent.", session_id=sid, language="en", revision=2)
        answer = browser.post(CHAT, json=msg)
        assert answer.headers["X-Session-Revision"] == "3"
        assert browser.post(CHAT, json=msg).status_code == 409
        assert browser.post(CHAT + "/reset", json={"session_id": sid, "revision": 3}).status_code == 204
        assert browser.post(CHAT, json={**msg, "revision": 3}).status_code == 409
        assert "85" in browser.post(url + "/resume").json()["summary"]
        assert browser.delete(url).status_code == browser.delete(url).status_code == 204
        assert browser.post(url + "/resume").status_code == 404
        assert browser.post(CHAT, json=msg).status_code == 404


def test_owner_scope_cookie_header_and_metadata():
    with TestClient(app) as a, TestClient(app) as b:
        sid = a.post(CHAT, json=dict(message=DETAILS, language="en")).json()["session_id"]
        url = URL + "/" + sid
        assert b.post(url + "/save", json={"consent": True}).status_code == 404
        assert a.post(url + "/save", json={"consent": True}).status_code == 200
        assert b.get(URL).json()["sessions"] == []
        assert b.post(url + "/resume").status_code == 404
        assert b.post(CHAT, json=dict(message="summary", language="en", session_id=sid, revision=1)).status_code == 404
        assert b.delete(url).status_code == 204
        assert a.post(url + "/resume", headers={"Authorization": "Session " + str(uuid4())}).status_code == 404
        listing = a.get(URL)
        assert listing.headers["cache-control"] == "no-store"
        assert listing.json()["sessions"][0].keys() == {
            "session_id", "preferred_language", "updated_at", "expires_at", "revision"}
        assert "150000" not in listing.text and "owner" not in listing.text
        assert a.post(URL + "/invalid/resume").status_code == 422
        assert a.post(url + "/resume", headers={"Authorization": "Session invalid"}).status_code == 403


def test_cross_origin_and_disabled(monkeypatch):
    with TestClient(app) as a:
        sid = a.post(CHAT, json=dict(message=DETAILS, language="en")).json()["session_id"]
        url = URL + "/" + sid
        bad = {"Origin": "https://untrusted.invalid"}
        assert a.post(url + "/save", headers=bad, json={"consent": True}).status_code == 403
        assert a.delete(url, headers=bad).status_code == 403
        assert a.post(url + "/resume", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
        assert a.post(CHAT + "/reset", headers=bad, json={"session_id": sid}).status_code == 403
        monkeypatch.setattr(config, "PERSISTENCE_ENABLED", False)
        assert a.post(url + "/save", json={"consent": True}).status_code == 503
        assert not a.get(URL).json()["enabled"]
        assert not routes.workflow.repository.path.exists()


def test_pending_restore_and_untrusted_derived_state(tmp_path):
    async def run():
        store = SQLiteSessions(tmp_path / "db", development=True)
        w = Workflow(development=True, repository=store)
        a = await w.run("one", DETAILS, service_id=A)
        b = await w.run("one", "enrolled", sid=a.session_id)
        sid = b.session_id
        await w.save_progress("one", sid, consent=True)
        with transaction(store.path, write=True) as db:
            db.execute("UPDATE readiness_snapshots SET numerator=denominator")
            db.execute("UPDATE requirement_assessments SET status='stale'")
            assert "FICTIONAL DEMONSTRATION" not in "\n".join(db.iterdump())
        w = Workflow(development=True, repository=SQLiteSessions(store.path, development=True))
        restored = await w.resume("one", sid)
        assert restored.question == b.pending_question and "0/5" in restored.summary
        with transaction(store.path) as db:
            assert not db.execute("SELECT 1 FROM requirement_assessments WHERE status='stale'").fetchone()
        t = await w.run("one", "yes", sid=sid, revision=restored.revision)
        assert t.document_checklist.readiness.document_readiness.numerator == 1
        with transaction(store.path) as db:
            assert db.execute("SELECT document_id FROM document_observations").fetchone()[0] == "doc-admission"
        other = Workflow(repository=SQLiteSessions(store.path))
        with pytest.raises(SavedUnavailable):
            await other.resume("one", sid)
        assert not other.repository.list_owned_sessions("one")
        assert not await other.delete_saved("one", sid)
        with pytest.raises(ValueError):
            Workflow(repository=store)
        assert await w.delete_saved("one", sid)
        with transaction(store.path) as db:
            for q in ("SELECT * FROM sessions", "SELECT * FROM requirement_assessments",
                      "SELECT * FROM readiness_snapshots", "SELECT * FROM document_observations",
                      "SELECT * FROM citizen_facts", "SELECT * FROM workflow_events"):
                assert not db.execute(q).fetchall()

    asyncio.run(run())


def test_pack_unavailable_preserves_observations_and_discards_derived(tmp_path, monkeypatch):
    async def run():
        store = SQLiteSessions(tmp_path / "demo", development=True)
        w = Workflow(development=True, repository=store)
        a = await w.run("a", "I have my marksheet.", service_id=A)
        await w.save_progress("a", a.session_id, consent=True)
        monkeypatch.setattr(config, "KNOWLEDGE_MODE", "approved")
        restored = await w.resume("a", a.session_id)
        assert restored.knowledge_unavailable and not restored.question
        assert store.load_saved_session("a", a.session_id).state.document_statuses["marksheet"] == "available"
        with transaction(store.path) as db:
            assert not db.execute("SELECT * FROM readiness_snapshots").fetchall()
            assert not db.execute("SELECT * FROM requirement_assessments").fetchall()
    asyncio.run(run())


@pytest.mark.parametrize("operation", ["delete", "reset", "competing_turn", "expire"])
def test_delayed_write_never_recreates_or_overwrites(tmp_path, operation):
    async def run():
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        store = SQLiteSessions(tmp_path / "delayed", clock=lambda: start)
        entered, release = asyncio.Event(), asyncio.Event()

        async def slow(message, language):
            entered.set()
            await release.wait()
            return await offline(message, language)

        w = Workflow(repository=store)
        first = await w.run("a", DETAILS)
        sid = first.session_id
        await w.save_progress("a", sid, consent=True)
        stale = asyncio.create_task(Workflow(slow, repository=store).run(
            "a", "Actually I scored 90 percent.", sid=sid, revision=1))
        await entered.wait()
        if operation == "delete":
            await w.delete_saved("a", sid)
        elif operation == "reset":
            await w.reset("a", sid, 1)
        elif operation == "competing_turn":
            await w.run("a", "Actually I scored 86 percent.", sid=sid, revision=1)
        else:
            start += timedelta(days=7)
        release.set()
        with pytest.raises((SavedUnavailable, RevisionConflict)):
            await stale
        if operation in {"delete", "expire"}:
            assert not store.list_owned_sessions("a")
        else:
            assert store.load_saved_session("a", sid).state.collected_facts["marks_percentage"] == (
                86 if operation == "competing_turn" else 78)
    asyncio.run(run())


@pytest.mark.parametrize("identifier", [
    "My income certificate number is 123456789012.", "Bank account no. 123456789012",
    "Aadhaar card 1234 5678 9012", "आय प्रमाण पत्र संख्या १२३४५६७८९०१२", "PAN ABCDE1234F",
])
def test_identifiers_never_become_persisted_income(identifier, tmp_path):
    async def run():
        store = SQLiteSessions(tmp_path / "private.db")
        w = Workflow(repository=store)
        first = await w.run("a", "I scored 78 percent.")
        await w.save_progress("a", first.session_id, consent=True)
        turn = await w.run("a", identifier, sid=first.session_id, revision=1)
        assert "extract" not in turn.nodes and "income_amount" not in turn.collected_facts
        with transaction(store.path) as db:
            dump = "\\n".join(db.iterdump())
            assert "123456789012" not in dump and "ABCDE1234F" not in dump and "१२३४" not in dump
    asyncio.run(run())


def test_same_label_different_proof_never_inherits_credit(tmp_path):
    from unittest.mock import patch
    from backend.knowledge import graph_builder
    from backend.knowledge.loader import load_knowledge_pack

    async def run():
        store = SQLiteSessions(tmp_path / "demo.db", development=True)
        w = Workflow(repository=store, development=True)
        first = await w.run("a", "I have a marksheet.", service_id=A)
        await w.save_progress("a", first.session_id, consent=True)
        pack = load_knowledge_pack("demo").pack
        pack.manifest.version = "1.0.2"
        for doc in pack.documents:
            if doc.document_id == "doc-marksheet":
                doc.document_id = "doc-different"
        for service in pack.services:
            service.document_ids = ["doc-different" if k == "doc-marksheet" else k for k in service.document_ids]
        pack.exceptions[1].affected_document_ids = ["doc-different"]
        with patch.object(graph_builder, "_cached", return_value=graph_builder.build_knowledge_graph(pack)):
            resumed = await w.resume("a", first.session_id)
            assert resumed.reassessed and "0/3" in resumed.summary
            assert not store.load_saved_session("a", first.session_id).state.document_statuses
    asyncio.run(run())
