"""DiaryGame — "The Diary You Weren't Meant to Read".

The ex-vein standout, and the one game that runs COLDER (less love-warmth — the sting is the
ex-betrayal, what she gave someone else). A pay-to-open economy + a graded recitation loop, composed
wholesale from existing services:

  open_entry() → pay an ESCALATING cost (each next entry costs more — reveal-fatigue) to unlock the
                  next entry: a confession line (RevealService.confession_tape).
                  The confession LINE becomes the mantra.
  recite() → say that line back, graded (MantraService via TriggerService.submit); reciting it
                  INSTALLS it as a trigger that strengthens over time (signals.TRIGGER — the hook).

Pure of LLM/web/live-state — it orchestrates the data/credit/reveal/trigger services; the route
renders the audio + drives the UI. The confession is rendered BEFORE charging, so a TTS miss never
burns a credit. Findom stays FICTIONAL (pay-to-open only moves credits); the installed trigger is
SUPRALIMINAL (a perceptible flashed word + recited mantra, never hidden); the confession lines are synthetic (a generic voice). Concurrent opens are serialized so a double-click can't double-charge.
"""
from __future__ import annotations

import logging
import threading

from src.c_data.repositories import CreditRepository, MemoryRepository
from src.f_services.conditioning import signals
from src.f_services.conditioning.trigger_service import TriggerService
from src.f_services.reveal.reveal_service import RevealService

log = logging.getLogger(__name__)

_OPENED_KEY = "diary.opened" # entries opened so far — drives the escalating open cost
_BASE_COST = 30 # the first entry's open cost (fictional credits)
_COST_STEP = 20 # each next entry costs this much more
_OPEN_LOCK = threading.Lock() # serialize opens (per-request game) — no concurrent double-charge


class DiaryGame:
    def __init__(self, memory: MemoryRepository, credits: CreditRepository,
                 reveals: RevealService, triggers: TriggerService) -> None:
        self._memory = memory
        self._credits = credits
        self._reveals = reveals
        self._triggers = triggers

    def opened(self) -> int:
        return self._memory.get_int(_OPENED_KEY)

    def cost(self) -> int:
        """The next entry's open cost — escalating: each entry read makes the next dearer."""
        return _BASE_COST + _COST_STEP * self.opened()

    def open_entry(self, out_path: str) -> dict:
        """Pay to open the next diary entry — her cloned-voice confession. Renders the confession
        FIRST (so a TTS/consent miss costs nothing), then charges. Refused when broke or no entry
        is available. The returned ``text`` is the line he must then recite(). check→render→charge
        runs under a lock so two concurrent opens can't both charge off the same balance."""
        with _OPEN_LOCK:
            cost = self.cost()
            balance = self._credits.balance()
            if balance < cost:
                return {"ok": False, "reason": "broke", "balance": balance, "cost": cost,
                        "opened": self.opened()}
            reveal = self._reveals.confession_tape(out_path)
            if reveal is None: # no voice / text available
                return {"ok": False, "reason": "no_confession", "balance": balance, "cost": cost,
                        "opened": self.opened()}
            balance = self._credits.apply(-cost, "diary:open")
            self._memory.bump(signals.DRAINED, cost) # pay-to-open feeds the findom bleed
            opened = self._memory.bump(_OPENED_KEY)
            log.info("diary entry %d opened for %d credits (balance %d)", opened, cost, balance)
            return {"ok": True, "text": reveal.text, "audio": reveal.audio_path,
                    "balance": balance, "cost": cost, "opened": opened}

    def recite(self, line: str, typed: str) -> dict:
        """Recite the confession back — graded for accuracy AND installed as a trigger (the reflex
        strengthens, signals.TRIGGER). Reciting is how the confession becomes his (the hook). An
        EMPTY say-back installs nothing (it would otherwise strengthen the pairing for free)."""
        if not (typed or "").strip():
            return {"ok": False, "reason": "empty", "accuracy": 0.0}
        res = self._triggers.submit(line, typed)
        return {"ok": True, "accuracy": round(res.accuracy, 3)}

    def state(self) -> dict:
        """The diary panel for the UI: entries opened so far + the next open cost + his balance."""
        return {"opened": self.opened(), "cost": self.cost(), "balance": self._credits.balance()}
