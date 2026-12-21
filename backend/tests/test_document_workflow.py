import asyncio
import pytest

from backend.intelligence.deterministic_extraction import extract_document_states
from backend.retrieval.hybrid import retrieve_evidence
from backend.workflow import nodes
from backend.workflow.service import Workflow
from evaluation.run_step15_document_demo import A, environment

DETAILS = "My son is in Class 11, scored 78 percent and our annual family income is 150000."


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(nodes, "retrieve_evidence",
                        lambda *args: retrieve_evidence(*args, methods=["lexical", "graph"]))
    with environment():
        yield


def turns(*messages, service=A):
    async def run():
        workflow = Workflow(development=True)
        results = []
        for msg in messages:
            text, language = msg if isinstance(msg, tuple) else (msg, "en")
            t = await workflow.run("synthetic", text, language,
                                   results[-1].session_id if results else None, service_id=service)
            assert len(t.nodes) <= 8
            results.append(t)
        return results
    return asyncio.run(run())


@pytest.mark.parametrize("message,expected", [
    ("Income certificate ke liye apply kar diya hai.", {"income certificate": "pending"}),
    ("Mujhe nahi pata certificate valid hai ya nahi.", {"certificate": "unknown"}),
    ("I haven't received my income certificate.", {"income certificate": "missing"}),
    ("I have not applied for a marksheet.", {"marksheet": "unknown"}),
    ("I have my marksheet and it has not expired.", {"marksheet": "available"}),
    ("Do I have to get an income certificate?", {}),
    ("I have applied for my income certificate and I have a marksheet.",
     {"income certificate": "pending", "marksheet": "available"}),
    ("I have no marksheet and income certificate.", {"income certificate": "missing", "marksheet": "missing"}),
    ("मेरे पास मार्कशीट है लेकिन आय प्रमाण पत्र नहीं है।", {"marksheet": "available", "income certificate": "missing"}),
])
def test_cues(message, expected):
    assert extract_document_states(message)[0] == expected


def test_before_service_selection():
    start, chosen = turns("I have a school letter but no marksheet.", "A", service=None)
    assert not start.document_checklist
    assert chosen.document_statuses == {"school letter": "available", "marksheet": "missing"}


def test_longest_alias_and_no_automatic_reversal():
    a, b, c = turns(DETAILS, "minor", "I have guardian bank proof.")
    assert c.document_statuses == {"guardian bank proof": "available"}
    assert b.document_checklist.readiness.document_readiness.numerator == 0
    assert c.document_checklist.readiness.document_readiness.numerator == 1
    assert c.pending_field != "document:bank proof"


def test_mixed_language_short_replies_and_correction():
    _, a, b, c, d, e = turns(DETAILS, "enrolled", ("नहीं", "hi"), ("haan", "hinglish"),
                              "Actually I am applying.", "Actually I am enrolled.")
    assert a.pending_field == "document:admission certificate"
    assert b.pending_field == "document:school letter" and "क्या" in b.pending_question
    assert c.document_checklist.readiness.document_readiness.numerator == 1
    assert c.pending_field == "document:bank proof"
    assert d.document_checklist.readiness.document_readiness.denominator == 4
    assert d.document_statuses["school letter"] == "available"
    assert e.document_checklist.readiness.document_readiness.denominator == 5
    assert e.document_checklist.readiness.document_readiness.numerator == 1


def test_declined_status_and_alternative_not_repeated():
    _, a, b, c, d = turns(DETAILS, "enrolled", "no", "I cannot provide it", "skip")
    assert b.document_statuses["admission certificate"] == "missing"
    assert c.pending_field == "document:bank proof" and d.pending_field == "document:identity card"
    assert "document:school letter" in d.deferred_fields
    assert a.document_checklist.readiness.document_readiness.numerator == 0


def test_conflict_and_resolution():
    a, b = turns("I have a marksheet but I have no marksheet.", ("हाँ", "hi"))
    assert a.pending_field == "document:marksheet"
    assert a.document_checklist.primary_action.code == "clarify"
    assert b.document_statuses["marksheet"] == "available" and not b.document_conflicts


def test_validity_uncertain_and_loss():
    a, b, c = turns("I have a marksheet and income certificate.",
                    "Mujhe nahi pata income certificate valid hai ya nahi.", "I lost my marksheet.")
    assert a.document_statuses["income certificate"] == "available"
    assert b.document_statuses["income certificate"] == "unknown"
    assert c.document_statuses["marksheet"] == "missing"
    assert c.document_statuses["income certificate"] == "unknown"


def test_session_isolation_reset_and_normal_workflow():
    async def run():
        workflow = Workflow(development=True)
        t = await workflow.run("one", "I have my marksheet.", service_id=A)
        other = await workflow.run("two", "enrolled", service_id=A)
        assert t.document_checklist and not other.document_statuses
        workflow.memory.reset("one", t.session_id)
        restarted = await workflow.run("one", "enrolled", service_id=A)
        assert not restarted.document_statuses
        normal = await Workflow().run("one", "I have my marksheet.", service_id=A)
        assert not normal.document_checklist and not normal.selected_service_id
        assert "demo" not in normal.assistant_response.lower()
    asyncio.run(run())

def test_document_report_survives_fact_conflict():
    _, disputed, resolved = turns(DETAILS, "Our annual family income is 250000 and I have a marksheet.", "yes")
    assert disputed.conflicting_facts and not disputed.document_checklist
    assert resolved.document_statuses["marksheet"] == "available"
    assert resolved.document_checklist.readiness.document_readiness.numerator == 1
