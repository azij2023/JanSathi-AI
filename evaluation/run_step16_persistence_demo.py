"""Offline fictional restart and expiry exercise. All files live in a temporary directory."""
import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from backend.database.connection import transaction
from backend.database.schemas import SavedUnavailable
from backend.database.session_repository import SQLiteSessions
from backend.knowledge import graph_builder
from backend.knowledge.loader import load_knowledge_pack
from backend.workflow.service import Workflow
from evaluation.run_step15_document_demo import A, environment


async def exercise(path):
    time = [datetime(2026, 1, 1, tzinfo=timezone.utc)]
    owner = "synthetic-browser-reference"

    def restart():
        return Workflow(development=True, repository=SQLiteSessions(
            path, development=True, clock=lambda: time[0], days=7))

    async def denied(w, key, sid):
        try:
            await w.resume(key, sid)
        except SavedUnavailable:
            return True
        raise AssertionError("Unexpected access")

    w = restart()
    first = await w.run(owner, "My son is in Class 11, scored 78 percent and our annual family income is 150000.",
                        service_id=A)
    sid = first.session_id
    await w.run(owner, "enrolled", sid=sid)
    await w.run(owner, "I have identity proof and marksheet.", sid=sid)
    last = await w.run(owner, "I have bank proof and admission certificate but no income certificate.", sid=sid)
    assert not path.exists() and last.document_statuses["income certificate"] == "missing"
    print("1–3 Temporary session, structured facts and five reports. No database created.")
    saved = await w.save_progress(owner, sid, consent=True)
    assert saved.revision == 1 and sid not in w.memory.entries
    print("4–5 Explicit consent. Saved with revision 1.")
    w = restart()
    restored = await w.resume(owner, sid)
    assert "4/5" in restored.summary and "Class 11" in restored.summary
    print("6–7 New workflow service. Authorized resume restored facts and readiness 4/5.")
    correction = await w.run(owner, "Actually, mujhe income certificate mil gaya hai.", "hinglish", sid,
                             revision=restored.revision)
    assert correction.document_checklist.readiness.document_readiness.numerator == 5
    with transaction(path) as db:
        score = db.execute("SELECT numerator,denominator FROM readiness_snapshots WHERE metric='document_readiness'").fetchone()
        assert tuple(score) == (5, 5)
    print("8–10 Income proof received. Recalculated and atomically saved 5/5 at revision 3.")
    assert await w.delete_saved(owner, sid) and await denied(w, owner, sid)
    print("11–12 Deleted. Resume unavailable.")
    second = await w.run(owner, "I have a marksheet.", service_id=A)
    await w.save_progress(owner, second.session_id, consent=True)
    time[0] += timedelta(days=7)
    assert await denied(w, owner, second.session_id)
    assert w.repository.expire_sessions() == 1
    print("13 Exact seven-day boundary rejected before cleanup. One expired record removed.")
    third = await w.run(owner, "I have a marksheet.", service_id=A)
    await w.save_progress(owner, third.session_id, consent=True)
    assert await denied(w, "other-browser", third.session_id)
    print("14 Other browser rejected.")
    pack = load_knowledge_pack("demo").pack
    pack.manifest.version = "1.0.1"
    with patch.object(graph_builder, "_cached", return_value=graph_builder.build_knowledge_graph(pack)):
        fresh = await w.resume(owner, third.session_id)
        row = w.repository.load_saved_session(owner, third.session_id)
        assert fresh.reassessed and row.state.knowledge_pack_version == "1.0.1"
        assert row.state.document_statuses["marksheet"] == "available"
        print("15 Changed fictional pack version. Reassessed and preserved the reported marksheet.")


if __name__ == "__main__":
    print("FICTIONAL SYNTHETIC DEMO ONLY")
    with TemporaryDirectory() as folder, environment():
        asyncio.run(exercise(Path(folder) / "demo.db"))
