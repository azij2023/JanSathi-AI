"""Immutable, ordered DDL. Avoid executescript's implicit transaction commit."""
from pathlib import Path

from backend import config
from .connection import transaction
from .retention import now, stamp

MIGRATIONS = (
    (
        """CREATE TABLE sessions (
            session_id TEXT PRIMARY KEY NOT NULL,
            owner_reference TEXT NOT NULL,
            scope TEXT NOT NULL CHECK(scope IN ('public','demo')),
            consent INTEGER NOT NULL CHECK(consent=1),
            preferred_language TEXT NOT NULL CHECK(preferred_language IN ('en','hi','hinglish')),
            selected_service_id TEXT,
            current_stage TEXT NOT NULL,
            previous_stage TEXT NOT NULL,
            workflow_status TEXT NOT NULL,
            pending_field TEXT NOT NULL,
            knowledge_pack_id TEXT NOT NULL,
            knowledge_version TEXT NOT NULL,
            knowledge_mode TEXT NOT NULL,
            workflow_schema_version INTEGER NOT NULL,
            revision INTEGER NOT NULL CHECK(revision>0),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            context_json TEXT NOT NULL
        )""",
        "CREATE INDEX owned_recent ON sessions(owner_reference, scope, updated_at DESC)",
        "CREATE INDEX expiry ON sessions(expires_at)",
        """CREATE TABLE citizen_facts (
            session_id TEXT NOT NULL REFERENCES sessions ON DELETE CASCADE,
            field TEXT NOT NULL, value_json TEXT NOT NULL,
            confirmed INTEGER NOT NULL CHECK(confirmed IN (0,1)),
            source_turn INTEGER CHECK(source_turn>=0),
            PRIMARY KEY(session_id,field)
        )""",
        """CREATE TABLE document_observations (
            session_id TEXT NOT NULL REFERENCES sessions ON DELETE CASCADE,
            document_id TEXT NOT NULL, name TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('available','missing','expired','pending','unknown')),
            conflicting_status TEXT,
            confirmed INTEGER NOT NULL CHECK(confirmed IN (0,1)),
            updated_at TEXT NOT NULL,
            PRIMARY KEY(session_id,document_id), UNIQUE(session_id,name)
        )""",
    ),
    (
        """CREATE TABLE requirement_assessments (
            session_id TEXT NOT NULL REFERENCES sessions ON DELETE CASCADE,
            requirement_id TEXT NOT NULL, applicability TEXT NOT NULL, status TEXT NOT NULL,
            rule_ids TEXT NOT NULL, exception_ids TEXT NOT NULL, source_ids TEXT NOT NULL,
            assessed_at TEXT NOT NULL, PRIMARY KEY(session_id,requirement_id)
        )""",
        """CREATE TABLE readiness_snapshots (
            session_id TEXT NOT NULL REFERENCES sessions ON DELETE CASCADE,
            metric TEXT NOT NULL, numerator INTEGER NOT NULL CHECK(numerator>=0),
            denominator INTEGER NOT NULL CHECK(denominator>=numerator),
            unresolved INTEGER NOT NULL CHECK(unresolved>=0),
            status TEXT NOT NULL, assessed_at TEXT NOT NULL,
            PRIMARY KEY(session_id,metric)
        )""",
        """CREATE TABLE workflow_events (
            session_id TEXT NOT NULL REFERENCES sessions ON DELETE CASCADE,
            revision INTEGER NOT NULL, event_type TEXT NOT NULL,
            occurred_at TEXT NOT NULL, stage TEXT NOT NULL, changed_fields TEXT NOT NULL,
            knowledge_version TEXT NOT NULL, route TEXT NOT NULL, outcome TEXT NOT NULL,
            PRIMARY KEY(session_id,revision)
        )""",
    ),
)


class MigrationError(RuntimeError):
    pass


def migrate(path, migrations=MIGRATIONS):
    with transaction(Path(path).resolve(), write=True, initialize=True) as db:
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if tables and "schema_migrations" not in tables:
            raise MigrationError("Unrecognized database")
        db.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
                   version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)""")
        versions = [r[0] for r in db.execute("SELECT version FROM schema_migrations ORDER BY version")]
        if versions != list(range(1, len(versions) + 1)) or len(versions) > len(migrations):
            raise MigrationError("Unsupported database schema")
        for version, statements in enumerate(migrations, 1):
            if version <= len(versions):
                continue
            for statement in statements:
                db.execute(statement)
            db.execute("INSERT INTO schema_migrations VALUES (?,?)", (version, stamp(now())))


if __name__ == "__main__":
    migrate(config.DATABASE_PATH)
    print("Database schema ready", len(MIGRATIONS))
