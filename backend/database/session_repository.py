"""SQLite is authoritative for saved sessions. No connection spans a workflow turn."""
import json
import sqlite3
from pathlib import Path
from threading import Lock

from backend import config
from . import retention, serializers
from .connection import transaction
from .migrations import migrate
from .schemas import InvalidProgress, RevisionConflict, SavedUnavailable


class SQLiteSessions:
    def __init__(self, path, *, development=False, days=None, clock=retention.now):
        self.path = Path(path).resolve()
        self.scope = "demo" if development else "public"
        self.days = days or config.SAVED_SESSION_RETENTION_DAYS
        self.clock = clock
        self._initialized = False
        self._lock = Lock()

    def initialize(self):
        with self._lock:
            if not self._initialized:
                migrate(self.path)
                self._initialized = True

    def _transaction(self, write=False):
        self.initialize()
        return transaction(self.path, write=write)

    def _authorized(self, row):
        if self.scope == "demo":
            return True
        try:
            scope = json.loads(row["context_json"]).get("service_scope")
        except (ValueError, AttributeError):
            raise InvalidProgress from None
        # Only pre-F.1 records with an explicit public mode have certain provenance.
        public = config.CITIZEN_SERVICE_MODE == "public"
        if row["knowledge_mode"] == "public":
            return public and scope in (None, "public")
        return not public and scope == "competition"

    def _owned(self, db, owner, sid):
        row = db.execute("""SELECT * FROM sessions WHERE session_id=? AND owner_reference=?
                         AND scope=? AND expires_at>?""",
                         (str(sid), owner, self.scope, retention.stamp(self.clock()))).fetchone()
        if not row or not owner or not self._authorized(row):
            raise SavedUnavailable
        return row

    def contains(self, sid):
        if not self.path.exists():
            return False
        with self._transaction() as db:
            return db.execute("SELECT 1 FROM sessions WHERE session_id=?", (str(sid),)).fetchone() is not None

    def load_saved_session(self, owner, sid):
        with self._transaction() as db:
            return serializers.restore_workflow_state(db, self._owned(db, owner, sid))

    def list_owned_sessions(self, owner):
        with self._transaction() as db:
            rows = db.execute("""SELECT session_id,preferred_language,updated_at,expires_at,revision,knowledge_mode,context_json FROM sessions
                               WHERE owner_reference=? AND scope=? AND expires_at>? ORDER BY updated_at DESC,session_id""",
                              (owner, self.scope, retention.stamp(self.clock())))
            return [serializers.info({k: r[k] for k in ("session_id", "preferred_language",
                                      "updated_at", "expires_at", "revision")})
                    for r in rows if self._authorized(r)]

    def save_progress(self, owner, state, *, consent):
        if consent is not True or not owner or not state.turn_id:
            raise SavedUnavailable
        return self._write(owner, state, None, "save", (), "explicit", "saved")

    def update_session(self, owner, state, revision, *, event="turn", changed=(), route="workflow", outcome="ok"):
        if not isinstance(revision, int) or revision < 1:
            raise RevisionConflict
        return self._write(owner, state, revision, event, changed, route, outcome)

    def _write(self, owner, state, revision, event, changed, route, outcome):
        if self.scope == "public" and ((state.knowledge_mode == "public") != (config.CITIZEN_SERVICE_MODE == "public")):
            raise SavedUnavailable
        sid = str(state.session_id)
        if self.scope == "public" and (state.knowledge_pack_id or state.selected_service_id) and (
            state.knowledge_mode != "approved" or state.document_checklist and state.document_checklist.fictional
        ):
            raise SavedUnavailable
        with self._transaction(write=True) as db:
            created = self.clock()
            timestamp = retention.stamp(created)
            values = serializers.columns(state)
            if revision is None:
                try:
                    db.execute("""INSERT INTO sessions
                        (session_id,owner_reference,scope,consent,revision,created_at,updated_at,expires_at,
                         preferred_language,selected_service_id,current_stage,previous_stage,workflow_status,
                         pending_field,knowledge_pack_id,knowledge_version,knowledge_mode,workflow_schema_version,context_json)
                        VALUES (?,?,?,1,1,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (sid, owner, self.scope, timestamp, timestamp, retention.deadline(created, self.days), *values))
                except sqlite3.IntegrityError:
                    raise RevisionConflict from None
            else:
                self._owned(db, owner, sid)
                changed_rows = db.execute("""UPDATE sessions SET preferred_language=?, selected_service_id=?,
                    current_stage=?, previous_stage=?, workflow_status=?, pending_field=?, knowledge_pack_id=?,
                    knowledge_version=?, knowledge_mode=?, workflow_schema_version=?, context_json=?,
                    updated_at=?, revision=revision+1 WHERE session_id=? AND owner_reference=? AND scope=?
                    AND revision=? AND expires_at>?""", (*values, timestamp, sid, owner, self.scope, revision, timestamp))
                if changed_rows.rowcount != 1:
                    raise RevisionConflict
            serializers.write_children(db, state, timestamp)
            info = serializers.info(self._owned(db, owner, sid))
            db.execute("INSERT INTO workflow_events VALUES (?,?,?,?,?,?,?,?,?)", (
                sid, info.revision, event, timestamp, state.current_stage, json.dumps(sorted(changed)),
                state.knowledge_pack_version, route, outcome))
            return info

    def detach(self, owner, sid, revision):
        # Invalidate in-flight turns without deleting the saved application.
        with self._transaction(write=True) as db:
            try:
                self._owned(db, owner, sid)
            except SavedUnavailable:
                return False
            db.execute("""UPDATE sessions SET revision=revision+1 WHERE session_id=?
                          AND owner_reference=? AND scope=? AND revision=?""", (str(sid), owner, self.scope, revision))

    def delete_session(self, owner, sid):
        with self._transaction(write=True) as db:
            try:
                self._owned(db, owner, sid)
            except SavedUnavailable:
                return False
            return db.execute("DELETE FROM sessions WHERE session_id=? AND owner_reference=? AND scope=?",
                              (str(sid), owner, self.scope)).rowcount == 1

    def expire_sessions(self):
        if not self.path.exists():
            return 0
        with self._transaction(write=True) as db:
            return db.execute("DELETE FROM sessions WHERE expires_at<=?", (retention.stamp(self.clock()),)).rowcount
