from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend import config
from backend.api import routes
from backend.main import app
from backend.reports import service
from backend.workflow.service import Workflow


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(config, "GROQ_API_KEY", None)
    monkeypatch.setattr(config, "PERSISTENCE_ENABLED", True)
    monkeypatch.setattr(routes, "workflow", Workflow(repository=routes.workflow.repository))
    return TestClient(app)


def start(client):
    response = client.post("/api/v1/chat", json={"message": "I have a marksheet.", "language": "en"})
    assert response.status_code == 200
    return "/api/v1/sessions/" + response.json()["session_id"]


def test_active_report_is_private_read_only_and_multilingual(client):
    url = start(client)
    report = client.get(url + "/report?language=hi")
    assert report.status_code == 200 and report.headers["cache-control"] == "private, no-store"
    assert report.json()["metadata"]["preferred_language"] == "hi"
    assert report.json()["observations"][0]["citizen_reported_status"] == "available"
    assert "अंकपत्र" in report.text and not report.json()["metadata"]["fictional"]
    assert not routes.workflow.repository.path.exists()
    assert url.split("/")[-1] not in report.text and client.cookies["jansathi_owner"] not in report.text
    assert TestClient(app).get(url + "/report").status_code == 404
    assert client.get(url + "/report", headers={"Origin": "https://foreign.invalid"}).status_code == 403
    assert client.get(url + "/report?language=fr").status_code == 422
    assert client.post("/api/v1/chat/reset", json={"session_id": url.split("/")[-1]}).status_code == 204
    assert client.get(url + "/report").status_code == 404


def test_unknown_invalid_expired_temporary_and_demo_block(client, monkeypatch):
    assert client.get("/api/v1/sessions/bad/report").status_code == 422
    assert client.get(f"/api/v1/sessions/{uuid4()}/report").status_code == 404
    assert not routes.workflow.memory.entries
    url = start(client) + "/report"
    monkeypatch.setattr(routes.workflow, "development", True)
    assert client.get(url).status_code == 404
    monkeypatch.setattr(routes.workflow, "development", False)
    routes.workflow.memory.timeout = 0
    assert client.get(url).status_code == 404


def test_saved_restarted_resumed_deleted(client, monkeypatch):
    url = start(client)
    info = client.post(url + "/save", json={"consent": True}).json()
    monkeypatch.setattr(routes, "workflow", Workflow(repository=routes.workflow.repository))
    assert TestClient(app).get(url + "/report").status_code == 404
    original = client.get(url + "/report").json()
    assert original["metadata"]["source_session_revision"] == info["revision"] == 1
    assert not routes.workflow.memory.entries
    resumed = client.post(url + "/resume").json()
    result = client.get(url + "/report").json()
    assert result["metadata"]["source_session_revision"] == resumed["revision"] == 2
    assert result["observations"] == original["observations"]
    assert client.delete(url).status_code == 204
    assert client.get(url + "/report").status_code == 404


def test_saved_expiry(client):
    store = routes.workflow.repository
    now = datetime.now(timezone.utc)
    store.clock = lambda: now
    url = start(client)
    assert client.post(url + "/save", json={"consent": True}).status_code == 200
    store.clock = lambda: now + timedelta(days=store.days)
    assert client.get(url + "/report").status_code == 404


@pytest.mark.parametrize("saved", [True, False])
def test_change_during_render_rejects_result(client, monkeypatch, saved):
    url = start(client)
    owner = sha256(client.cookies["jansathi_owner"].encode()).hexdigest()
    if saved:
        assert client.post(url + "/save", json={"consent": True}).status_code == 200
    original = service.build_case_file

    def race(state, *args, **kwargs):
        result = original(state, *args, **kwargs)
        if saved:
            routes.workflow.repository.update_session(owner, state, 1)
        else:
            routes.workflow.memory.reset(owner, state.session_id)
        return result

    monkeypatch.setattr(service, "build_case_file", race)
    assert client.get(url + "/report").status_code == (409 if saved else 404)


def test_public_session_with_unexpected_demo_binding_is_rejected(client):
    url = start(client) + "/report"
    state = next(iter(routes.workflow.memory.entries.values())).state
    state.knowledge_mode = "demo"
    state.selected_service_id = "demo-student-support-a"
    response = client.get(url)
    assert response.status_code == 404 and "demo-student" not in response.text
