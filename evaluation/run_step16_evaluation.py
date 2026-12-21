"""Local SQLite timings only, using synthetic state and temporary databases."""
import asyncio
import json
from math import ceil
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from uuid import uuid4

from backend.database.session_repository import SQLiteSessions
from backend.workflow.service import Workflow
from backend.workflow.state import Session

OWNER = "synthetic-benchmark-reference"


def measure(samples, fn, *args, **kwargs):
    start = perf_counter_ns()
    value = fn(*args, **kwargs)
    samples.append((perf_counter_ns() - start) / 1e6)
    return value


def summary(samples):
    return dict(n=len(samples), median_ms=round(median(samples), 4),
                p95_ms=round(sorted(samples)[ceil(.95 * len(samples)) - 1], 4))


def synthetic():
    return Session(session_id=uuid4(), turn_id=3, preferred_language="hi",
                   collected_facts=dict(education_level="Class 11", income_amount=150000,
                                         income_period="annual", income_owner="family", marks_percentage=78),
                   document_statuses={"marksheet": "available", "income certificate": "missing"})


async def group(folder, count):
    path = folder / f"group-{count}.db"
    store = SQLiteSessions(path)
    store.initialize()
    workflow = Workflow(repository=store)
    samples = {k: [] for k in ("create_state", "save", "list", "load", "resume", "update", "delete")}
    sessions = []
    for _ in range(count):
        state = measure(samples["create_state"], synthetic)
        measure(samples["save"], store.save_progress, OWNER, state, consent=True)
        sessions.append(state.session_id)
    for _ in range(20):
        assert len(measure(samples["list"], store.list_owned_sessions, OWNER)) == count
    for sid in sessions:
        saved = measure(samples["load"], store.load_saved_session, OWNER, sid)
        start = perf_counter_ns()
        restored = await workflow.resume(OWNER, sid)
        samples["resume"].append((perf_counter_ns() - start) / 1e6)
        saved.state.turn_id += 1
        saved.state.document_statuses["income certificate"] = "available"
        updated = measure(samples["update"], store.update_session, OWNER, saved.state, restored.revision,
                          changed={"document_statuses"})
        assert updated.revision == 3
    size = sum(f.stat().st_size for f in folder.glob(path.name + "*"))
    for sid in sessions:
        assert measure(samples["delete"], store.delete_session, OWNER, sid)
    return dict(sessions=count, bytes_before_delete=size, **{k: summary(v) for k, v in samples.items()})


async def main():
    with TemporaryDirectory() as td:
        folder = Path(td)
        init = []
        for i in range(20):
            measure(init, SQLiteSessions(folder / f"init-{i}.db").initialize)
        result = {"scope": "Local synthetic sessions, SQLite, no inference", "initialize": summary(init), "groups": []}
        for n in (10, 100, 1000):
            row = await group(folder, n)
            print(row, flush=True)
            result["groups"].append(row)
    Path(__file__).with_name("step16_persistence_results.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    asyncio.run(main())
