"""Score eight profile fields independently of proof and service context."""
from pathlib import Path
from hashlib import sha256
import json
import sys

here = Path(__file__).resolve().parent
root = Path(sys.argv[1])


def load(p):
    return json.loads(p.read_text(encoding="utf8"))


for name, checksum in load(here/"freeze.json").items():
    assert sha256((here/name).read_text(encoding="utf8").encode()).hexdigest() == checksum
cases = load(here/"cases.json")
baseline = load(root/"pre/state.json")
assert baseline == load(root/"post/state.json")
mock = load(Path(sys.argv[2]))
expected = [dict(beneficiary=role, education_level="Class 11", previous_exam_level="Class 10",
                 marks_percentage=marks, income_amount=amount, income_owner="family", income_period="annual",
                 support_requested="Education expenses") for role,marks,amount in cases["expected"]]


def score(rows):
    exact = supplied = complete = proof = 0
    for step,target in zip(rows, expected, strict=True):
        actual = {k:v for k,v in step["report"].items() if v is not None}
        supplied += len(actual)
        exact += sum(actual.get(k)==v for k,v in target.items())
        complete += actual == target
        proof += step.get("documents", step.get("docs", {})).get("income certificate") == "missing"
    return dict(exact=exact, supplied=supplied, expected=len(expected)*8,
                complete_profiles=complete, proof=proof, cases=len(rows))


reviewed = []
proposed = []
for i,(steps,target) in enumerate(zip(mock["paragraphs"],expected,strict=True)):
    first = steps[0]
    assert first["route"] == "simulated" and not first["report"] and not first["docs"]
    assert not any(first["context"])
    draft = dict(first["proposed"])
    assert draft.pop("discover") and draft.pop("support")
    proof = draft.pop("proof")
    draft["support_requested"] = "Education expenses"
    proposed.append(dict(report=draft,docs={"income certificate":proof}))
    accepted = steps[2 if i==0 else 1]
    reviewed.append(accepted)
    assert accepted["field"] == "public_domicile"
    assert steps[-2]["report"] == target
    assert steps[-1]["report"] == dict(target, income_amount=420000)
    assert len(steps[-1]["corrections"]) == 1

assert mock["paragraphs"][0][1]["report"] == {}
assert mock["controls"][0][-1]["report"]["income_period"] == "annual"
assert mock["controls"][1][-1]["report"]["income_period"] == "monthly"
assert mock["controls"][2][-1]["report"] == {}
for idx in (2,6,7,8,9,10,11,12,17,21,22):
    assert not mock["probes"][idx][0]["report"], idx
for control in mock["controls"][3:5]:
    assert "appears met" not in control[-1]["spoken"].lower()
for channel in ("chrome","msedge"):
    for phase in ("pre","post"):
        ui = load(root/phase/(channel+"-profile.jsonl"))
        assert [s["reply"] for s in ui] == [s["reply"] for s in baseline[0]]

metrics = dict(local=score([row[0] for row in baseline[:6]]),
               mock_proposed=score(proposed),mock_confirmed=score(reviewed))
print(metrics)
outcome = dict(metrics=metrics, local=baseline, mock=mock,
               live=dict(attempts=0,reason="organization and limits unverified"))
with Path(sys.argv[3]).open("x",encoding="utf8") as f:
    json.dump(outcome,f,ensure_ascii=False,indent=1)
