"""Reduce the unchanged stream and responsive probes without treating assistance as speech."""
import json
from pathlib import Path
import sys


def load(file):
    return json.loads(Path(file).read_text(encoding="utf8"))


def normalize(text):
    return (text or "").casefold().strip(" .।")


def score(folder):
    refs = {r["id"]: r for r in load(Path(__file__).resolve().parents[1]/"step19_6_references.json")}
    stream, assisted = load(folder/"voice.json")
    responsive = load(folder/"responsive.json")[0]
    traces = load(folder/"combined.json")
    result = {}
    target = {"beneficiary": "son", "support_requested": "Education expenses", "education_level": "Class 11",
              "previous_exam_level": "Class 10", "marks_percentage": 78, "income_amount": 150000,
              "income_owner": "family", "income_period": "annual"}
    for key, run, profile, trace in (
        ("stream", stream, stream["first"], traces[-2]),
        ("responsive", responsive, responsive["profile"], traces[-1]),
    ):
        clips = [x for x in run["captures"] if x["clip"] in refs][:5 if key == "stream" else None]
        assert [x["sent"] for x in clips if "sent" in x] == [s["text"] for s in trace]
        inputs = [] if key == "stream" else run["assistance"][:-4]
        exact = {}
        for field, ref in (("transcript", "reference"), ("sent", "roman")):
            exact[field] = [normalize(c.get(field)) == normalize(refs[c["clip"]][ref]) for c in clips]
        matches = {k for k,v in target.items() if profile["facts"].get(k) == v}
        # Replay only spoken messages. Never infer a confirmation from a displayed value.
        confirmed = None if inputs else sorted(matches.intersection(trace[-1]["confirmed"]))
        result[key] = dict(exact=exact, matches=sorted(matches), confirmed=confirmed,
                           interventions=inputs, full=profile["complete"] and not inputs,
                           capture_ms=[c["elapsed_ms"] for c in clips],
                           prompts=[c.get("field") for c in clips])
    result["assisted"] = dict(typed_context=responsive["assistance"][-4:],
                              full=responsive["assisted"]["complete"],
                              corrected=responsive["corrected"]["checks"]["profile"],
                              prior_button=assisted.get("button", {}).get("complete", False))
    return result


if __name__ == "__main__":
    print(json.dumps(score(Path(sys.argv[1])), ensure_ascii=False, indent=2))
