"""HonestRuler — the SPH measurement prop.

His REAL erection laid on the ruler vs the bull drawn to scale (the bull runs off-screen).
Pure of clips — his own body is NEVER measured from clips; the input is
MANUAL (the draggable on-screen ruler / entry). Given his measured length and a bull length it
computes the gap, a humiliation TIER, and a tone-keyed mocking line — the SPH payload any cruel beat
(Sable's caught-punishment, a comparison reveal, an overhear) can drop in. ``tone`` picks the
register.

The rig: the bull always out-measures him (BULL_FLOOR), so the prop always lands — the shame is
structural, never a coin-flip. Stateless; safe to share.
"""
from __future__ import annotations

from dataclasses import dataclass
from random import Random

CRUEL, CLINICAL = "cruel", "clinical"

# Humiliation tiers by his/bull ratio (worst → least). A ratio strictly under a bound lands that
# tier; above the last bound is "barely there" (the bull still leads — BULL_FLOOR guarantees it).
_TIERS = (("a joke", 0.40), ("a fraction", 0.55), ("cute", 0.70), ("not even close", 0.85))

_LINES = {
    CRUEL: {
        "a joke": ("That? *laughing* Put it away. He's already run off-screen.",
                   "Oh honey, no. That's not even a conversation.",
                   "I genuinely can't see it from here. Bull — actually, don't look."),
        "a fraction": ("A fraction of him. Hold them side by side, I'll wait.",
                       "Cute that you measured. It only makes it worse.",
                       "He's how much more than you? Do the math, sweetheart."),
        "cute": ("Cute. Like a starter version. He's the real one.",
                 "Adorable. Now look at what's actually going to breed me.",
                 "You tried. That's the nicest thing I can say about it."),
        "not even close": ("Closer than I expected — still not even close.",
                           "Better than nothing. Barely. He's bigger and you know it.",
                           "Almost respectable. Almost. He laps you and laughs."),
        "barely there": ("Fine — you're not tiny. He's still more, and that's the point.",
                         "You measure up... to the floor he sets. He's above it.",
                         "Respectable, for you. He doesn't even have to try."),
    },
    CLINICAL: {
        "a joke": ("Recorded for the registry: well below threshold.",
                   "The disparity is total. Filing under inadequate.",
                   "Measurement noted. The comparison is not flattering."),
        "a fraction": ("His length is multiples of yours. Logged.",
                       "A fractional reading against the bull standard.",
                       "The deficit is substantial. Noted for the record."),
        "cute": ("Below the bull baseline. Comparison unfavorable.",
                 "Under standard. The gap is clearly measurable.",
                 "Noted: smaller across the board."),
        "not even close": ("Under the bull standard, but within sight of it.",
                           "A measurable deficit remains against the bull.",
                           "Smaller, by a clear and recorded margin."),
        "barely there": ("Near the bull baseline — still under it. Logged.",
                         "A narrow but recorded deficit against the standard.",
                         "Just under standard. The bull still leads."),
    },
}


@dataclass(frozen=True, slots=True)
class Comparison:
    his: float # his measured length (inches), clamped to [MIN_IN, MAX_IN]
    bull: float # the bull drawn to the same scale — always larger (the rig)
    deficit: float # bull - his (how far off-screen the bull runs)
    ratio: float # his / bull (0..1)
    tier: str # the humiliation tier name
    line: str # the tone-keyed mockery


class HonestRuler:
    MIN_IN = 1.0
    MAX_IN = 12.0
    BULL_FLOOR = 1.0 # the bull always out-measures him by at least this (the rig)

    def __init__(self, *, tone: str = CRUEL, rng: Random | None = None) -> None:
        self._tone = tone if tone in (CRUEL, CLINICAL) else CRUEL
        self._rng = rng or Random()

    def _tier(self, ratio: float) -> str:
        for name, bound in _TIERS:
            if ratio < bound:
                return name
        return "barely there"

    def measure(self, his: float, bull: float | None = None) -> Comparison:
        """Lay his real size on the ruler vs the bull. ``his`` is clamped; ``bull`` defaults to a
        cohort draw and is always forced larger than him (BULL_FLOOR) so the SPH always lands."""
        his = round(min(self.MAX_IN, max(self.MIN_IN, float(his))), 2)
        drawn = self._rng.uniform(7.0, 9.0) if bull is None else float(bull)
        bull = round(max(drawn, his + self.BULL_FLOOR), 2) # always bigger — the rig
        ratio = round(his / bull, 3)
        tier = self._tier(ratio)
        line = self._rng.choice(_LINES[self._tone][tier])
        return Comparison(his=his, bull=bull, deficit=round(bull - his, 2),
                          ratio=ratio, tier=tier, line=line)
