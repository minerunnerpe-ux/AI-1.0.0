"""Thread-safe SQLite persistence: user facts and the inner journal.

The connection uses WAL mode and a lock so the listener thread, the reasoning
loop and the inner-life thread can all touch memory without corruption.
"""

from __future__ import annotations

import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path

from logger import get_logger

_SCHEMA = """
CREATE TABLE IF NOT EXISTS user_facts (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS journal (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    entry TEXT NOT NULL
);
"""

_log = get_logger("memory")


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


class MemoryStore:
    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.executescript(_SCHEMA)
        self._conn.commit()
        _log.info("memory opened at %s", db_path)

    def remember_fact(self, key: str, value: str) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO user_facts (key, value, updated_at) VALUES (?, ?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value, "
                "updated_at = excluded.updated_at",
                (key.strip().lower(), value.strip(), _utc_now()),
            )
            self._conn.commit()

    def recall_fact(self, key: str) -> str | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT value FROM user_facts WHERE key = ?", (key.strip().lower(),)
            ).fetchone()
        return row[0] if row else None

    def get_facts(self) -> dict[str, str]:
        with self._lock:
            rows = self._conn.execute("SELECT key, value FROM user_facts").fetchall()
        return {key: value for key, value in rows}

    def add_journal_entry(self, entry: str) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO journal (created_at, entry) VALUES (?, ?)",
                (_utc_now(), entry.strip()),
            )
            self._conn.commit()

    def recent_journal(self, limit: int = 5) -> list[tuple[str, str]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT created_at, entry FROM journal ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [(created_at, entry) for created_at, entry in reversed(rows)]

    def journal_size(self) -> int:
        with self._lock:
            row = self._conn.execute("SELECT COUNT(*) FROM journal").fetchone()
        return int(row[0])

    def close(self) -> None:
        with self._lock:
            self._conn.close()
