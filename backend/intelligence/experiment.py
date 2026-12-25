"""One fail-closed experiment per OS account, independent of session storage."""
import hashlib
import json
from pathlib import Path
import sqlite3
import time

from backend import config

MODEL = "openai/gpt-oss-20b"
LEDGER = Path.home() / ".jansathi" / "step1992.sqlite3"
RESERVE = 6000
_inventory = json.loads(Path(__file__).with_name("synthetic.json").read_text(encoding="utf8"))
EXAMPLE = _inventory[0]
ALLOWED = frozenset(_inventory)


class Blocked(Exception):
    pass


def configured():
    return bool(config.APP_ENV == "development" and config.CITIZEN_SERVICE_MODE == "public"
                and config.CITIZEN_INTELLIGENCE_MODE == "groq_hybrid"
                and config.GROQ_FREE_VERIFIED and config.GROQ_API_KEY
                and config.GROQ_MODEL == MODEL and config.GROQ_FREE_RPM > 1
                and config.GROQ_FREE_TPM > RESERVE and capacity())


def capacity():
    import os
    limit = 19 if os.getenv("JANSATHI_VOICE_PILOT") == "reviewed" else 30
    return min(limit, config.GROQ_FREE_ATTEMPTS, config.GROQ_FREE_TOKENS // RESERVE)


def connect():
    LEDGER.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(LEDGER, timeout=1)
    db.execute("""CREATE TABLE IF NOT EXISTS attempts (
        id INTEGER PRIMARY KEY, scope TEXT, started REAL, result TEXT, ms INTEGER,
        input INTEGER, output INTEGER, reasoning INTEGER)""")
    # Append-only review of historical transport misclassification. The original
    # reservation always counts, with no update to its status or usage counters.
    db.execute("""CREATE TABLE IF NOT EXISTS output_reviews (
        attempt INTEGER PRIMARY KEY REFERENCES attempts(id), started REAL NOT NULL,
        http_status INTEGER NOT NULL CHECK(http_status=400),
        error_code TEXT NOT NULL CHECK(error_code='json_validate_failed'),
        evidence_digest TEXT NOT NULL)""")
    return db


def reserve(dispatch=True):
    if not configured():
        raise Blocked("disabled")
    scope = hashlib.sha256((MODEL + config.GROQ_API_KEY).encode()).hexdigest()
    db = connect()
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute("""
                SELECT a.scope, a.started,
                  CASE WHEN a.result='configuration' AND r.http_status=400
                       AND r.error_code='json_validate_failed' AND length(r.evidence_digest)=64
                       AND r.started=a.started THEN 'invalid' ELSE a.result END
                FROM attempts a LEFT JOIN output_reviews r ON a.id=r.attempt ORDER BY a.id
            """).fetchall()
            if any(key != scope or result not in ("ok", "invalid", "refusal", "timeout", "provider_error")
                   for key, _, result in rows):
                raise Blocked("paused")
            remaining = capacity() - len(rows)
            if remaining <= 0:
                raise Blocked("budget")
            if not dispatch:
                return remaining
            if rows and time.time() - rows[-1][1] < 61:
                raise Blocked("cooldown")
            return db.execute("INSERT INTO attempts(scope,started,result) VALUES(?,?,'reserved')",
                              (scope, time.time())).lastrowid
    finally:
        db.close()


def finish(ticket, result, ms, usage):
    db = connect()
    try:
        with db:
            db.execute("UPDATE attempts SET result=?,ms=?,input=?,output=?,reasoning=? WHERE id=?",
                       (result, ms, *usage, ticket))
    finally:
        db.close()


def status():
    try:
        return {"enabled": True, "remaining": reserve(False), "model": MODEL}
    except (Blocked, sqlite3.Error, OSError):
        return {"enabled": False}


def remaining_wait():
    import math
    with sqlite3.connect(LEDGER.as_uri() + "?mode=ro", uri=True) as db:
        last = db.execute("SELECT MAX(started) FROM attempts").fetchone()[0]
    return max(0, math.ceil(last + 61 - time.time())) if last else 0
