"""Repositories — the only place that knows SQL for the domain tables.

Each takes a Database connection (connection-as-identity; no `user_id`). Rows map to/from
the a_interfaces dataclasses; JSON columns (lists) are (de)serialized here.
"""
from __future__ import annotations

import json
import sqlite3

from src.a_interfaces.data_classes import (
    Axis,
    Bull,
    MemoryItem,
    Provenance,
    Score,
)
from src.c_data.database import Database


def _json_list(value: str | None) -> tuple:
    return tuple(json.loads(value)) if value else ()


class BullRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def upsert(self, bull: Bull) -> None:
        self._db.execute(
            """
            INSERT INTO bulls (id, display_name, is_self, is_media_less, has_form_data,
                               race, notes, rank_prior, breeding_score)
            VALUES (?,?,?,?,?,?,?,?,?)
            ON CONFLICT(id) DO UPDATE SET
                display_name=excluded.display_name,
                is_self=excluded.is_self,
                is_media_less=excluded.is_media_less,
                has_form_data=excluded.has_form_data,
                race=COALESCE(excluded.race, bulls.race),
                notes=COALESCE(excluded.notes, bulls.notes),
                rank_prior=COALESCE(excluded.rank_prior, bulls.rank_prior)
            """,
            (bull.id, bull.display_name, int(bull.is_self), int(bull.is_media_less),
             int(bull.has_form_data), bull.race, bull.notes, bull.rank_prior, bull.breeding_score),
        )

    def set_breeding_score(self, bull_id: str, score: float) -> None:
        self._db.execute("UPDATE bulls SET breeding_score=? WHERE id=?", (score, bull_id))

    def set_rank_prior(self, bull_id: str, rank_prior: int) -> None:
        self._db.execute("UPDATE bulls SET rank_prior=? WHERE id=?", (rank_prior, bull_id))

    def get(self, bull_id: str) -> Bull | None:
        row = self._db.query_one("SELECT * FROM bulls WHERE id=?", (bull_id,))
        return self._row(row) if row else None

    def list(self) -> list[Bull]:
        return [self._row(r) for r in self._db.query("SELECT * FROM bulls")]

    @staticmethod
    def _row(r: sqlite3.Row) -> Bull:
        return Bull(
            id=r["id"], display_name=r["display_name"], is_self=bool(r["is_self"]),
            is_media_less=bool(r["is_media_less"]), has_form_data=bool(r["has_form_data"]),
            race=r["race"], notes=r["notes"], rank_prior=r["rank_prior"],
            breeding_score=r["breeding_score"],
        )


class ScoreRepository:
    def __init__(self, db: Database) -> None:
        self._db = db

    def upsert(self, s: Score) -> None:
        self._db.execute(
            """
            INSERT INTO scores (bull_id, axis, value, provenance) VALUES (?,?,?,?)
            ON CONFLICT(bull_id, axis, provenance) DO UPDATE SET value=excluded.value
            """,
            (s.bull_id, s.axis.value, s.value, s.provenance.value),
        )

    def list_for(self, bull_id: str) -> list[Score]:
        rows = self._db.query("SELECT * FROM scores WHERE bull_id=?", (bull_id,))
        return [Score(id=r["id"], bull_id=r["bull_id"], axis=Axis(r["axis"]),
                      value=r["value"], provenance=Provenance(r["provenance"])) for r in rows]


class CreditRepository:
    """The rigged-against-you credit economy. Balance = the latest ledger row."""

    def __init__(self, db: Database) -> None:
        self._db = db

    def balance(self) -> int:
        r = self._db.query_one("SELECT balance FROM credit_ledger ORDER BY id DESC LIMIT 1")
        return int(r["balance"]) if r else 0

    def apply(self, delta: int, reason: str) -> int:
        """Append a ledger entry; return the new balance (never below zero)."""
        new_balance = max(0, self.balance() + int(delta))
        self._db.execute(
            "INSERT INTO credit_ledger (ts, delta, reason, balance) VALUES (datetime('now'),?,?,?)",
            (int(delta), reason, new_balance),
        )
        return new_balance

    def grubstake(self, amount: int) -> int:
        """Seed the starting balance once (no-op if there's already any history)."""
        if self._db.query_one("SELECT 1 FROM credit_ledger LIMIT 1"):
            return self.balance()
        return self.apply(amount, "grubstake")

    def history(self, limit: int = 50) -> list[tuple[int, str, int]]:
        rows = self._db.query(
            "SELECT delta, reason, balance FROM credit_ledger ORDER BY id DESC LIMIT ?", (limit,)
        )
        return [(r["delta"], r["reason"], r["balance"]) for r in rows]


class MemoryRepository:
    """The Guide's cross-session learning about the user."""

    def __init__(self, db: Database) -> None:
        self._db = db

    def upsert(self, key: str, value: str, weight: float = 1.0) -> None:
        self._db.execute(
            """
            INSERT INTO memory (key, value, weight, updated_at)
            VALUES (?,?,?, datetime('now'))
            ON CONFLICT(key) DO UPDATE SET
                value=excluded.value, weight=excluded.weight, updated_at=datetime('now')
            """,
            (key, value, weight),
        )

    def top(self, limit: int = 8) -> list[MemoryItem]:
        rows = self._db.query(
            "SELECT * FROM memory ORDER BY weight DESC, updated_at DESC LIMIT ?", (limit,)
        )
        return [MemoryItem(id=r["id"], key=r["key"], value=r["value"], weight=r["weight"])
                for r in rows]

    def get(self, key: str) -> str | None:
        r = self._db.query_one("SELECT value FROM memory WHERE key=?", (key,))
        return r["value"] if r else None

    def get_int(self, key: str) -> int:
        r = self._db.query_one("SELECT value FROM memory WHERE key=?", (key,))
        try:
            return int(r["value"]) if r else 0
        except (TypeError, ValueError):
            return 0

    def bump(self, key: str, amount: int = 1) -> int:
        """Increment an under-the-hood counter."""
        new = self.get_int(key) + amount
        self.upsert(key, str(new), weight=0.0) # weight 0 = a counter, not a Guide memory
        return new

    def prefixed(self, prefix: str) -> dict[str, int]:
        """All integer counters whose key starts with ``prefix`` (e.g. 'win:mode:', 'land:beat:').
        The self-learning loop reads these to see what lands."""
        rows = self._db.query("SELECT key, value FROM memory WHERE key LIKE ?", (prefix + "%",))
        out: dict[str, int] = {}
        for r in rows:
            try:
                out[r["key"]] = int(r["value"])
            except (TypeError, ValueError):
                continue
        return out
