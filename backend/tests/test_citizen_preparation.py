"""Citizen preparation, isolated storage and mocked classifier provenance."""
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from backend import config
from backend.api import demo, routes
from backend.database.session_repository import SQLiteSessions
from backend.intelligence import llm
from backend.intelligence.schemas import ProviderSemanticReply
from backend.main import app
from backend.workflow import nodes
from backend.workflow.service import Workflow

TEXT="Mera beta gyarahvin kaksha mein padhta hai mere parivaar ke saalana aay dedh lakh rupaye hai mere bete ko dasvin mein athattar pratishat ank mile hain mujhe uski padhai ke liye aarthik sahayata chahiye"
CHAT="/api/v1/chat"
BASE="/api/v1/sessions/"
FIELDS={"beneficiary":"son","income_amount":150000,"income_period":"annual","income_owner":"family",
        "marks_percentage":78,"previous_exam_level":"Class 10","education_level":"Class 11",
        "support_requested":"Education expenses"}


@pytest.fixture
def api(tmp_path,monkeypatch):
    monkeypatch.setattr(config,"GROQ_API_KEY",None)
    monkeypatch.setattr(config,"PERSISTENCE_ENABLED",True)
    monkeypatch.setattr(config,"KNOWLEDGE_MODE","demo")
    monkeypatch.setattr(config,"KNOWLEDGE_PACK_PATH",None)
    monkeypatch.setattr(config,"APP_ENV","development")
    monkeypatch.setattr(config,"DEMO_JOURNEY_ENABLED",True)
    monkeypatch.setattr(routes,"workflow",Workflow(routes._generate,repository=SQLiteSessions(tmp_path/"e.db")))
    monkeypatch.setattr(demo,"workflow",Workflow(development=True,interactive=True))
    with TestClient(app,base_url="http://127.0.0.1:8000",client=("127.0.0.1",40780)) as client:
        yield client


def send(client,msg=TEXT,lang="hinglish",**kwargs):
    r=client.post(CHAT,json=dict(message=msg,language=lang,**kwargs))
    assert r.status_code==200,r.status_code
    return r.json()


def report(client,sid):
    r=client.get(BASE+sid+"/report?language=en")
    assert r.status_code==200
    data=r.json()
    assert not any(data[k] for k in ["evidence","requirements","readiness","checklist","mock_application"])
    assert not data["metadata"]["fictional"] and "Pathway" not in r.text
    return {f["field"]:f for f in data["citizen_information"]}


@pytest.mark.parametrize("lang",["hi","en","hinglish"])
def test_eight_fields_without_catalog(api,lang,monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Unnecessary service access")
    for key in ("_shared","retrieve_evidence","evaluate_service_requirements"):
        monkeypatch.setattr(nodes,key,forbidden)
    result=send(api,lang=lang)
    assert result["processing_route"]=="deterministic"
    assert all(v in result["response"] for v in ["11","10","78%","₹1,50,000"])
    assert result["expected_answer"]["field"]=="details"
    facts=report(api,result["session_id"])
    assert {k:f["value"] for k,f in facts.items()}==FIELDS
    assert all(f["pending"] for f in facts.values())


@pytest.mark.parametrize("msg",["Ji haan","Haan","Bilkul","Correct","Yes, correct","जी हाँ"])
def test_confirm_all(api,msg):
    sid=send(api)["session_id"]
    send(api,msg,session_id=sid)
    assert {v["status"] for v in report(api,sid).values()}=={"confirmed"}


@pytest.mark.parametrize("msg",["Nahi","Pata nahi","Galat hai","Change it",
    "Stoodent olaredi enarold hai","Stoodent an hain. Stoodent olaredi inad hain"])
def test_message_does_not_silently_confirm(api,msg):
    sid=send(api)["session_id"]
    answer=send(api,msg,session_id=sid)
    assert answer["expected_answer"]["options"]
    facts=report(api,sid)
    assert {k:v["value"] for k,v in facts.items()}==FIELDS
    assert all(v["status"]!="confirmed" for v in facts.values())


@pytest.mark.parametrize("field",["mode","development","interactive","service_id","knowledge_mode","knowledge_pack_path"])
def test_reject_client_scope(api,field):
    assert api.post(CHAT,json={"message":TEXT,"language":"en",field:"demo"}).status_code==422


def test_public_demo_and_owner_isolation(api):
    sid=send(api)["session_id"]
    ref=api.post(demo.BASE+"/start").json()
    # Public API supports caller-generated UUIDs. Even an identical UUID must have independent state.
    other_id=ref["session_id"]
    assert api.get(BASE+other_id+"/report").status_code==404
    assert api.post(demo.BASE+"/chat",json={**ref,"message":"My son studies in Class 11.","language":"en"}).status_code==200
    send(api,"My daughter is in Class 8.",session_id=other_id)
    citizen=report(api,other_id)
    assert citizen["beneficiary"]["value"]=="daughter"
    fictional=api.post(demo.BASE+"/report",json={**ref,"language":"en"}).json()
    assert next(f["value"] for f in fictional["citizen_information"] if f["field"]=="beneficiary")=="son"
    assert api.post(demo.BASE+"/chat",json={**ref,"session_id":sid,"message":"Hello","language":"en"}).status_code in (404,409)
    with TestClient(app) as other:
        assert other.get(BASE+sid+"/report").status_code==404
    assert len(report(api,sid))==8


def test_selection_revision_and_correction(api):
    initial=send(api)
    sid=initial["session_id"]
    url=BASE+sid
    assert api.post(url+"/save",json={"consent":False}).status_code==422
    saved=api.post(url+"/save",json={"consent":True}).json()
    def click(q):
        return api.post(CHAT,json=dict(message="income is zero",language="en",session_id=sid,revision=1,
            selection=dict(question_id=q["question_id"],value="confirm_details")))
    assert click(initial["expected_answer"]).status_code==409
    assert click(saved["expected_answer"]).status_code==200
    assert click(saved["expected_answer"]).status_code==409
    send(api,"Actually our annual family income is ₹4,20,000.",session_id=sid,revision=2)
    send(api,"Yes",session_id=sid,revision=3)
    resumed=api.post(url+"/resume").json()
    assert "1,50,000" not in resumed["summary"]
    facts=report(api,sid)
    assert {k:f["value"] for k,f in facts.items()}==dict(FIELDS,income_amount=420000)
    assert facts["income_amount"]["corrected"] and facts["income_amount"]["status"]=="confirmed"


@pytest.mark.parametrize("local,failure,route",[(True,False,"deterministic"),(False,True,"deterministic_fallback"),
                                                (False,False,"groq_semantic_intent")])
def test_mocked_provider_routing(api,monkeypatch,local,failure,route):
    infer=AsyncMock(return_value=(ProviderSemanticReply(intent="service_inquiry"),1,None))
    if failure:
        infer.side_effect=llm.LLMServiceError("timeout")
    monkeypatch.setattr(llm,"_infer_semantics",infer)
    monkeypatch.setattr(llm,"has_groq_credentials",lambda: True)
    result=send(api,"Tell me about this.","en",local_only=local)
    assert result["processing_route"]==route
    assert infer.await_count==int(not local)


def test_unexplained_amount(api):
    sid=send(api,"My daughter studies in Class 9.")["session_id"]
    send(api,"150000",session_id=sid)
    assert "income_amount" not in report(api,sid)


@pytest.mark.parametrize("damage,value",[
    ("Stoodent olaredi enarold hai","yes"),
    ("Stoodent an hain. Stoodent olaredi inad hain","enrolled"),
])
def test_optional_school_status_recovery(api,damage,value):
    result=send(api)
    sid=result["session_id"]
    def choose(current,key):
        q=current["expected_answer"]
        assert key in {o["value"] for o in q["options"]}
        return send(api,"button",session_id=sid,selection=dict(question_id=q["question_id"],value=key))
    question=choose(choose(result,"edit"),"study_status")
    assert question["expected_answer"]["field"]=="student_status"
    check=send(api,damage,session_id=sid)
    assert "student_status" not in report(api,sid)
    choose(check,value)
    assert report(api,sid)["student_status"]["value"]=="enrolled"


def test_dashboard_only_exposes_aggregates(api,monkeypatch):
    monkeypatch.setattr(config,"EVALUATION_ENABLED",True)
    endpoint="/api/v1/evaluation/parity"
    r=api.get(endpoint)
    assert r.status_code==200
    assert r.json()["results"]["citizen"]["service_data"]==0
    assert not any(k in r.text for k in ("session_id","question_id","reply",TEXT))
    monkeypatch.setattr(config,"APP_ENV","production")
    assert api.get(endpoint).status_code==404
