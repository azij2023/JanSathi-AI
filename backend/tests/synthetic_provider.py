"""Controlled transport fixture, never imported by the application."""
import json
from pathlib import Path
from types import SimpleNamespace as Box

from backend import config
from backend.intelligence import citizen, experiment
from backend.workflow import hybrid

CASES = json.loads((Path(__file__).resolve().parents[2]/"evaluation/step19_9_2/cases.json").read_text(encoding="utf8"))
OPENING = CASES["paragraphs"][0]
CORRECTION = CASES["extra"][0]
SPANS = [
    ["Mera beta", "gyarahvin class", "dasvin", "athattar pratishat", "ek lakh assi hazar rupaye",
     "mere ghar", "saal bhar", "padhai ke liye faainenshiyal help", "income certificate bhi nahi hai"],
    ["Mera beta", "gyarahvin class", "Dasvin", "athattar pratishat", "ek lakh assi hazar rupaye",
     "Mere ghar", "saal bhar", "padhai ke liye faainenshiyal help", "income certificate bhi nahi hai"],
    ["My son", "Class 11", "Class 10", "78%", "180000 rupees", "Our household", "a year",
     "help with school costs", "have no income certificate"],
    ["मेरा बेटा", "ग्यारहवीं", "दसवीं", "78 प्रतिशत", "180000 रुपये", "परिवार", "वार्षिक",
     "पढ़ाई में मदद", "आय प्रमाण पत्र नहीं है"],
    ["Meri beti", "class 11", "class 10", "82 percent", "210000 rupees", "family", "yearly",
     "school fees help", "income certificate missing"],
    ["My daughter", "grade eleven", "tenth", "81 percent", "INR 195000", "household", "yearly",
     "Schooling is hard to afford", "lack the income certificate"],
]
FIELDS = ["beneficiary","education_level","previous_exam_level","marks_percentage",
          "income_amount","income_owner","income_period","support","income_certificate"]


def proposal(text=OPENING):
    if text in CASES["paragraphs"]:
        idx = CASES["paragraphs"].index(text)
        role, marks, income = CASES["expected"][idx]
        values = [role, 11, 10, marks, income, "family", "annual", "education", "missing"]
        items = zip(FIELDS, values, SPANS[idx])
        intents = ["education", "discover", "document", "next"]
    elif text == CORRECTION:
        items = zip(FIELDS[4:7], [420000, "family", "annual"], ["₹4,20,000", "family", "annual"])
        intents = ["correct"]
    elif text == CASES["extra"][18]:
        items = zip(FIELDS[4:7], [180000, "family", "annual"], ["ek lakh assi hazar rupaye", "ghar", "saal bhar"])
        intents = ["answer"]
    elif text == CASES["extra"][1]:
        items = zip(FIELDS[4:6], [180000, "family"], ["₹180000", "family"])
        intents = ["answer"]
    else:
        items = []
        intents = ["uncertain"]
    claims = [dict(field=f, value=str(v), span=span, subject="family" if f.startswith("income") else "student",
                   operation="correct" if text == CORRECTION else "report") for f,v,span in items]
    return dict(claims=claims, intents=intents, answer="none", ambiguity=None)


def reply(payload):
    return Box(model=experiment.MODEL, service_tier="on_demand",
               usage=Box(prompt_tokens=100, completion_tokens=100, total_tokens=200),
               choices=[Box(finish_reason="stop", message=Box(content=json.dumps(payload)))])


def enabled(patch, path):
    for name, value in dict(APP_ENV="development", CITIZEN_SERVICE_MODE="public",
                            CITIZEN_INTELLIGENCE_MODE="groq_hybrid", GROQ_FREE_VERIFIED=True,
                            GROQ_FREE_ATTEMPTS=30, GROQ_FREE_TOKENS=180000, GROQ_FREE_TPM=8000,
                            GROQ_FREE_RPM=2, GROQ_API_KEY="fake", GROQ_MODEL=experiment.MODEL).items():
        patch.setattr(config, name, value)
    patch.setattr(experiment, "LEDGER", path)


def simulate(patch):
    # Replace dispatch and quota for workflow tests only. The ledger has separate tests.
    calls = []
    patch.setattr(experiment, "ALLOWED", experiment.ALLOWED | set(CASES["paragraphs"]) | {CASES["extra"][18]})
    patch.setattr(experiment, "reserve", lambda dispatch=True: 1)
    patch.setattr(experiment, "finish", lambda *args: None)

    async def fake(args):
        text = json.loads(args["messages"][-1]["content"])["utterance"]
        calls.append(text)
        return reply(proposal(text))

    original = hybrid.interpret

    async def labelled(t):
        dest = await original(t)
        if t.processing_route == "groq_hybrid":
            t.processing_route, t.processing_model = "simulated", None
        return dest

    patch.setattr(citizen, "_send", fake)
    patch.setattr(hybrid, "interpret", labelled)
    return calls
