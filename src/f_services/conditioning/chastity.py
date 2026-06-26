"""ChastityService — mental/honor chastity + orgasm-permission gating.

Mirrors a real session Nova ran: he was kept locked and only allowed to cum when (and if) her
bulls got to — release CONTINGENT on the hierarchy. There is NO physical device (round-13: chastity
was mental/honor): the lock is a STATE the AI + the bulls enforce by permission. Opt-in; intense
denial is balanced by aftercare (the live session's aftercare phase, G2b).

State + counters live in the conditioning memory substrate. Clock injected for tests.
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime

from src.c_data.repositories import MemoryRepository

log = logging.getLogger(__name__)

_LOCKED, _COND, _SINCE, _PERMIT = (
    "chastity.locked", "chastity.condition", "chastity.since", "chastity.permitted")
_DEFAULT_CONDITION = "locked until your bulls get to cum"


class ChastityService:
    def __init__(self, memory: MemoryRepository, *, now: Callable[[], datetime] | None = None) -> None:
        self._m = memory
        self._now = now or (lambda: datetime.now())

    def lock(self, condition: str | None = None) -> dict:
        """Enter chastity under a permission condition (tied to the bulls / the AI / tasks / days)."""
        self._m.upsert(_LOCKED, "1", weight=0.0)
        self._m.upsert(_COND, (condition or "").strip() or _DEFAULT_CONDITION, weight=0.0)
        self._m.upsert(_SINCE, self._now().isoformat(timespec="seconds"), weight=0.0)
        self._m.upsert(_PERMIT, "0", weight=0.0)
        self._m.bump("chastity.locks")
        log.info("chastity LOCKED: %s", self._m.get(_COND))
        return self.status()

    def unlock(self) -> dict:
        self._m.upsert(_LOCKED, "0", weight=0.0)
        self._m.upsert(_PERMIT, "0", weight=0.0)
        log.info("chastity unlocked")
        return self.status()

    def permit(self) -> dict:
        """The AI / the bulls GRANT release (a one-time pass) — consumed by the next logged orgasm."""
        if self.is_locked():
            self._m.upsert(_PERMIT, "1", weight=0.0)
            self._m.bump("chastity.permits")
            log.info("chastity: release permitted (one-time)")
        return self.status()

    def deny(self) -> dict:
        self._m.bump("chastity.denials")
        log.info("chastity: release denied")
        return self.status()

    def is_locked(self) -> bool:
        return self._m.get(_LOCKED) == "1"

    def is_permitted(self) -> bool:
        return self._m.get(_PERMIT) == "1"

    def may_cum(self) -> bool:
        """Honor rule: he may cum only if unlocked, or a one-time permission has been granted."""
        return (not self.is_locked()) or self.is_permitted()

    def on_orgasm(self) -> str:
        """Reconcile a logged orgasm against the lock: 'free' (unlocked), 'permitted' (a granted
        pass — consumed), or 'broken' (came while locked without permission — logged)."""
        if not self.is_locked():
            return "free"
        if self.is_permitted():
            self._m.upsert(_PERMIT, "0", weight=0.0) # the pass is used up
            return "permitted"
        self._m.bump("chastity.broken")
        log.info("chastity: orgasm logged while LOCKED without permission (broken)")
        return "broken"

    def status(self) -> dict:
        since = self._m.get(_SINCE)
        days = None
        if self.is_locked() and since:
            try:
                days = round((self._now() - datetime.fromisoformat(since)).total_seconds() / 86400, 2)
            except ValueError:
                days = None
        return {"locked": self.is_locked(), "condition": self._m.get(_COND) or "",
                "since": since, "days_locked": days, "permitted": self.is_permitted(),
                "may_cum": self.may_cum()}
