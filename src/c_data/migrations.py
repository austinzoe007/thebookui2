"""Schema migrations (clean repo — portable content tables only).

Idempotent-friendly (CREATE TABLE IF NOT EXISTS), additive, one statement per element. Covers only
the content tables the games use.
"""
from __future__ import annotations

PROFILE_MIGRATIONS: list[str] = [
    """CREATE TABLE IF NOT EXISTS bulls (
        id TEXT PRIMARY KEY,
        display_name TEXT NOT NULL,
        is_self INTEGER NOT NULL DEFAULT 0,
        is_media_less INTEGER NOT NULL DEFAULT 0,
        has_form_data INTEGER NOT NULL DEFAULT 0,
        race TEXT,
        notes TEXT,
        rank_prior INTEGER,
        breeding_score REAL
    );""",
    """CREATE TABLE IF NOT EXISTS scores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bull_id TEXT NOT NULL REFERENCES bulls(id) ON DELETE CASCADE,
        axis TEXT NOT NULL,
        value REAL NOT NULL,
        provenance TEXT NOT NULL,
        UNIQUE(bull_id, axis, provenance)
    );""",
    """CREATE TABLE IF NOT EXISTS memory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        key TEXT UNIQUE NOT NULL,
        value TEXT NOT NULL,
        weight REAL NOT NULL DEFAULT 1.0,
        updated_at TEXT
    );""",
    """CREATE TABLE IF NOT EXISTS credit_ledger (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        delta INTEGER NOT NULL,
        reason TEXT NOT NULL,
        balance INTEGER NOT NULL
    );""",
]

SHARED_MIGRATIONS: list[str] = [
    """CREATE TABLE IF NOT EXISTS app_settings (
        key TEXT PRIMARY KEY,
        value TEXT
    );""",
    """CREATE TABLE IF NOT EXISTS credit_ledger (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        delta INTEGER NOT NULL,
        reason TEXT,
        balance INTEGER NOT NULL
    );""",
]

