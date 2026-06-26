"""Filesystem roots.

Everything the app stores lives INSIDE the project so deleting the folder leaves nothing
behind (privacy):
  * APP DATA root — data/ (shared.db + profiles/<name>/save.db).
"""
from __future__ import annotations

from pathlib import Path


def app_data_root() -> Path:
    """All app state (shared.db + profiles/) — kept inside the project (data/) so a single
    folder delete removes everything. Gitignored."""
    return project_root() / "data"


def project_root() -> Path:
    """The workspace root — parent of the `src` package."""
    return Path(__file__).resolve().parents[2]
