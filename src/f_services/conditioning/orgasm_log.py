"""OrgasmLog — manual orgasm-recency state.

The user logs each orgasm BY HAND (a "just came" button) — there's no dependable auto-detection
yet (auto-on-climax is unreliable; the cock-cam is deferred). From the last timestamp the loop knows
how long it's been, which calibrates the session: recently came -> he's more sensitive / cums faster
-> run shorter & gentler (quick); a long gap -> he can edge longer -> a longer build + bigger reward.

Memory-backed (the conditioning substrate), clock injectable for tests. Pure of any GPU/LLM.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime

from src.c_data.repositories import MemoryRepository
# intention constants (severed from the live director — the canonical leaf values).
QUICK, STANDARD, LONG_EDGE = "quick", "standard", "edge"

log = logging.getLogger(__name__)

_LAST_KEY = "orgasm.last_ts"
_COUNT_KEY = "orgasm.count"
# recency thresholds (hours) -> state. Tunable; the self-learning loop can refine later.
_RECENT_H, _MODERATE_H = 12.0, 72.0


class OrgasmLog:
    def __init__(self, memory: MemoryRepository, *, now: Callable[[], datetime] | None = None) -> None:
        self._memory = memory
        self._now = now or (lambda: datetime.now())

    def log(self, ts: datetime | None = None) -> datetime:
        """Record an orgasm (defaults to now). Manual entry — the user presses 'I came'."""
        ts = ts or self._now()
        self._memory.upsert(_LAST_KEY, ts.isoformat(timespec="seconds"), weight=0.0)
        self._memory.bump(_COUNT_KEY)
        log.info("orgasm logged at %s (count=%d)", ts.isoformat(timespec="seconds"),
                 self._memory.get_int(_COUNT_KEY))
        return ts

    def last(self) -> datetime | None:
        raw = self._memory.get(_LAST_KEY)
        if not raw:
            return None
        try:
            return datetime.fromisoformat(raw)
        except ValueError:
            return None

    def hours_since(self) -> float | None:
        last = self.last()
        return None if last is None else (self._now() - last).total_seconds() / 3600.0

    def count(self) -> int:
        """His total logged orgasms — every one of them WASTED. The bittersweet contrast to the bull's breeding tally (BreedingLog)."""
        return self._memory.get_int(_COUNT_KEY)

    def state(self) -> str:
        """recent (sensitive) / moderate / rested (can edge long) / unknown (never logged)."""
        h = self.hours_since()
        if h is None:
            return "unknown"
        if h < _RECENT_H:
            return "recent"
        if h < _MODERATE_H:
            return "moderate"
        return "rested"

    def recommended_intention(self) -> str:
        """Map recency -> the session intention the loop should lean toward (G2c intentions)."""
        return {"recent": QUICK, "moderate": STANDARD,
                "rested": LONG_EDGE, "unknown": STANDARD}[self.state()]

    def status(self) -> dict:
        h = self.hours_since()
        return {"state": self.state(), "hours_since": None if h is None else round(h, 1),
                "count": self._memory.get_int(_COUNT_KEY),
                "recommended_intention": self.recommended_intention()}
