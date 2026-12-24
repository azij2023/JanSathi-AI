import pytest
from backend.tests.test_safe_public import case, public_api, send


@pytest.mark.parametrize("text", ["Actually my marks were 81 percent", "असल में मेरे अंक 81 प्रतिशत थे",
                                  "Asal mein mere ank 81 pratishat the"])
def test_owner_before_update(public_api, text):
    client, _ = public_api
    sid = case(client)
    path = f"/api/v1/sessions/{sid}"
    first = send(client, text, sid).json()
    assert first["expected_answer"]["field"] == "public_marks"
    assert not first["public_scholarship"]
    report = client.get(path+"/report").json()
    assert not report["citizen_information"] and "%" not in report["spoken_summary"]
    assert client.post(path+"/save",json={"consent": True}).is_success
    resume = client.post(path+"/resume").json()
    assert "81" not in resume["summary"]
    r = send(client,"दूसरे विकल्प बताएं",sid,resume["revision"],"hi").json()
    assert "पोर्टल" in r["response"] and not r["public_scholarship"]
    updated = send(client,"I meant my son",sid,r["expected_answer"]["revision"],"en").json()
    assert updated["public_scholarship"]["conditions"][0]["value"] == 81
    assert "Class 10" in str(client.get(path+"/report?language=en").json()["citizen_information"])


def test_cancel_and_return_to_document(public_api):
    client, _ = public_api
    sid = case(client)
    send(client,"income cert...",sid)
    send(client,"Actually my marks were 83%",sid)
    cancel = send(client,"cancel",sid).json()
    assert cancel["expected_answer"]["field"] == "public_document"
    assert cancel["public_scholarship"]["conditions"][0]["value"] == 78


def test_skip_and_revisit(public_api):
    client, _ = public_api
    sid = case(client)
    for t in ["skip","दूसरे विकल्प बताएं","My cousin wants a scholarship","same student"]:
        result = send(client,t,sid,language="hi").json()
        if "विकल्प" in t:
            assert "स्कूल" in result["response"] and "पोर्टल" in result["response"]
    assert result["expected_answer"]["field"] == "public_institution"
    assert send(client,"revisit the application route",sid).json()["expected_answer"]["field"]=="public_route"


@pytest.mark.parametrize("role,exam,turns", [
    ("self", True, ["Actually my marks were 81 percent"]),
    ("daughter", True, ["Her Class 10 marks were 81%, not 64%"]),
    ("daughter", True, ["Meri beti ke dasvin ke ank 81 pratishat the"]),
    ("son", False, ["Actually my marks were 81%", "I meant my son", "Class 10"]),
])
def test_raw_record(role, exam, turns):
    from uuid import uuid4
    from backend.workflow.state import Turn
    from backend.workflow.marks_revision import handle

    facts = dict(beneficiary=role, education_level="Class 12", marks_percentage=64)
    if exam:
        facts.update(previous_exam_level="Class 10", marks_context="previous")
    t = Turn(current_message=turns[0], session_id=uuid4(), turn_id=3, collected_facts=facts,
             fact_provenance=dict.fromkeys(facts, 1), confirmed_facts=set(facts))
    for i, message in enumerate(turns):
        t.current_message = message
        result = handle(t, message.casefold())
        if i < len(turns)-1:
            assert result == "clarify"
            assert t.collected_facts == facts and t.fact_provenance == dict.fromkeys(facts, 1)
            assert t.confirmed_facts == set(facts)
    assert result == "updated" and t.collected_facts["marks_percentage"] == 81
    assert t.collected_facts["previous_exam_level"] == "Class 10"
    assert t.collected_facts["education_level"] == "Class 12"
    assert handle(t, "current applicant") is None
    assert len(t.correction_history) == 1 and t.proposed_marks is None


@pytest.mark.parametrize("reply", ["My second son scored 81%", "Those are my marks, not my son's"])
def test_other_owner(public_api, reply):
    client, _ = public_api
    sid = case(client)
    send(client, "Actually my marks were 81%", sid)
    assert send(client, reply, sid).json()["expected_answer"]["field"] == "public_person"
    assert send(client, "same student", sid).json()["public_scholarship"]["conditions"][0]["value"] == 78


def test_interrupt_and_skip(public_api):
    client, _ = public_api
    sid = case(client)
    for msg in ["Unknown", "skip", "Actually my marks were 81%", "Last date?",
                "doosre vikalp batayein", "Income certificate ka alternative?", "cancel"]:
        response = send(client, msg, sid, language="en").json()
        if "alternative" in msg:
            assert "substitute" in response["response"] and not response["public_scholarship"]
    assert response["public_scholarship"]["conditions"][0]["value"] == 78
    assert response["expected_answer"] is None
    assert send(client, "revisit route", sid).json()["expected_answer"]["field"] == "public_route"


def test_owner_question_is_not_confirmation(public_api):
    client, _ = public_api
    sid = case(client)
    for msg in ("Actually I got 84%", "Can my son apply", "My son had 90% attendance"):
        pending = send(client, msg, sid).json()
        assert not pending["public_scholarship"]
        assert pending["expected_answer"]["field"] == "public_marks"
    assert send(client, "cancel", sid).json()["public_scholarship"]["conditions"][0]["value"] == 78
