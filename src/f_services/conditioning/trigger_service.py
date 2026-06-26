"""TriggerService — the trained trigger.

A user-set trigger WORD that the Guide can flash on any screen (the arousal-amplifier
pairing) and that compels a MANTRA REFLEX — you must type the paired line. Reuses the mantra
scoring (credits + conditioning) and logs a dedicated conditioning.trigger counter so the
pairing strengthens over time. The word lives in Guide memory (persists).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from src.c_data.repositories import MemoryRepository
from src.f_services.casino.mantra_service import MantraResult, MantraService
from src.f_services.conditioning import signals

log = logging.getLogger(__name__)

_WORD_KEY = "trigger.word"
_DEFAULT_WORD = "kneel"


@dataclass(frozen=True, slots=True)
class TriggerFire:
    word: str
    line: str # the reflex line you must type when the trigger fires


class TriggerService:
    def __init__(self, memory: MemoryRepository, mantras: MantraService) -> None:
        self._memory = memory
        self._mantras = mantras

    def word(self) -> str:
        return self._memory.get(_WORD_KEY) or _DEFAULT_WORD

    def set_word(self, word: str) -> str:
        word = (word or "").strip() or _DEFAULT_WORD
        self._memory.upsert(_WORD_KEY, word, weight=0.0)
        return word

    def fire(self) -> TriggerFire:
        """The pairing: the word + the reflex line the user must recite."""
        return TriggerFire(self.word(), self._mantras.generate(theme="worship"))

    def submit(self, line: str, typed: str) -> MantraResult:
        res = self._mantras.submit(line, typed) # credits + conditioning.mantras
        self._memory.bump(signals.TRIGGER, 1) # strengthen the pairing
        log.debug("trigger %r reflex submitted: accuracy=%.3f", self.word(), res.accuracy)
        return res
