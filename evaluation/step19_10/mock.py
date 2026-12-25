"""Exercise approved natural typed drafts and controlled incomplete evidence offline."""
import json
from hashlib import sha256
from pathlib import Path
import sys
from uuid import uuid4
import pytest

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]))
from backend import config
from backend.intelligence import citizen, experiment, llm
from backend.main import app
from backend.tests.synthetic_provider import enabled, proposal, reply
from fastapi.testclient import TestClient

assert not config.GROQ_API_KEY and config.CITIZEN_INTELLIGENCE_MODE == "local"
cases = json.loads((here/"cases.json").read_text(encoding="utf8"))
rows = []
for i, text in enumerate(cases["live"] + [cases["incident"]]):
    with pytest.MonkeyPatch.context() as patch, TestClient(app) as client:
        import tempfile
        from backend.workflow import hybrid
        owner = str(uuid4())
        client.cookies.set("jansathi_owner", owner)
        patch.setenv("JANSATHI_PILOT_OWNER_SHA256", sha256(owner.encode()).hexdigest())
        patch.setenv("JANSATHI_VOICE_PILOT", "reviewed")
        patch.setattr(llm, "get_groq_client", lambda: pytest.fail("no network"))
        candidate = proposal(text if i != 3 else cases["live"][2])
        if i == 3:
            spans = ["My daughter","Class 11","Class 10","81%","195000 rupees","family",
                     "annual","need help with school fees","no income certificate"]
            for claim, span in zip(candidate["claims"], spans, strict=True):
                claim["span"] = span
            candidate["claims"][3]["value"] = "81"
            candidate["claims"][4]["value"] = "195000"
        if i == 0:
            candidate["claims"][7]["span"] = "school costs"
        if i == 2:
            candidate["claims"][8]["span"] = "missing"
        simulated = citizen.Meaning.model_validate(candidate)
        repairs = [[c.span,hybrid.grounded_span(text,c)] for c in simulated.claims
                   if c.span != hybrid.grounded_span(text,c)]
        calls = []

        async def fake(args):
            calls.append(1)
            return reply(candidate)

        patch.setattr(citizen, "_send", fake)
        with tempfile.TemporaryDirectory() as tmp:
            enabled(patch, Path(tmp)/"test.db")
            proof = client.post("/api/v1/voice-approval", json=dict(message=text, synthetic_only=True,
                                 language="hinglish")).raise_for_status().json()["approval"]
            first = client.post("/api/v1/chat", json=dict(message=text, synthetic_consent=True,
                                language="hinglish",approval=proof)).raise_for_status().json()
            sid = first["session_id"]

            def facts():
                result = client.get("/api/v1/sessions/"+sid+"/report?language=en").raise_for_status().json()
                return {f["field"]: f["value"] for f in result["citizen_information"]}

            assert not facts()
            field = (first.get("expected_answer") or {}).get("field")
            if field == "semantic_review":
                for message in ("Haan, sahi hai!", "West Bengal", "2025-26", "WBBSE"):
                    result = client.post("/api/v1/chat", json=dict(message=message, session_id=sid,
                                         local_only=True, language="hinglish")).raise_for_status().json()
            assert calls == [1]
            rows.append(dict(case=i,review=field,confirmed=facts(),expansions=repairs,
                             reason=first.get("processing_reason")))
Path(sys.argv[1]).write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf8")
