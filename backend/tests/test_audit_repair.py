"""Regression tests for the known citizen audit. No holdout data."""
from datetime import date
import pytest
from backend.tests.test_safe_public import case, public_api, send
from backend.workflow import public_context as context


@pytest.mark.parametrize("relationship", [
    "niece", "cousin", "twins", "second son", "nephew", "grandchild", "foster child", "godchild",
])
def test_other_student(public_api, relationship):
    client, _ = public_api
    sid = case(client)
    data = send(client, f"Can my {relationship} get help too?", sid).json()
    assert not data["public_scholarship"]
    path = f"/api/v1/sessions/{sid}"
    report = client.get(path+"/report").json()
    assert not report["citizen_information"] and "78%" not in report["spoken_summary"]
    assert client.post(path+"/save", json={"consent": True}).is_success
    restored = client.post(path+"/resume").json()
    assert "78%" not in restored["summary"] and not restored["public_scholarship"]
    again = send(client, "same student", sid, restored["revision"]).json()
    assert "78%" in str(again["public_scholarship"]["comparisons"])


@pytest.mark.parametrize("text", ["My son needs help, not my daughter", "My niece helped my son with homework"])
def test_same_student(public_api, text):
    client, _ = public_api
    data = send(client, text, case(client)).json()
    assert data["public_scholarship"]["conditions"][0]["value"] == 78


@pytest.mark.parametrize("phrase,expected", [
    ("valid until last year", "expired"), ("valid through yesterday", "expired"),
    ("valid until 2024-01-01", "expired"), ("valid till today", "today"),
    ("issued 2024-05-09 and valid through 2027-01-01", "future"),
    ("valid until 01/02/2025", "unclear"), ("valid until 2025-01-01 or 2027-01-01", "unclear"),
    ("not valid until tomorrow", "unclear"), ("valid until tomorrow", "future"),
])
def test_end_dates(phrase, expected):
    assert context.validity(phrase, date(2026, 12, 24)) == expected


def test_year_inquiry(public_api):
    client, _ = public_api
    sid = case(client)
    data = send(client, "When can I apply in 2026–27?", sid).json()
    assert "2026-27" in data["response"] and "2025-26" not in data["response"]
    report = client.get(f"/api/v1/sessions/{sid}/report").json()
    assert "2026-27" in report["spoken_summary"] and "2025-26" not in report["spoken_summary"]
    assert not report["public_scholarship"]
    assert send(client, "2025-26", sid).json()["public_scholarship"]["conditions"]


def test_documents_route_and_help(public_api):
    client, _ = public_api
    sid = case(client)
    assert send(client, "I am not eligible for renewal", sid).json()["public_scholarship"]["route"] == "unknown"
    items = send(client, "I have my income certificate and the admission receipt", sid).json()["public_scholarship"]["items"]
    assert all(i["citizen_reported_status"] == "available" for i in items[1:3])
    sid = case(client)
    ask = send(client, "income certifcate mising", sid).json()
    assert ask["expected_answer"]["field"] == "public_document"
    assert ask["public_scholarship"]["items"][2]["citizen_reported_status"] == "unknown"
    send(client, "missing", sid)
    assert "school" in send(client, "What should I do next?", sid, language="en").json()["response"].lower()


def test_calendar_rollover_and_correction(public_api, monkeypatch):
    client, _ = public_api
    sid = case(client)
    path = f"/api/v1/sessions/{sid}"
    monkeypatch.setattr(context, "india_today", lambda: date(2026, 12, 24))
    answer = send(client, "My income certificate was issued 2026-03-01 and is valid until 2026-12-25", sid).json()
    assert answer["public_scholarship"]["items"][2]["validity"] == "future"
    assert client.post(path+"/save", json={"consent": True}).is_success
    monkeypatch.setattr(context, "india_today", lambda: date(2026, 12, 26))
    resumed = client.post(path+"/resume").json()
    assert resumed["public_scholarship"]["items"][2]["validity"] == "expired"
    assert "past expiry" in client.get(path+"/report?language=en").json()["spoken_summary"]
    fixed = send(client, "Correction income certificate valid until 2028-01-01", sid, resumed["revision"]).json()
    assert fixed["public_scholarship"]["items"][2]["validity"] == "future"


def test_uncertain_years_and_negative_controls(public_api):
    client, _ = public_api
    sid = case(client)
    answer = send(client, "Compare deadlines in 2025-26 and 2026-27", sid).json()
    assert not answer["public_scholarship"] and answer["expected_answer"]["field"] == "public_inquiry"
    assert send(client, "return to original year", sid).json()["public_scholarship"]["conditions"]
    for msg in ("Do I have my income certificate and an admission receipt?",
                "If I have my income certificate and my admission receipt can I apply?"):
        answer = send(client, msg, sid).json()
        assert all(i["citizen_reported_status"] == "unknown" for i in answer["public_scholarship"]["items"])


def test_interrupted_route_prompt(public_api):
    from backend.tests.test_public_scholarships import INITIAL, FOLLOWUP
    client, _ = public_api
    sid = None
    responses = []
    for message in (INITIAL, "Details sahi hain", FOLLOWUP, "West Bengal", "2025-26", "WBBSE",
                    "Kahan apply karna hai?", "Last date kab hai?", "Mere paas aay pramaan patra nahi hai",
                    "Aur koi option hai?", "Kya scholarship pakka milegi?",
                    "Actually meri family ki saalana income dedh lakh nahi chaar lakh bees hazaar rupaye hai."):
        data = send(client, message, sid).json()
        sid = data["session_id"]
        responses.append(data["response"])
    assert [i for i, s in enumerate(responses) if "Fresh application ya renewal?" in s] == [5]
    assert "4,20,000" in responses[-1] and data["expected_answer"]["field"] == "public_route"
    assert data["public_scholarship"]["items"][2]["citizen_reported_status"] == "missing"


@pytest.mark.parametrize("text", ["My goddaughter needs help", "Can I apply for myself?", "Can she apply too?"])
def test_new_recipient(public_api, text):
    client, _ = public_api
    data = send(client, text, case(client)).json()
    assert not data["public_scholarship"] and data["expected_answer"]["field"] == "public_person"


def test_hypothetical_application(public_api):
    client, _ = public_api
    sid = case(client)
    result = send(client, "If I get an admission receipt can I apply?", sid, language="en").json()
    assert "current window" in result["response"]
    assert result["public_scholarship"]["items"][1]["citizen_reported_status"] == "unknown"
