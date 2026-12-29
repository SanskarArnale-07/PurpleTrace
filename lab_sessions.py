"""Local session records for a single lab directory."""

import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

from lab_safety import require_confirmation


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@contextmanager
def session_db(config: Path):
    with closing(sqlite3.connect(config.with_name("lab.sqlite3"))) as db:
        db.row_factory = sqlite3.Row
        with db:
            db.execute("""CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY,
                settings TEXT NOT NULL,
                started TEXT NOT NULL,
                stopped TEXT
            )""")
            # Every active row would have the same key, so only one can exist.
            db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS one_active
                          ON sessions ((1)) WHERE stopped IS NULL""")
            yield db


def start_session(config: Path) -> int:
    with session_db(config) as db:
        db.execute("BEGIN IMMEDIATE")
        settings = require_confirmation(config)
        if db.execute("SELECT id FROM sessions WHERE stopped IS NULL").fetchone():
            raise ValueError("A session is already active. Run lab session stop first.")
        cursor = db.execute(
            "INSERT INTO sessions (settings, started) VALUES (?, ?)",
            (settings.model_dump_json(), utc_now()),
        )
        return cursor.lastrowid


def stop_session(config: Path) -> int:
    with session_db(config) as db:
        db.execute("BEGIN IMMEDIATE")
        active = db.execute("SELECT id FROM sessions WHERE stopped IS NULL").fetchone()
        if active is None:
            raise ValueError("No active session.")
        db.execute("UPDATE sessions SET stopped = ? WHERE id = ?", (utc_now(), active["id"]))
        return active["id"]


def session_history(config: Path) -> list[sqlite3.Row]:
    with session_db(config) as db:
        return db.execute("SELECT * FROM sessions ORDER BY id DESC").fetchall()
