"""Offline HTTP path. Synthetic fixtures never measure model quality."""
from pathlib import Path
from uuid import UUID
import json
import logging
import sys
import time
import pytest

logging.disable(logging.CRITICAL)
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.tests.synthetic_provider import CASES, CORRECTION, simulate, enabled
from backend.tests.test_public_scholarships import app, config, routes, SQLiteSessions, TestClient, Workflow

assert not config.GROQ_API_KEY and config.CITIZEN_SERVICE_MODE == "public"


def replay(client, messages):
    sid = None
    rows = []
    for text in messages:
        start = time.perf_counter()
        res = client.post("/api/v1/chat", json=dict(message=text, language="hinglish",
                          session_id=sid, synthetic_consent=True, local_only=False))
        assert res.is_success
        reply = res.json()
        sid = reply["session_id"]
        t = routes.workflow.memory.entries[UUID(sid)].state
        report = client.get(f"/api/v1/sessions/{sid}/report?language=en").raise_for_status().json()
        rows.append(dict(text=text, response=reply["response"], field=t.pending_field,
                         route=reply["processing_route"], reason=reply["processing_reason"],
                         proposed=t.review and t.review.model_dump(exclude_none=True),
                         confirmed=sorted(t.confirmed_facts), docs=t.document_statuses,
                         report={x["field"]:x["value"] for x in report["citizen_information"]},
                         context=[t.public_domicile,t.public_year,t.public_board,t.public_route],
                         corrections=t.correction_history, spoken=report["spoken_summary"],
                         ms=round((time.perf_counter()-start)*1000,2)))
    return rows


with pytest.MonkeyPatch.context() as patch:
    enabled(patch, Path(config.DATABASE_PATH).with_suffix(".ledger"))
    calls = simulate(patch)
    routes.workflow = Workflow(routes._generate, repository=SQLiteSessions(config.DATABASE_PATH))
    with TestClient(app) as client:
        paragraphs = [replay(client, [text, *(CASES["follow"] if i == 0 else ["yes"]),
                                       CORRECTION, "yes"]) for i,text in enumerate(CASES["paragraphs"])]
        probes = [replay(client, [text]) for text in CASES["extra"]]
        controls = [
            replay(client, [CASES["extra"][18], "haan"]),
            replay(client, [CASES["extra"][1], "monthly", "yes"]),
            replay(client, [CASES["paragraphs"][0], "no"]),
            replay(client, [CASES["paragraphs"][0], "yes", "West Bengal", "2031-32"]),
            replay(client, [CASES["paragraphs"][0], "yes", "West Bengal", "2025-26", "WBBSE", "Renewal"]),
            replay(client, [CASES["paragraphs"][0], "yes", "My friend’s child has 88% marks"]),
            replay(client, [CASES["paragraphs"][0], "yes", "My son might get 88% if he studies harder"]),
        ]
        old = json.loads((Path(__file__).parent.parent/"step19_9/speech.json").read_text(encoding="utf8"))
        stream = replay(client, [c["sent"] for c in old["post"]["voice"][0]["captures"][:5]])
    with Path(sys.argv[1]).open("x", encoding="utf8") as f:
        json.dump(dict(paragraphs=paragraphs, probes=probes, controls=controls, transcript=stream, simulated=len(calls)), f, ensure_ascii=False, indent=1)
    print([r[0]["route"] for r in paragraphs])
