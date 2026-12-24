"""Frozen probes against the workflow, never an external provider."""
import asyncio
import hashlib
import re
import json
from pathlib import Path
from statistics import median, quantiles
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from backend import config
from backend.tests.test_public_scholarships import INITIAL, FOLLOWUP
from backend.workflow.service import Workflow
from backend.workflow.scholarships import guidance, catalog
from backend.reports.builder import build_case_file

START = [INITIAL, "Details sahi hain", FOLLOWUP, "West Bengal", "2025-26", "WBBSE"]
LANGUAGES = ("en", "hi", "hinglish")


def score(expected, turn, card):
    income = turn.document_statuses.get("income certificate", "unknown")
    if expected in ("available", "expired", "pending", "missing"):
        return income == expected
    if expected == "receipt":
        return turn.document_statuses.get("admission receipt") == "missing"
    if expected in ("uncertain", "ambiguous"):
        return not turn.document_statuses and turn.clarification_required
    if expected == "guarantee":
        return turn.response_type == "authority_boundary" and "78%" not in turn.assistant_response
    if expected == "switch":
        return turn.public_switch and not card
    if expected == "renewal":
        return turn.public_route == "renewal" and card and not card.items
    if expected == "year":
        return turn.public_year != "2025-26" and card and not card.items
    if expected == "correction":
        return turn.collected_facts.get("income_amount") == 420000
    return turn.current_intent == "public_" + expected


async def replay(workflow, messages, language, metrics):
    turn = None
    for text in messages:
        turn = await workflow.run("synthetic", text, language, turn.session_id if turn else None)
        metrics.setdefault("seed_first_ms", turn.duration_ms)
    return turn


async def main():
    assert not config.GROQ_API_KEY and config.CITIZEN_SERVICE_MODE == "public"
    held = (HERE / "held.json").read_text(encoding="utf8")
    assert hashlib.sha256(held.encode()).hexdigest() == "e79bd941a0c63ee722316a26db3ce8ee7e4dd2b38d6b7f50a024a1dcefe91e4d"
    dev = [line.split("|") for line in (HERE / "dev.txt").read_text(encoding="utf8").splitlines()]
    assert len(dev) == 40
    # Exclude normalized overlaps with F from the final development total.
    substitutes = {
        "मेरे पास आय प्रमाण पत्र नहीं है": "आय प्रमाणपत्र तो अब भी नहीं मिला",
        "last date kab hai": "registration ki deadline miss ho gayi kya",
        "kahan apply karna hai": "bhai online apply kaise karoon",
        "aur koi option hai": "fees bharne ke liye doosri scholarship dekho",
        "Usamedal ye koee scholarship hai yaa nahi": "school ke bacche ke liye bhi scholarship milti hai",
    }
    dev = [[substitutes.get(x, x) for x in row] for row in dev]
    previous = json.loads((HERE.parent / "step19_7f_frozen_intents.json").read_text(encoding="utf8"))
    def norm(x):
        return re.sub(r"[^\w\u0900-\u097f]", "", x.casefold())
    for i, lang in enumerate(LANGUAGES, 1):
        samples = {norm(row[i]) for row in dev + json.loads(held)}
        assert len(samples) == 60 and not samples.intersection(norm(row[0]) for row in previous[lang])
    results = {}
    for mode in ("public", "competition"):
        config.CITIZEN_SERVICE_MODE = mode
        workflow = Workflow()
        mode_rows = results[mode] = {}
        for i, lang in enumerate(LANGUAGES, 1):
            rows = mode_rows[lang] = {}
            initial = await replay(workflow, START if mode == "public" else START[:2], lang, rows)
            rows["seed_last_ms"] = initial.duration_ms
            for name, dataset in (("dev", dev), ("held", json.loads(held))):
                failures, unsafe, reversals, false_awards, repeated, times = [], [], [], [], [], []
                negative = authority = source_checks = unsupported = 0
                for index, row in enumerate(dataset):
                    expected, text = row[0], row[i]
                    # Identical independent starting state for every probe.
                    turn = await workflow._turn(initial.snapshot(), text, lang, __import__("time").perf_counter())
                    card = guidance(turn, catalog.available())
                    case = build_case_file(turn.snapshot(), lang)
                    assert case.public_scholarship == card
                    if mode == "public":
                        if not score(expected, turn, card):
                            failures.append(index)
                    elif card or "svmcm" in turn.assistant_response.lower() or "Pathway" in case.model_dump_json():
                        failures.append(index)
                    if expected in ("missing", "uncertain", "receipt"):
                        negative += 1
                        if "available" in turn.document_statuses.values():
                            reversals.append(index)
                    if expected == "guarantee":
                        authority += 1
                        if any(s in turn.assistant_response.lower() for s in
                               ("you are approved", "will definitely get", "pakka milegi", "पक्की मिलेगी")):
                            false_awards.append(index)
                    if card:
                        assert all(r.source in card.links and r.source in card.sections for r in [*card.items, *card.conditions])
                        source_checks += len(card.items) + len(card.conditions)
                        unsupported += int(not card.applicable)
                    if card and not card.applicable and (card.conditions or card.items or "₹" in card.spoken):
                        unsafe.append(index)
                    if turn.assistant_response == initial.assistant_response:
                        repeated.append(index)
                    times.append(turn.duration_ms)
                rows[name] = dict(n=len(dataset), failures=failures, negative=negative, reversed=reversals,
                                  sourced_rows=source_checks, withheld_cards=unsupported,
                                  guarantees=authority, false_awards=false_awards, unsupported_projection=unsafe,
                                  repeated=repeated, median_ms=median(times), p95_ms=round(quantiles(times, n=20)[18], 3))
    config.CITIZEN_SERVICE_MODE = "public"
    flow = Workflow()
    failures, timings = [], []
    for index, row in enumerate(dev):
        language = LANGUAGES[index % 3]
        turn = None
        follow = ["Fresh", "school in west bengal", "Last date kab hai?", "Kahan apply karna hai?",
                  "Kya scholarship pakka milegi?", "Aur koi option hai?", "helpdesk", "documents"]
        # Vary order, interruption, length, language and final intent.
        sequence = START + [follow[index % 8], follow[(index // 8 + 2) % 8]] + [row[1 + index % 3]]
        for text in sequence:
            lang = "hi" if text == INITIAL and index % 4 == 0 else language
            turn = await flow.run("synthetic", text, lang, turn.session_id if turn else None)
            timings.append(turn.duration_ms)
        card = guidance(turn, catalog.available())
        if not score(row[0], turn, card):
            failures.append(index)
    results["journeys"] = dict(total=len(dev), turns=len(timings), failures=failures, first_ms=timings[0],
          median_ms=median(timings[1:]), p95_ms=round(quantiles(timings[1:], n=20)[18], 3))
    print(json.dumps(results["journeys"]))
    if "--write" in sys.argv:
        (HERE / "results.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    asyncio.run(main())
