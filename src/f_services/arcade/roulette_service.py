"""FapRouletteService — JOI dice: a random task + intensity.

Rolls a stroke instruction (task x intensity) and anchors it to a bull + an act, so the JOI is about
her, not generic. Pure + seedable.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from random import Random

from src.c_data.repositories import BullRepository

log = logging.getLogger(__name__)

_TASKS = (
    "Stroke", "Slow, long strokes", "Fast strokes", "Edge and hold",
    "Hands off — just watch", "Edge to the brink, then stop",
)
_INTENSITIES = ("for 10 seconds", "for 30 seconds", "for a minute", "until you're at the edge")
_ACTS = ("doggy", "missionary", "cowgirl", "blowjob", "handjob")


@dataclass(frozen=True, slots=True)
class Roll:
    task: str
    intensity: str
    line: str
    bull: str | None = None
    act: str | None = None


class FapRouletteService:
    def __init__(self, bulls: BullRepository, *, rng: Random | None = None) -> None:
        self._bulls = bulls
        self._rng = rng or Random()

    def roll(self) -> Roll:
        task = self._rng.choice(_TASKS)
        intensity = self._rng.choice(_INTENSITIES)
        bull = self._pick_bull()
        act = self._rng.choice(_ACTS)
        ref = ""
        if bull:
            ref = f" — to {bull}" + (f"'s {act}" if act else "")
        elif act:
            ref = f" — to her {act}"
        log.debug("roulette roll: task=%r intensity=%r bull=%s act=%s",
                  task, intensity, bull, act)
        return Roll(task, intensity, f"{task} {intensity}{ref}.", bull=bull, act=act)

    def _pick_bull(self) -> str | None:
        eligible = [b.display_name for b in self._bulls.list() if not b.is_self]
        return self._rng.choice(eligible) if eligible else None
