"""Thin SQLite wrapper. Applies its migration list on open; the connection IS the scope.

One connection per Database, guarded by a lock (Flask dev server is multi-threaded).
`sqlite3.Row` gives dict-like rows. Foreign keys on. WAL for concurrent reads.

Migrations are crash-atomic: each runs with its `schema_version` bump in ONE explicit
transaction, so a crash or SQL error mid-migration rolls the whole thing back (no half-
applied schema, no orphaned version) and re-open re-runs it cleanly. `ADD COLUMN` is also
guarded against an already-present column, so a DB left half-migrated by an OLDER runner
heals on the next open. Convention (from migrations.py): one statement per `;`, additive
CREATE/ALTER, no triggers — so the splitter never breaks inside a statement body.
"""
from __future__ import annotations

import re
import sqlite3
import threading
from collections.abc import Iterator, Sequence
from pathlib import Path
from typing import Any

_BUSY_TIMEOUT_MS = 5000

# ALTER TABLE <table> ADD [COLUMN] <col> ... — the one non-idempotent shape our migrations emit.
_ADD_COLUMN_RE = re.compile(r"^\s*ALTER\s+TABLE\s+(\w+)\s+ADD\s+(?:COLUMN\s+)?(\w+)", re.IGNORECASE)


def _statements(script: str) -> Iterator[str]:
    """Yield the individual statements in a migration script, split at the semicolons SQLite
    considers complete (so semicolons inside comments/string literals don't split). Our
    migrations are one statement per terminator, so each yield is exactly one statement."""
    buf = ""
    for line in script.splitlines(keepends=True):
        buf += line
        if buf.strip() and sqlite3.complete_statement(buf):
            yield buf.strip()
            buf = ""
    if buf.strip():
        yield buf.strip()


class Database:
    def __init__(self, path: str | Path, migrations: Sequence[str]) -> None:
        self._path = str(path)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(self._path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON;")
        self._conn.execute("PRAGMA journal_mode = WAL;")
        self._conn.execute(f"PRAGMA busy_timeout = {_BUSY_TIMEOUT_MS};")
        self._apply_migrations(migrations)

    @property
    def path(self) -> str:
        return self._path

    def _apply_migrations(self, migrations: Sequence[str]) -> None:
        with self._lock:
            self._conn.execute(
                "CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL);"
            )
            self._conn.commit()
            row = self._conn.execute("SELECT MAX(version) AS v FROM schema_version;").fetchone()
            current = row["v"] if row and row["v"] is not None else 0
            for i, sql in enumerate(migrations, start=1):
                if i <= current:
                    continue
                self._apply_one(i, sql)

    def _apply_one(self, version: int, sql: str) -> None:
        """Apply one migration + its version bump atomically. On any failure the explicit
        ROLLBACK leaves the schema (and version) exactly as before the migration.

        Every statement here goes through the RAW `self._conn.execute` — NOT `self.execute`,
        which commits after each call and would prematurely end this open transaction (a
        half-applied migration on the next failure = the corruption this method prevents)."""
        self._conn.execute("BEGIN;")
        try:
            for stmt in _statements(sql):
                if self._column_already_added(stmt):
                    continue
                self._conn.execute(stmt)
            self._conn.execute("INSERT INTO schema_version (version) VALUES (?);", (version,))
        except Exception:
            self._conn.execute("ROLLBACK;")
            raise
        self._conn.execute("COMMIT;")

    def _column_already_added(self, stmt: str) -> bool:
        """True if `stmt` is an `ALTER TABLE ... ADD COLUMN` for a column that already exists —
        making the add idempotent (heals a DB the old non-atomic runner left half-applied).
        The PRAGMA read is raw `self._conn.execute` so it doesn't commit the open migration."""
        m = _ADD_COLUMN_RE.match(stmt)
        if not m:
            return False
        table, column = m.group(1), m.group(2)
        existing = {r["name"] for r in self._conn.execute(f"PRAGMA table_info({table});")}
        return column in existing

    def execute(self, sql: str, params: Sequence[Any] = ()) -> sqlite3.Cursor:
        with self._lock:
            cur = self._conn.execute(sql, params)
            self._conn.commit()
            return cur

    def executemany(self, sql: str, seq_of_params) -> sqlite3.Cursor:
        """Bulk write in ONE transaction (e.g. loading the 108k-row star index) — a single commit
        instead of one per row."""
        with self._lock:
            cur = self._conn.executemany(sql, seq_of_params)
            self._conn.commit()
            return cur

    def query(self, sql: str, params: Sequence[Any] = ()) -> list[sqlite3.Row]:
        with self._lock:
            return self._conn.execute(sql, params).fetchall()

    def query_one(self, sql: str, params: Sequence[Any] = ()) -> sqlite3.Row | None:
        with self._lock:
            return self._conn.execute(sql, params).fetchone()

    def close(self) -> None:
        with self._lock:
            self._conn.close()
