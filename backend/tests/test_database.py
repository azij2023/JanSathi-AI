"""Synthetic database invariants. Every path is under pytest's temporary directory."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4
import sqlite3

import pytest

from backend.database.connection import transaction
from backend.database.migrations import MIGRATIONS, MigrationError, migrate
from backend.database.schemas import InvalidProgress, RevisionConflict, SavedUnavailable
from backend.database.session_repository import SQLiteSessions
from backend.workflow.state import Session, Turn


@pytest.fixture
def store(tmp_path):
    return SQLiteSessions(tmp_path / "private" / "progress.db")


@pytest.fixture
def state():
    return Session(session_id=uuid4(), turn_id=5, preferred_language="hi", current_stage="confirmation",
                   collected_facts={"education_level": "कक्षा ११", "marks_percentage": 0,
                                    "income_amount": Decimal("1234.5600"), "income_approximate": False},
                   confirmed_facts={"marks_percentage"}, uncertain_facts={"income_amount"},
                   fact_provenance={"marks_percentage": 3}, conflicting_facts={"income_amount": {
                       "income_amount": Decimal("4567.8900")}},
                   document_statuses={"marksheet": "available", "income certificate": "expired"},
                   pending_field="income_amount", pending_question="PRIVATE QUESTION",
                   correction_history=[("income_amount", 91234, 1234, 4)])


def test_migrations_order_and_idempotence(store):
    path = store.path
    assert not path.exists()
    migrate(path, MIGRATIONS[:1])
    with transaction(path, write=True) as db:
        db.execute("CREATE TABLE existing (v INTEGER)")
        db.execute("INSERT INTO existing VALUES(7)")
    migrate(path)
    migrate(path)
    with transaction(path) as db:
        assert db.execute("SELECT v FROM existing").fetchone()[0] == 7
        assert [r[0] for r in db.execute("SELECT version FROM schema_migrations ORDER BY version")] == [1, 2]
        assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert db.execute("PRAGMA busy_timeout").fetchone()[0] > 0
        assert {"owned_recent", "expiry"} <= {r[1] for r in db.execute("PRAGMA index_list(sessions)")}
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO citizen_facts VALUES ('orphan','a','0',1,NULL)")


def test_rollback_and_future_schema(store):
    migrate(store.path)
    with pytest.raises(sqlite3.Error):
        migrate(store.path, (*MIGRATIONS, ("CREATE TABLE partial(v)", "BROKEN SQL")))
    with transaction(store.path, write=True) as db:
        assert not db.execute("SELECT 1 FROM sqlite_master WHERE name='partial'").fetchone()
        assert db.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0] == 2
        db.execute("INSERT INTO schema_migrations VALUES(3,'future')")
    with pytest.raises(MigrationError):
        migrate(store.path)


def test_unknown_database_not_replaced(tmp_path):
    path = tmp_path / "other.db"
    with transaction(path, initialize=True) as db:
        db.execute("CREATE TABLE unrelated (x INTEGER)")
        db.execute("INSERT INTO unrelated VALUES (42)")
    with pytest.raises(MigrationError):
        migrate(path)
    with transaction(path) as db:
        assert db.execute("SELECT x FROM unrelated").fetchone()[0] == 42


def test_consent_and_typed_roundtrip(store, state):
    for denied in (False, 1, "true", None):
        with pytest.raises(SavedUnavailable):
            store.save_progress("owner", state, consent=denied)
    assert not store.path.exists()
    info = store.save_progress("owner", state, consent=True)
    assert info.revision == 1 and info.expires_at - info.updated_at == timedelta(days=7)
    saved = SQLiteSessions(store.path).load_saved_session("owner", state.session_id).state
    assert saved.collected_facts == state.collected_facts
    assert type(saved.collected_facts["marks_percentage"]) is int
    assert saved.collected_facts["income_approximate"] is False
    assert str(saved.collected_facts["income_amount"]) == "1234.5600"
    assert saved.conflicting_facts == state.conflicting_facts
    assert saved.document_statuses == state.document_statuses
    assert saved.uncertain_facts == state.uncertain_facts and saved.confirmed_facts == state.confirmed_facts
    assert saved.fact_provenance == state.fact_provenance
    assert saved.pending_field == "income_amount" and not saved.pending_question
    assert not saved.correction_history
    with pytest.raises(RevisionConflict):
        store.save_progress("owner", state, consent=True)


@pytest.mark.parametrize("status", ["available", "pending", "expired", "unknown", "missing"])
def test_observation_time_and_confirmation(store, state, status):
    state.document_statuses["marksheet"] = status
    saved = store.save_progress("a", state, consent=True)
    store.update_session("a", state, 1)
    with transaction(store.path) as db:
        doc = db.execute("SELECT * FROM document_observations WHERE name='marksheet'").fetchone()
        assert doc["status"] == status and doc["confirmed"] == (status != "unknown")
        assert datetime.fromisoformat(doc["updated_at"]) == saved.updated_at


def test_private_text_excluded_from_all_tables_and_audit(store, state):
    turn = Turn(**state.model_dump(), current_message="DO NOT KEEP THIS TRANSCRIPT",
                assistant_response="PRIVATE REPLY", incoming={"temporary": "PRIVATE INPUT"})
    store.save_progress("a", turn.snapshot(), consent=True)
    store.update_session("a", turn.snapshot(), 1, changed={"income_amount"}, outcome="confirmation")
    with transaction(store.path) as db:
        text = "\n".join(db.iterdump())
        assert not any(s in text for s in ("PRIVATE", "TRANSCRIPT", "91234", "raw_audio", "current_message"))
        events = [dict(r) for r in db.execute("SELECT * FROM workflow_events")]
        assert len(events) == 2 and "income_amount" in events[-1]["changed_fields"]
        assert "1234.5600" not in repr(events)


def test_owner_isolation_and_bound_parameters(store, state):
    sid = state.session_id
    store.save_progress("a", state, consent=True)
    second = state.model_copy(update={"session_id": uuid4()})
    store.save_progress("b", second, consent=True)
    assert [r.session_id for r in store.list_owned_sessions("a")] == [sid]
    for owner in ("b", "' OR 1=1 --"):
        with pytest.raises(SavedUnavailable):
            store.load_saved_session(owner, sid)
        with pytest.raises(SavedUnavailable):
            store.update_session(owner, state, 1)
        assert not store.delete_session(owner, sid)
    assert store.delete_session("a", sid)
    assert not store.delete_session("a", sid)
    assert store.load_saved_session("b", second.session_id).state.preferred_language == "hi"
    with pytest.raises(SavedUnavailable):
        store.update_session("a", state, 1)


def test_fixed_expiry_and_sweep(store, state):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    store = SQLiteSessions(store.path, days=2, clock=lambda: start)
    first = store.save_progress("a", state, consent=True)
    start += timedelta(hours=47)
    assert store.update_session("a", state, 1).expires_at == first.expires_at
    start += timedelta(hours=1)
    assert store.list_owned_sessions("a") == []
    with pytest.raises(SavedUnavailable):
        store.load_saved_session("a", state.session_id)
    with pytest.raises(SavedUnavailable):
        store.update_session("a", state, 2)
    assert store.expire_sessions() == 1 and store.expire_sessions() == 0
    with transaction(store.path) as db:
        assert not db.execute("SELECT * FROM citizen_facts").fetchall()
        assert not db.execute("SELECT * FROM workflow_events").fetchall()


def test_atomic_rollback_on_final_event_failure(store, state):
    store.save_progress("a", state, consent=True)
    with transaction(store.path, write=True) as db:
        db.execute("""CREATE TRIGGER reject_event BEFORE INSERT ON workflow_events
                    BEGIN SELECT RAISE(ABORT,'simulated failure'); END""")
    state.collected_facts.clear()
    state.document_statuses.clear()
    with pytest.raises(sqlite3.IntegrityError):
        store.update_session("a", state, 1)
    saved = store.load_saved_session("a", state.session_id)
    assert saved.info.revision == 1 and saved.state.collected_facts["marks_percentage"] == 0
    assert saved.state.document_statuses["marksheet"] == "available"


def test_concurrent_compare_and_swap(store, state):
    store.save_progress("a", state, consent=True)

    def attempt(mark):
        copy = state.model_copy(deep=True)
        copy.collected_facts["marks_percentage"] = mark
        try:
            store.update_session("a", copy, 1)
            return mark
        except RevisionConflict:
            return None

    with ThreadPoolExecutor(max_workers=4) as pool:
        winners = list(filter(None, pool.map(attempt, range(61, 65))))
    assert len(winners) == 1
    assert store.load_saved_session("a", state.session_id).state.collected_facts["marks_percentage"] == winners[0]


@pytest.mark.parametrize("damage", [
    "UPDATE sessions SET context_json='broken'",
    "UPDATE sessions SET workflow_schema_version=99",
    "UPDATE citizen_facts SET value_json='null'",
    "UPDATE citizen_facts SET value_json='true' WHERE field='income_amount'",
    "UPDATE citizen_facts SET field='unexpected' WHERE field='income_amount'",
])
def test_corrupt_input_fails_closed(store, state, damage):
    store.save_progress("a", state, consent=True)
    with transaction(store.path, write=True) as db:
        db.execute(damage)
    with pytest.raises(InvalidProgress):
        store.load_saved_session("a", state.session_id)
