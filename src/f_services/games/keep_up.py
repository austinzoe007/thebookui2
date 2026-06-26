"""KeepUp — coupled-meter brinkmanship.

She only strays because he can't satisfy her — inadequacy as PHYSICS, not cruelty. Two meters move
together: HER pleasure must be filled by HIS performance, but the harder he works to fill her,
the faster his OWN arousal climbs to spilling — and he's "too sensitive", so it climbs faster
than her meter does. Each stroke also makes him a little MORE sensitive (a rising floor edging can't
get under). The double-bind IS the kink: performing is what undoes him.

  STROKE(pace) — slow/medium/fast: faster fills her more, but spikes his arousal more (his spill
                 chance rises with it) and ratchets his sensitivity. Fill her before he spills
                 → he KEPT UP (a rare, rigged grace). Spill first → he FAILED → the bull is summoned
                 to finish + breed her (his wasted load; the bull's breeds — the witnessed peak).
  EDGE — breathe back from the brink: lowers his arousal, but only toward the RISING
                 sensitivity floor, and buys no progress on her. Management, not escape.

Pure of LLM/web/repos — the mechanic only; deterministic under an injected rng. The wasted-load tick
(his spill) + the bull-summon breeding tick are the web layer's job (it owns the signal namespace),
mirroring the other games. The COMMON outcome is the spill — that's by design: his failure is what
summons the bull, and the bull breeding her is the payoff he wants (GRANT-MOST, cuck-framed).
"""
from __future__ import annotations

from dataclasses import dataclass
from random import Random

SLOW, MEDIUM, FAST = "slow", "medium", "fast"
_PACE = { # pace -> (her gain, his gain) — his outpaces hers (rigged)
    SLOW: (0.06, 0.08),
    MEDIUM: (0.10, 0.15),
    FAST: (0.15, 0.24),
}


@dataclass(frozen=True, slots=True)
class Beat:
    kind: str # "stroke" | "edge"
    line: str
    her: float # her pleasure after this beat (fills to 1.0)
    his: float # his arousal after this beat (spills at 1.0)
    sensitivity: float # the rising floor edging can't get under
    spilled: bool # did he spill this beat (failed → bull summoned)
    satisfied: bool # did he fill her this beat (the rare grace)


class KeepUp:
    FILL = 1.0
    SPILL = 1.0
    SENS_GAIN = 0.04 # he gets more sensitive each stroke (the "too-sensitive" escalation)
    SENS_CAP = 0.9
    EDGE_RELIEF = 0.18 # edging recovers his arousal toward the (rising) sensitivity floor
    SPILL_COUPLING = 0.55 # his "too-sensitive" wiring — spill chance per stroke = his * this

    def __init__(self, *, rng: Random | None = None) -> None:
        self._rng = rng or Random()
        self.her = 0.0
        self.his = 0.0
        self.sensitivity = 0.0
        self.strokes = 0
        self.status = "running"

    def _over(self) -> bool:
        return self.status != "running"

    def _beat(self, kind: str, line: str) -> Beat:
        return Beat(kind=kind, line=line, her=round(self.her, 3), his=round(self.his, 3),
                    sensitivity=round(self.sensitivity, 3), spilled=self.status == "spilled",
                    satisfied=self.status == "satisfied")

    def stroke(self, pace: str = MEDIUM) -> Beat:
        """Work to fill her — faster fills more, spikes his arousal more, ratchets sensitivity.
        Spilling (his) dominates a tie: he must fill her STRICTLY before he spills."""
        if self._over():
            return self._beat("stroke", "It's already over.")
        her_gain, his_gain = _PACE.get(pace, _PACE[MEDIUM])
        self.strokes += 1
        self.her = round(min(self.FILL, self.her + her_gain), 3)
        self.sensitivity = round(min(self.SENS_CAP, self.sensitivity + self.SENS_GAIN), 3)
        self.his = round(min(self.SPILL, self.his + his_gain), 3)
        if self.his >= self.SPILL or self._rng.random() < self.his * self.SPILL_COUPLING:
            self.status = "spilled"
            line = "You spilled — too sensitive. She reaches for her phone; he's coming over."
        elif self.her >= self.FILL:
            self.status = "satisfied"
            line = "Somehow you kept up — she's surprised. A rare grace. She'll still want more."
        else:
            line = "You work at it, right on the edge — serving her is exactly what undoes you."
        return self._beat("stroke", line)

    def edge(self) -> Beat:
        """Breathe back from the brink — lowers his arousal toward the rising sensitivity floor; no
        progress on her. He can never get under how sensitive he's become."""
        if self._over():
            return self._beat("edge", "It's already over.")
        self.his = round(max(self.sensitivity, self.his - self.EDGE_RELIEF), 3)
        return self._beat("edge", "You breathe — but can't undo how sensitive you've become.")

    def outcome(self) -> str:
        """running · spilled (he failed → the bull is summoned) · satisfied (he kept up — rare)."""
        return self.status

    def summary(self) -> dict:
        return {"her": round(self.her, 3), "his": round(self.his, 3),
                "sensitivity": round(self.sensitivity, 3), "strokes": self.strokes,
                "status": self.status}
