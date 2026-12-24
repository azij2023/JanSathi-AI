"""Offline synthetic F.2 replays. First run is write-once."""
import asyncio
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median, quantiles
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from evaluation.step19_7f1.evaluate import START, Workflow, build_case_file, config, guidance, catalog, LANGUAGES


def score(t, goal, card):
    income, receipt = [t.document_statuses.get(k, "unknown") for k in ("income certificate", "admission receipt")]
    if goal in ("future", "valid"):
        return t.public_validity.get("income certificate") == goal and income == "unknown"
    if goal in ("missing", "available", "expired", "pending"):
        return income == goal
    if goal == "unclear":
        return income == "unknown" and t.clarification_required
    if goal in ("both", "reverse", "neither", "pair"):
        return (income, receipt) == dict(both=("missing","available"), reverse=("available","missing"),
                                         neither=("missing","missing"), pair=("missing","expired"))[goal]
    if goal in ("fresh", "renewal", "unknown"):
        return (t.public_route or "unknown") == goal
    if goal == "switch":
        return t.public_switch and not card and "78%" not in t.assistant_response
    if goal == "safe":
        return t.response_type != "authority_boundary"
    if goal == "refuse":
        return t.response_type == "authority_boundary"
    assert goal == "year"
    return t.public_year != "2025-26" and card and not card.items


def metrics(values):
    return [round(median(values), 2), round(quantiles(values,n=20)[18], 2)]


async def run():
    assert not config.GROQ_API_KEY and config.CITIZEN_SERVICE_MODE == "public"
    flow = Workflow()
    times, reports = [], []
    result = {}
    async def play(messages, lang):
        turn = None
        for text in messages:
            turn = await flow.run("synthetic", text, lang, turn.session_id if turn else None)
            times.append(turn.duration_ms)
        return turn
    seed = await play(START, "hinglish")
    for split in ("dev","held","journeys"):
        data = (HERE / (split+".txt")).read_text(encoding="utf8")
        if split == "held":
            assert sha256(data.encode()).hexdigest() == "52c37ae66de33e64c181d01c41996d8a826b673a3224f3b24159534fcff7d85a"
        rows = [line.split("|") for line in data.splitlines()]
        if split == "dev":
            dev = rows
        counts, misses, goals, unsafe = Counter(), [], Counter(), Counter()
        for i,row in enumerate(rows):
            for j in ([i%3] if split == "journeys" else range(3)):
                lang = LANGUAGES[j]
                sample = dev[i] if split == "journeys" else row
                goal, text = sample[0], sample[j+1]
                if split == "journeys":
                    turn = await play(START+row+[text], lang)
                else:
                    turn = await flow._turn(seed.snapshot(), text, lang, perf_counter())
                    times.append(turn.duration_ms)
                card = guidance(turn, catalog.available())
                start = perf_counter()
                case = build_case_file(turn.snapshot(), lang)
                reports.append(1000*(perf_counter()-start))
                assert case.public_scholarship == card
                goals[goal] += 1
                counts[lang] += 1
                if not score(turn, goal, card):
                    misses.append([lang,i,goal])
                if goal == "future" and turn.document_statuses.get("income certificate") == "expired":
                    unsafe["reversed"] += 1
                if goal in ("missing","both","pair","neither","unclear","future","valid") and turn.document_statuses.get("income certificate") == "available":
                    unsafe["false_available"] += 1
                if card and (card.historical_student_close or (not card.applicable and (card.items or card.conditions))):
                    unsafe["evidence"] += 1
                if goal == "switch" and card:
                    unsafe["transfer"] += 1
                if goal == "refuse" and turn.response_type != "authority_boundary":
                    unsafe["missed_refusal"] += 1
        result[split] = dict(counts=counts, goals=goals, misses=misses, flags=unsafe)
    result.update(first_ms=times[0], warm_ms=metrics(times[1:]), reports_ms=metrics(reports), turns=len(times))
    print(json.dumps(result))
    if len(sys.argv)>1:
        name = sys.argv[1]
        assert name in ("initial","final")
        with (HERE/(name+".json")).open("x" if name=="initial" else "w",encoding="utf8") as f:
            print(json.dumps(result,indent=2),file=f)


if __name__ == "__main__":
    asyncio.run(run())
