"""Offline operator review and transport isolation."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from uuid import uuid4
import json
from pathlib import Path
import pytest
from backend.intelligence import citizen, experiment, voice_pilot as pilot, llm
from backend.tests.test_public_scholarships import public_api
from backend.tests.synthetic_provider import enabled, proposal, reply, OPENING

URL = "/api/v1/voice-approval"
CHAT = "/api/v1/chat"
cases = json.loads(Path("evaluation/step19_10/cases.json").read_text(encoding="utf8"))


@pytest.fixture
def owner(public_api, monkeypatch, tmp_path):
    client, _ = public_api
    enabled(monkeypatch, tmp_path/"ledger")
    token = str(uuid4())
    monkeypatch.setenv("JANSATHI_PILOT_OWNER_SHA256", sha256(token.encode()).hexdigest())
    monkeypatch.setenv("JANSATHI_VOICE_PILOT", "reviewed")
    monkeypatch.setattr(llm, "get_groq_client", lambda: pytest.fail("no transport"))
    calls = []

    async def fake(args):
        calls.append(args)
        return reply(proposal())

    monkeypatch.setattr(citizen, "_send", fake)
    client.cookies.set("jansathi_owner", token)
    return client, calls


def ticket(c, text=OPENING):
    return c.post(URL, json=dict(message=text, synthetic_only=True, language="hinglish")).raise_for_status().json()["approval"]


def payload(token):
    return dict(approval=token, message=OPENING, language="hinglish", synthetic_consent=True)


@pytest.mark.parametrize("mod", [dict(message=OPENING+" "), dict(language="hi"), dict(revision=1),
                                 dict(session_id=str(uuid4())), dict(local_only=True), dict(synthetic_consent=False)])
def test_exact_review(owner, mod):
    client, calls = owner
    original = payload(ticket(client))
    assert client.post(CHAT, json=original | mod).status_code == 409
    assert client.post(CHAT, json=original).status_code == 409
    assert not calls


def test_parallel_and_confirmation(owner):
    c, calls = owner
    data = payload(ticket(c))
    with ThreadPoolExecutor(2) as executor:
        responses = list(executor.map(lambda _: c.post(CHAT, json=data), range(2)))
    assert sorted(r.status_code for r in responses) == [200,409]
    result = next(r.json() for r in responses if r.is_success)
    assert result["expected_answer"]["field"] == "semantic_review"
    assert len(calls) == 1 and experiment.remaining_wait() > 0
    r = c.post(CHAT, json=dict(message="हाँ, सही है!", language="hi", local_only=True,
                              session_id=result["session_id"])).json()
    assert r["expected_answer"]["field"] == "public_domicile" and len(calls) == 1


@pytest.mark.parametrize("action", ["delete", "reset", "expired", "other", "mode", "absent"])
def test_revocation(owner, monkeypatch, action):
    c, calls = owner
    data = payload(ticket(c))
    if action == "delete":
        c.delete(URL).raise_for_status()
    elif action == "reset":
        c.post(CHAT+"/reset", json={}).raise_for_status()
    elif action == "expired":
        monkeypatch.setattr(pilot, "time", type("Clock", (), {"monotonic": lambda: float("inf")}))
    elif action == "other":
        c.cookies.clear()
    elif action == "mode":
        monkeypatch.delenv("JANSATHI_VOICE_PILOT")
    else:
        del data["approval"]
    assert c.post(CHAT, json=data).status_code in (403,409)
    assert not calls


@pytest.mark.parametrize("text", ["My son Rahul needs school help", "My income is 9988776655",
    "income account 123456", "school user@example.org", "مرحبا school", "school 12 34 56", "school address Main Road"])
def test_private(owner, text):
    c, calls = owner
    assert c.post(URL, json=dict(message=text, synthetic_only=True, language="en")).status_code == 422
    assert not calls


def test_new_drafts():
    for text in cases["live"] + [OPENING, cases["correction"]]:
        assert pilot.screened(text)
        citizen.parameters(type("Draft", (), dict(current_message=text, pending_field="", confirmed_facts=set())))


def test_reviewed_output_still_costs_one_attempt(owner, monkeypatch):
    from backend import config
    monkeypatch.setattr(config, "GROQ_FREE_RPM", 10)
    assert experiment.capacity() == 19
    ticket_id = experiment.reserve()
    experiment.finish(ticket_id, "configuration", 123, (None, None, None))
    assert not experiment.status()["enabled"]
    with experiment.connect() as db:
        db.execute("INSERT INTO output_reviews SELECT id, started, 400, 'json_validate_failed', ? FROM attempts",
                   (sha256(b"test receipt").hexdigest(),))
    assert experiment.reserve(False) == 18
    with pytest.raises(experiment.Blocked, match="cooldown"):
        experiment.reserve()
    with experiment.connect() as db:
        assert db.execute("SELECT result FROM attempts").fetchall() == [("configuration",)]
    monkeypatch.setattr(config, "GROQ_API_KEY", "different")
    assert not experiment.status()["enabled"]


@pytest.mark.parametrize("code,reason", [("json_validate_failed", "invalid"), ("invalid_request_error", "configuration")])
def test_actual_sdk_error_body(owner, monkeypatch, code, reason):
    c, _ = owner

    async def failure(args):
        from groq import BadRequestError
        import httpx
        response = httpx.Response(400, request=httpx.Request("POST", "https://example.invalid"))
        raise BadRequestError("schema", response=response, body={"error": {"code": code}})

    monkeypatch.setattr(citizen, "_send", failure)
    result = c.post(CHAT, json=payload(ticket(c))).raise_for_status().json()
    assert result["processing_reason"] == reason
    assert experiment.status()["enabled"] == (reason == "invalid")


def test_reject_ambiguous_clause():
    from backend.workflow.hybrid import grounded_span
    from types import SimpleNamespace
    item = SimpleNamespace(field="income_certificate", value="missing", span="missing")
    for text in ["Is income certificate missing?", "income certificate missing nahi",
                 "income certificate missing if expired"]:
        with pytest.raises(ValueError):
            grounded_span(text, item)
