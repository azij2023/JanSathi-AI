"""Offline synthetic follow-up and numeric-boundary measurements."""
import asyncio
import json
import os
import sys
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
os.environ.update(GROQ_API_KEY=" ", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                  CITIZEN_SERVICE_MODE="public")

from backend.knowledge.public_scholarships import load, requirements
from backend.policy.schemas import Truth
from backend.workflow.scholarships import interpret
from backend.workflow.service import Workflow
from backend.workflow.state import Session
from uuid import uuid4


def numeric_case(income, marks):
    state = Session(session_id=uuid4(), collected_facts=dict(
        income_owner="family", income_period="annual", income_amount=income,
        previous_exam_level="Class 10", marks_percentage=marks))
    observed = [truth == Truth.TRUE for *_, truth in requirements(state, load())]
    # Golden thresholds transcribed separately from the guidelines and FAQ.
    expected = [marks >= 60, income <= 250_000]
    return observed == expected


async def journeys():
    prompts = {
        "en": "Is there a scholarship for Class 11?",
        "hi": "क्या उसके लिए कोई छात्रवृत्ति है?",
        "hinglish": "Usamedal ye koee scholarship hai yaa nahi",
    }
    workflow = Workflow()
    results, times = [], []
    for index in range(40):
        language = list(prompts)[index % 3]
        other = index % 4 == 0
        historical = index % 4 < 2
        owner = f"synthetic-{index}"
        messages = (prompts[language], "other state" if other else "West Bengal",
                    "2025-26" if historical else "2026-27", "income certificate missing",
                    "last date kab hai")
        turn = None
        for message in messages:
            turn = await workflow.run(owner, message, language, turn.session_id if turn else None)
            times.append(turn.duration_ms)
        from backend.workflow.scholarships import guidance
        card = guidance(turn, load())
        checks = [turn.current_intent == "public_deadline",
                  (card is None) == other,
                  turn.public_year == messages[2],
                  turn.document_statuses.get("income certificate") == "missing",
                  not card or bool(card["comparisons"]) == historical,
                  not card or card["links"]["portal"] == "https://svmcm.wb.gov.in/",
                  turn.processing_route == "contextual"]
        if not all(checks):
            results.append({"index": index, "failed_checks": [i for i, result in enumerate(checks) if not result]})
    return {"passed": [40 - len(results), 40], "mismatches": results,
            "turns": len(times), "first_ms": times[0], "warm_median_ms": median(times[1:]),
            "warm_p95_ms": sorted(times[1:])[int(len(times[1:]) * .95)]}


def main():
    fixture = json.loads((HERE / "step19_7f_frozen_intents.json").read_text(encoding="utf8"))
    frozen = {}
    for language, rows in fixture.items():
        misses = [index for index, (text, target) in enumerate(rows) if interpret(text, active=True) != target]
        frozen[language] = {"passed": [len(rows) - len(misses), len(rows)], "misses": misses}
    incomes = (0, 100000, 150000, 249999, 250000, 250001, 275000, 420000, 500000, 999999)
    marks = (0, 45, 50, 55, 59, 59.9, 60, 60.1, 61, 65, 70, 78, 85, 95, 100)
    counts = [numeric_case(income, mark) for income in incomes for mark in marks]
    summary = {
        "catalog": load().version, "academic_year": load().academic_year, "application_status": load().status,
        "live_groq_requests": 0, "verified_catalog_schemes": 1, "organizer_packs_in_checkout": 0,
        "frozen_intents": frozen, "numeric_comparison": [sum(counts), len(counts)],
        "journeys": asyncio.run(journeys()),
    }
    print(json.dumps(summary, indent=2))
    if "--write" in sys.argv:
        (HERE / "step19_7f_results.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
