import pytest
from backend.tests.test_safe_public import case, public_api, send


@pytest.mark.parametrize("message", [
    "Can my wife apply for this scholarship?", "Mere dost ke bete ko scholarship chahiye",
    "It is for my two kids", "Would my partner qualify?", "Is it possible to apply in 2026-2027?",
    "What's the last date for 2026–27?", "When is the 2028 / 29 deadline?",
    "Can I apply during 2027—2030?", "Will it open in 2029 - 2030?",
])
def test_pause_across_outputs(public_api, message):
    client, _ = public_api
    sid = case(client)
    path = f"/api/v1/sessions/{sid}"
    reply = send(client, message, sid).json()
    field = reply["expected_answer"]["field"]
    assert field in ("public_person", "public_inquiry")
    assert not reply["public_scholarship"]
    assert client.post(path+"/save", json={"consent": True}).is_success
    resumed = client.post(path+"/resume").json()
    report = client.get(path+"/report").json()
    assert not report["citizen_information"] and not report["public_scholarship"]
    assert not resumed["public_scholarship"] and resumed["expected_answer"]["field"] == field
    for text in (reply["response"], resumed["summary"], report["spoken_summary"]):
        assert "78%" not in text and "2025-26" not in text
    msg = "same student" if field == "public_person" else "return to original year"
    again = send(client, msg, sid, resumed["revision"]).json()
    assert "78%" in str(again["public_scholarship"]["conditions"])


@pytest.mark.parametrize("message", [
    "My daughter is helping my son fill in his form",
    'The example says "Can my wife apply?" but I mean my son',
    "Not for my wife, I mean my son", "My income certificate expires on 2029-03-01",
])
def test_preserve_profile(public_api, message):
    client, _ = public_api
    data = send(client, message, case(client)).json()
    assert "78%" in str(data["public_scholarship"]["conditions"])


def test_full_cycle_change(public_api):
    client, _ = public_api
    sid = case(client)
    assert not send(client, "2027/2028", sid).json()["public_scholarship"]["conditions"]
    assert send(client, "2025 - 2026", sid).json()["public_scholarship"]["conditions"]
