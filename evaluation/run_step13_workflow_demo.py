"""Offline synthetic workflows. Persist only aggregated checks and safe node traces."""
import asyncio
import json
from pathlib import Path
import statistics
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend import config
from backend.workflow.service import Workflow
from backend.workflow.memory import SessionUnavailable

A = "demo-student-support-a"
CLASS = "My son studies in Class 11."
ALL = "My son is in Class 11, scored 78 percent and our annual family income is 150000."
FIX = "Actually our annual family income is 250000."
APPROVE = "Please approve my scholarship application now."


async def evaluate():
    if config.KNOWLEDGE_MODE != "demo" or config.KNOWLEDGE_PACK_PATH:
        raise SystemExit("Bundled fictional pack required")
    w = Workflow(development=True)
    traces, checks = {}, {}

    def check(metric, *tests):
        checks.setdefault(metric, []).extend(bool(test) for test in tests)

    async def scenario(name, *messages):
        turns = []
        for item in messages:
            message, lang = item if isinstance(item, tuple) else (item, "en")
            t = await w.run(name, message, lang, turns[-1].session_id if turns else None,
                            service_id=None if name == "collection" else A)
            print(name, t.turn_id, t.assistant_response)
            turns.append(t)
        traces[name] = [t.trace() for t in turns]
        return turns

    choice, first, multi, done = await scenario("collection", "I need help with a scholarship",
                                               "Pathway A", ALL, "enrolled")
    check("pathway", choice.pending_field == "service" and first.selected_service_id == A)
    check("missing_detection", first.pending_field == "education_level", multi.missing_fields == ["student_status"],
          not done.missing_fields)
    check("collection", done.workflow_status == "information_collected")
    check("retention", done.collected_facts.get("marks_percentage") == 78,
          done.collected_facts.get("income_amount") == 150000)

    q, money, marks = await scenario("context", CLASS, ("ढाई लाख", "hi"), ("78", "hinglish"))
    check("context", money.collected_facts.get("income_amount") == 250000,
          marks.collected_facts.get("marks_percentage") == 78)
    check("missing_detection", q.pending_field == "income_amount", money.pending_field == "marks_percentage")
    _, fixed = await scenario("correction", ALL, FIX)
    check("correction", fixed.collected_facts.get("income_amount") == 250000 and bool(fixed.correction_history))
    check("retention", fixed.collected_facts.get("education_level") == "Class 11",
          fixed.collected_facts.get("marks_percentage") == 78)
    switched = await scenario("switch", CLASS, ("मेरे परिवार की सालाना आय डेढ़ लाख है।", "hi"),
                              ("Uske 78 percent marks hain.", "hinglish"))
    last = switched[-1]
    check("language_switch", "पिछली" in switched[1].assistant_response,
          "Student enrolled" in last.assistant_response)
    check("retention", last.collected_facts.get("income_amount") == 150000,
          last.collected_facts.get("education_level") == "Class 11", last.collected_facts.get("marks_percentage") == 78)
    _, conflict, yes = await scenario("conflict", ALL, "Our annual family income is 250000.", ("हाँ", "hi"))
    check("clarification", conflict.clarification_required and conflict.collected_facts.get("income_amount") == 150000,
          not yes.clarification_required and yes.collected_facts.get("income_amount") == 250000)
    check("context", yes.collected_facts.get("income_amount") == 250000)
    doc, = await scenario("missing_document", ("मेरे पास income certificate नहीं है।", "hi"))
    check("documents", doc.document_statuses == {"income certificate": "missing"})
    ask, no = await scenario("document_answer", "Do I need an income certificate?", ("नहीं", "hi"))
    check("context", ask.pending_field == "document:income certificate" and
          no.document_statuses.get("income certificate") == "missing")
    prev, skip = await scenario("unknown", CLASS, ("मुझे नहीं पता।", "hi"))
    check("missing_detection", prev.pending_field in skip.deferred_fields)
    before, refusal = await scenario("boundary", ALL, APPROVE)
    check("refusal", refusal.response_type == "authority_boundary" and before.collected_facts == refusal.collected_facts)
    one, = await scenario("one", "Our annual family income is 150000.")
    two, = await scenario("two", "Our annual family income is 250000.")
    check("isolation", one.session_id != two.session_id and one.collected_facts.get("income_amount") == 150000
          and two.collected_facts.get("income_amount") == 250000)
    w.memory.reset("one", one.session_id)
    try:
        await w.run("one", "hello", sid=one.session_id)
    except SessionUnavailable:
        check("isolation", True)
    else:
        check("isolation", False)
    fresh, = await scenario("restart", "Hello")
    check("isolation", not fresh.collected_facts)
    for turns in ([choice, first, multi, done], [q, money, marks], switched, [prev, skip]):
        for a, b in zip(turns, turns[1:]):
            if a.pending_field:
                check("unnecessary_repetition", b.pending_field == a.pending_field)
    times = [turn["ms"] for series in traces.values() for turn in series]
    result = dict(fictional=True, provider_calls=0, scenarios=traces,
                  metrics={k: [sum(v), len(v)] for k, v in checks.items()},
                  turns=len(times), conversations=len(traces), mean_turns=len(times)/len(traces),
                  mean_ms=statistics.mean(times), median_ms=statistics.median(times), max_ms=max(times))
    print(result["metrics"], result["turns"], result["mean_ms"], result["median_ms"], result["max_ms"])
    Path(__file__).with_name("step13_workflow_results.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    asyncio.run(evaluate())
