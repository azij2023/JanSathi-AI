"""All tests are offline. Never create a network-capable client."""
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from uuid import UUID

import pytest

from backend import config
from backend.api import routes
from backend.intelligence import citizen, experiment, llm
from backend.tests.synthetic_provider import CASES, OPENING, CORRECTION, enabled, proposal, reply, simulate
from backend.tests.test_public_scholarships import public_api, send


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    monkeypatch.setattr(llm, "get_groq_client", lambda: pytest.fail("network forbidden"))


def post(client, text=OPENING, sid=None, **options):
    data = dict(message=text, session_id=sid, language="hinglish", synthetic_consent=True, local_only=False)
    return client.post("/api/v1/chat", json=data | options).raise_for_status().json()


def state(sid):
    return routes.workflow.memory.entries[UUID(sid)].state


@pytest.mark.parametrize("i", range(6))
def test_group(public_api, monkeypatch, i):
    client, _ = public_api
    calls = simulate(monkeypatch)
    initial = post(client, CASES["paragraphs"][i])
    sid = initial["session_id"]
    assert initial["processing_route"] == "simulated"
    assert not state(sid).collected_facts and not state(sid).document_statuses
    assert not client.get(f"/api/v1/sessions/{sid}/report?language=en").json()["citizen_information"]
    assert "11" in initial["response"] and not initial["public_scholarship"]
    post(client, "11", sid)
    assert not state(sid).collected_facts
    confirmed = post(client, "Haan, sahi hai", sid)
    assert confirmed["processing_route"] == "local_review"
    assert confirmed["expected_answer"]["field"] == "public_domicile"
    role, score, amount = CASES["expected"][i]
    t = state(sid)
    assert t.collected_facts == dict(beneficiary=role, education_level="Class 11",
        previous_exam_level="Class 10", marks_percentage=score, marks_context="previous",
        income_amount=amount, income_period="annual", income_owner="family")
    assert t.support_requested and t.document_statuses == {"income certificate":"missing"}
    assert not any((t.public_year, t.public_board, t.public_route, t.public_domicile))
    assert len(calls) == 1
    for text in ("West Bengal","2025-26","WBBSE"):
        post(client, text, sid)
    post(client, CORRECTION, sid)
    assert state(sid).collected_facts["income_amount"] == amount
    post(client, "yes", sid)
    assert state(sid).collected_facts["income_amount"] == 420000
    assert len(state(sid).correction_history) == 1
    assert len(calls) == 2


@pytest.mark.parametrize("answer", ["no", "cancel", "not sure", "नहीं"])
def test_dismiss(public_api, monkeypatch, answer):
    simulate(monkeypatch)
    client, _ = public_api
    sid = post(client)["session_id"]
    send(client, answer, sid)
    assert not state(sid).review and not state(sid).collected_facts and not state(sid).public_discovery


def test_period(public_api, monkeypatch):
    simulate(monkeypatch)
    client, _ = public_api
    sid = post(client, CASES["extra"][1])["session_id"]
    assert state(sid).pending_field == "income_period"
    post(client, "yes", sid)
    assert not state(sid).collected_facts
    post(client, "monthly", sid)
    post(client, "yes", sid)
    assert state(sid).collected_facts == dict(income_period="monthly", income_owner="family", income_amount=180000)


@pytest.mark.parametrize("damage", ["extra","missing","type","span","amount","score","misread","period","owner",
                                    "negated","doc","subject","hypothetical","class","wrong_student"])
def test_untrusted_result(public_api, monkeypatch, damage):
    simulate(monkeypatch)
    p = proposal()
    claims = p["claims"]
    if damage == "extra":
        p["approved"] = True
    elif damage == "missing":
        del p["ambiguity"]
    elif damage == "type":
        claims[4]["value"] = 180000
    elif damage == "span":
        claims[2]["span"] = "invented class"
    elif damage in ("negated","hypothetical"):
        claims[4]["operation"] = damage
    elif damage == "subject":
        claims[0]["subject"] = "other"
    else:
        i, value = dict(amount=(4,"420000"),score=(3,"111"),misread=(3,"88"),owner=(5,"personal"),period=(6,"monthly"),
                        doc=(8,"available"), **{"class":(1,"12"), "wrong_student":(0,"daughter")})[damage]
        claims[i]["value"] = value

    async def malicious(args):
        return reply(p)

    monkeypatch.setattr(citizen, "_send", malicious)
    result = post(public_api[0])
    assert result["processing_route"] == "local_fallback"
    t = state(result["session_id"])
    assert not t.review and not t.collected_facts and not t.document_statuses


@pytest.mark.parametrize("flag,value", [("APP_ENV","production"),("CITIZEN_SERVICE_MODE","competition"),
    ("GROQ_API_KEY",None),("GROQ_FREE_VERIFIED",False),("GROQ_FREE_RPM",1),("GROQ_FREE_TPM",3000),
    ("GROQ_MODEL","other"),("CITIZEN_INTELLIGENCE_MODE","local")])
def test_closed(monkeypatch,tmp_path,flag,value):
    enabled(monkeypatch,tmp_path/"ledger")
    monkeypatch.setattr(config,flag,value)
    with pytest.raises(experiment.Blocked):
        experiment.reserve()


def test_no_bypass(public_api, monkeypatch, tmp_path):
    client, _ = public_api
    enabled(monkeypatch,tmp_path/"ledger")
    monkeypatch.setattr(routes,"_pilot_owner",lambda owner: True)
    monkeypatch.setattr(routes, "generate_reply", lambda m,l: llm.generate_reply(m,l))
    for kwargs in (dict(local_only=True),dict(synthetic_consent=False)):
        assert post(client, **kwargs)["processing_route"] != "groq_hybrid"
    for text in ("Unapproved private draft","my account number is 123456789",CASES["extra"][10]):
        assert post(client,text)["processing_route"] != "groq_hybrid"
    assert client.post("/api/v1/chat",json=dict(message=OPENING,language="en",approved=True)).status_code == 422
    assert experiment.reserve(False) == 30


def test_atomic_cap(tmp_path,monkeypatch):
    enabled(monkeypatch,tmp_path/"ledger")
    now = [1000]
    monkeypatch.setattr(experiment,"time",SimpleNamespace(time=lambda:now[0]))

    def attempt(_):
        try:
            return experiment.reserve()
        except experiment.Blocked:
            return None

    assert experiment.reserve(False) == 30
    with ThreadPoolExecutor(6) as pool:
        assert list(pool.map(attempt,range(12))).count(1) == 1
    assert attempt(None) is None
    for i in range(1,31):
        if i > 1:
            assert experiment.reserve() == i
        experiment.finish(i,"ok",1,(10,10,1))
        assert attempt(None) is None
        now[0] += 62
    assert attempt(None) is None and not experiment.status()["enabled"]


@pytest.mark.parametrize("fault", [401,429,500,"timeout","refusal","tier","malformed"])
def test_account_before_attempt(public_api, monkeypatch,tmp_path,fault):
    enabled(monkeypatch,tmp_path/"ledger")
    monkeypatch.setattr(routes,"_pilot_owner",lambda owner: True)
    calls = []

    async def broken(args):
        calls.append(1)
        assert str(args).find("session_id") == -1
        if isinstance(fault,int):
            exc = RuntimeError()
            exc.status_code = fault
            raise exc
        if fault == "timeout":
            raise TimeoutError()
        res = reply(proposal())
        if fault == "refusal":
            res.choices[0].finish_reason = "length"
        if fault == "tier":
            res.service_tier = "flex"
        if fault == "malformed":
            res.choices[0].message.content = "{"
        return res

    monkeypatch.setattr(citizen,"_send",broken)
    result = post(public_api[0])
    assert result["processing_route"] == "local_fallback"
    assert not state(result["session_id"]).collected_facts
    assert len(calls) == 1
    with pytest.raises(experiment.Blocked):
        experiment.reserve()
    assert experiment.status()["enabled"] == (fault not in (401,429,"tier"))


def test_replacement_with_misclassified_intent_needs_confirmation(public_api, monkeypatch):
    client, _ = public_api
    simulate(monkeypatch)
    sid = post(client)["session_id"]
    for text in ("11", "Haan, sahi hai", "West Bengal", "2025-26", "WBBSE"):
        post(client, text, sid)
    original = dict(state(sid).collected_facts)
    assert original["income_amount"] == 180000

    async def misclassified(args):
        candidate = proposal(CORRECTION)
        candidate["intents"] = ["discover"]
        for claim in candidate["claims"]:
            claim.update(operation="report", span=CORRECTION)
        return reply(candidate)

    monkeypatch.setattr(citizen, "_send", misclassified)
    assert post(client, CORRECTION, sid)["expected_answer"]["field"] == "semantic_review"
    assert state(sid).collected_facts == original
    post(client, "Haan, sahi hai", sid)
    assert state(sid).collected_facts == dict(original, income_amount=420000)
    assert state(sid).document_statuses == {"income certificate": "missing"}
    assert len(state(sid).correction_history) == 1


def test_current_turn_numeric_grounding_only():
    import json
    probe = SimpleNamespace(current_message=OPENING, pending_field="", confirmed_facts=set())
    body = json.loads(citizen.parameters(probe)["messages"][1]["content"])
    assert body["numeric_readings"] == [
        ["athattar pratishat", 78, "percent"], ["ek lakh assi hazar rupaye", 180000, "rupees"]]
    probe.current_message = CORRECTION
    assert "180000" not in citizen.parameters(probe)["messages"][1]["content"]


def test_contract():
    schema = citizen.Meaning.model_json_schema()
    for obj in [schema, *schema["$defs"].values()]:
        assert set(obj["required"]) == set(obj["properties"])
        assert obj["additionalProperties"] is False
    for text in experiment.ALLOWED:
        t = SimpleNamespace(current_message=text,pending_field="",confirmed_facts=set())
        args = citizen.parameters(t)
        assert args["response_format"]["json_schema"]["strict"]
        assert args["model"] == experiment.MODEL


def test_replay_stale_and_discard(public_api, monkeypatch):
    calls = simulate(monkeypatch)
    client, _ = public_api
    result = post(client)
    sid = result["session_id"]
    q = result["expected_answer"]
    data = dict(selection={"question_id":q["question_id"],"value":"confirm_details"},
                session_id=sid, message="yes", language="en", synthetic_consent=True)
    post(client, "11", sid, language="hi")
    assert client.post("/api/v1/chat", json=data).status_code == 409
    assert state(sid).review and not state(sid).collected_facts
    post(client, "cancel", sid)
    assert not state(sid).review and len(calls) == 1


def test_no_key_no_charge(public_api, monkeypatch):
    client, _ = public_api
    monkeypatch.setattr(config, "CITIZEN_INTELLIGENCE_MODE", "groq_hybrid")
    assert not client.get("/api/v1/citizen-intelligence").json()["enabled"]
    response = post(client)
    assert response["processing_reason"] == "disabled" and response["is_mock"]


def test_already_different_person(public_api, monkeypatch):
    client, _ = public_api
    simulate(monkeypatch)
    sid = post(client, CASES["paragraphs"][4])["session_id"]
    post(client, "yes", sid)
    before = state(sid).model_copy(deep=True)
    assert post(client, OPENING, sid)["processing_reason"] == "unsupported_evidence"
    assert state(sid).collected_facts == before.collected_facts
    assert state(sid).document_statuses == before.document_statuses


def test_reservation_survives_restart(tmp_path, monkeypatch):
    enabled(monkeypatch, tmp_path/"ledger")
    assert experiment.reserve() == 1
    assert not experiment.status()["enabled"]
    enabled(monkeypatch, tmp_path/"ledger")
    assert not experiment.status()["enabled"]
    experiment.finish(1, "ok", 3, (10, 20, 3))
    monkeypatch.setattr(config, "GROQ_API_KEY", "changed")
    assert not experiment.status()["enabled"]


def test_no_external_context_values(public_api,monkeypatch):
    client,_ = public_api
    simulate(monkeypatch)
    sid = post(client)["session_id"]
    post(client, "yes", sid)
    t = state(sid)
    probe = SimpleNamespace(current_message=CORRECTION, pending_field=t.pending_field,
                            confirmed_facts=t.confirmed_facts)
    body = citizen.parameters(probe)["messages"][1]["content"]
    assert sid not in body and "180000" not in body and OPENING not in body


def test_supervised_window_binding(public_api, monkeypatch, tmp_path):
    from hashlib import sha256
    from uuid import uuid4

    client, _ = public_api
    enabled(monkeypatch, tmp_path/"ledger")
    owner = str(uuid4())
    monkeypatch.setenv("JANSATHI_PILOT_OWNER_SHA256", sha256(owner.encode()).hexdigest())
    status = "/api/v1/citizen-intelligence"
    payload = dict(message=OPENING, language="en", synthetic_consent=True, local_only=False)
    assert not client.get(status).json()["enabled"]
    assert client.post("/api/v1/chat", json=payload).status_code == 403
    client.cookies.set("jansathi_owner", owner)
    data = client.get(status).json()
    assert data["enabled"] and data["remaining"] == 30 and data["example"] == OPENING
    assert client.post("/api/v1/chat", json=payload | {"local_only": True}).is_success
    assert experiment.reserve(False) == 30


@pytest.mark.parametrize("index,field,span", [(2, "support", "school costs"),
                                               (4, "income_certificate", "missing")])
def test_transfer_recovers_unique_connected_evidence(public_api, monkeypatch, index, field, span):
    simulate(monkeypatch)
    text = CASES["paragraphs"][index]
    candidate = proposal(text)
    next(c for c in candidate["claims"] if c["field"] == field)["span"] = span

    async def incomplete(args):
        return reply(candidate)

    monkeypatch.setattr(citizen, "_send", incomplete)
    result = post(public_api[0], text)
    assert result["expected_answer"]["field"] == "semantic_review"
    current = state(result["session_id"])
    assert current.review and current.review.proof == "missing" and current.review.support
    assert not current.collected_facts and not current.document_statuses
