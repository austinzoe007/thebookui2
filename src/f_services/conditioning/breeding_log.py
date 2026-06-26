"""BreedingLog — the wasted-load counter.

The bittersweet ledger at the core of the cuck fantasy: HIS loads are all WASTED (``orgasm.count``,
owned by OrgasmLog) — the bull's BREED her (``breeding.count``, owned in signals.py). A granted
peak ticks the breeding count from the live
grant beat (``session_holder`` bumps ``signals.BREEDING`` on a granted climax); the tally renders
both — the contrast is the whole point.

A thin counter on the OrgasmLog idiom: memory-backed, pure of GPU/LLM. ``breed()`` is the
programmatic API for games + tests that breed outside the live loop; the live
holder writes the same key directly so a real granted climax always tallies.
"""
from __future__ import annotations

import logging

from src.c_data.repositories import MemoryRepository
from src.f_services.conditioning import signals
from src.f_services.conditioning.orgasm_log import OrgasmLog

log = logging.getLogger(__name__)


class BreedingLog:
    def __init__(self, memory: MemoryRepository, orgasms: OrgasmLog) -> None:
        self._memory = memory
        self._orgasms = orgasms

    def breed(self, amount: int = 1) -> int:
        """Record a breeding — the bull fills her. Returns the new total."""
        bred = self._memory.bump(signals.BREEDING, max(1, amount))
        log.info("breeding logged (bred=%d, wasted=%d)", bred, self._orgasms.count())
        return bred

    def bred(self) -> int:
        """The bull's loads that bred her so far."""
        return self._memory.get_int(signals.BREEDING)

    def wasted(self) -> int:
        """His loads so far — every one wasted (OrgasmLog owns the count)."""
        return self._orgasms.count()

    def tally(self) -> dict:
        """The bittersweet ledger for the UI: his wasted loads vs the bull's that bred her."""
        wasted, bred = self.wasted(), self.bred()
        return {"wasted": wasted, "bred": bred, "total": wasted + bred}
