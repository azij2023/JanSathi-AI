"""Short-lived connections owned by a single synchronous repository call."""
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from backend import config


@contextmanager
def transaction(path: Path, *, write=False, initialize=False, timeout_ms=None):
    timeout_ms = timeout_ms or config.DATABASE_BUSY_TIMEOUT_MS
    if initialize:
        path.parent.mkdir(parents=True, exist_ok=True)
    target = path.as_uri() + ("?mode=rwc" if initialize else "?mode=rw")
    with closing(sqlite3.connect(target, uri=True, isolation_level=None, timeout=timeout_ms / 1000)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        if initialize:
            db.execute("PRAGMA journal_mode=WAL")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        try:
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
