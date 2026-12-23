"""HTTP and language regressions for short answers in the fictional journey."""
import pytest
from backend.tests.test_interactive_demo import api, start, BASE
from backend.tests.test_context_19_7c import PARAGRAPH
from backend.workflow.recovery import classify_status


@pytest.mark.parametrize("status,phrases", [
    ("enrolled", ["yes","ji haan","haan","already enrolled","enrolled","school mein padhti hai",
                  "admission ho gaya hai","he is currently attending school","वह स्कूल जाती है"]),
    ("not_enrolled", ["not enrolled","nahi","abhi nahi","अभी नहीं"]),
    ("applying", ["applying","admission lena hai","दाखिला लेना है"]),
    ("pending", ["admission pending hai","waiting for admission"]),
    ("previous", ["he dropped out last year","school chhod diya hai"]),
])
def test_scoped_language(status, phrases):
    for phrase in phrases:
        assert classify_status(phrase)==status


@pytest.mark.parametrize("text", [
    "enrolled?", "not sure if enrolled", "enrolled last year", "never enrolled",
    "not enarold", "stoodent olaredi enarold hai", "stoodent olaredi inad hain",
    "enrollment form", "maybe", "school", "admission fee", "enrolled in coaching",
    "is he enrolled", "enrolled but not attending", "not yet enrolled", "my neighbour is enrolled",
])
def test_no_positive_guess(text):
    assert classify_status(text)!="enrolled"


def post(api,ref,text,question=None,choice=None,code=200):
    body={**ref,"message":text}
    if question:
        body["selection"]=dict(question_id=question["question_id"],value=choice)
    response=api.post(BASE+"/chat",json=body)
    assert response.status_code==code,response.text
    if code==200:
        return response.json()["expected_answer"]


@pytest.mark.parametrize("lang", ["hi","en","hinglish"])
def test_stale_choice_and_review(api,lang):
    ref={**start(api),"language":lang}
    q=post(api,ref,PARAGRAPH)
    assert q["field"]=="income_amount"
    post(api,ref,"yes",q,"enrolled",409)
    post(api,ref,"yes",q,"bad value",422)
    marks=post(api,ref,"No, change income",q,"correct")
    assert marks["field"]=="marks_percentage"
    post(api,ref,"yes",q,"correct",409)
    status=post(api,ref,"yes",marks,"correct")
    assert status["field"]=="student_status"
    check=post(api,ref,"Stoodent olaredi enarold hai")
    assert check["field"]=="status_candidate"
    post(api,ref,"enrolled",status,"enrolled",409)
    retry=post(api,ref,"Stoodent an hain. Stoodent olaredi inad hain")
    assert retry["field"]=="student_status"
    docs=post(api,ref,"yes",retry,"enrolled")
    assert docs["field"].startswith("document:")
    proof=post(api,ref,"haaee pramaan patra")
    assert proof["kind"]=="document_identity"
    assert post(api,ref,"yes",proof,"yes")["field"]=="document:income certificate"


def test_foreign_question(api):
    ref=start(api)
    choice=post(api,ref,PARAGRAPH)
    other=start(api)
    post(api,other,PARAGRAPH)
    post(api,other,"yes",choice,"correct",409)


def test_other_beneficiary_does_not_change_student(api):
    ref=start(api)
    post(api,ref,PARAGRAPH)
    question=post(api,ref,"She studies in class 12.")
    assert question["field"]=="beneficiary"
    followup=post(api,ref,"someone else",question,"other")
    assert followup["field"]=="beneficiary"
    assert followup["question_id"]!=question["question_id"]
