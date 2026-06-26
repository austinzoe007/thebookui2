"""HopeGamble — the intermittent-reinforcement crush mechanic.

The love-core's purest engine. Across a session she extends OPENINGS — "maybe it could be you" beats
on a variable-ratio schedule (some feel realer than others, but NONE can ever be won — he is
structurally unfit). Each opening is a decision with a real cost:

  REACH — act on the hope. A rigged CLINICAL VERDICT runs (always finds him unfit), the opening
             closes (the bull takes it), and his SENSITIVITY rises — bleeding him toward a wasted
             spill (a rising, stochastic risk — each reach might be the one).
  RESTRAIN — bank devotion; the opening still closes (gently), but his seed is preserved.

The gamble is reading whether THIS opening is worth a reach, knowing every reach is rigged + bleeds
him toward spilling. FAIL: reach too often → he spills before the bull breeds her (a wasted load —
the worst outcome). WIN (such as it is): restrain → witness her bred at full intensity, seed intact
but still wasted. Bittersweet by construction.

Pure of LLM/web/repos — the mechanic only. The live wiring binds the persona (set_voice) and reports
the outcome (spilled-early vs witnessed-clean) + the spill to the wasted-load counter / OrgasmLog. A reusable per-woman template:
``tone`` drives the register — Lux warm vs Wren's beneath-notice cold.
"""
from __future__ import annotations

from dataclasses import dataclass
from random import Random

WARM, COLD = "warm", "cold"

_OPENINGS = {
    WARM: ("Maybe in another life it would've been you.",
           "You're the only one who really gets me — you know that?",
           "Sometimes, late like this, I let myself wonder about you.",
           "If things were different... but you're such a good friend."),
    COLD: ("I guess you'd do. If there were no one else.",
           "Don't read into this.",
           "You can stay and watch. That's something, isn't it?",
           "Hmm. For a second I almost forgot what you are."),
}
_VERDICTS = {
    WARM: ("You're such a good friend — but not like that. He's just... more.",
           "I love you, I do. Just never the way you need me to.",
           "It's not your fault. You're just not what my body wants."),
    COLD: ("No. Obviously. Look at you, then look at him.",
           "Cute that you thought. Sit back down.",
           "You really believed that? That's the saddest part."),
}


@dataclass(frozen=True, slots=True)
class Opening:
    line: str
    realness: float # 0..1 — how REAL this opening feels (the variable-ratio tease; unwinnable)


@dataclass(frozen=True, slots=True)
class Verdict:
    fit: bool # always False — he is structurally unfit (rigged)
    line: str
    sensitivity: float # his sensitivity after this reach (rises toward the spill)
    spilled: bool # did this reach tip him into the wasted spill (the fail)


class HopeGamble:
    SPILL_AT = 1.0 # sensitivity is capped here; at the cap a reach ALWAYS spills
    REACH_COST = 0.34 # each reach raises sensitivity ~this (so the 3rd reach is a certain spill)

    def __init__(self, *, tone: str = WARM, rng: Random | None = None) -> None:
        self._tone = tone if tone in (WARM, COLD) else WARM
        self._rng = rng or Random()
        self.reaches = 0
        self.restraints = 0
        self.sensitivity = 0.0
        self.spilled = False
        self.witnessed = False

    def opening(self) -> Opening:
        """Issue the next 'maybe you' beat — variable-ratio: realness varies so some feel realer."""
        return Opening(line=self._rng.choice(_OPENINGS[self._tone]),
                       realness=round(self._rng.uniform(0.2, 0.95), 2))

    def reach(self) -> Verdict:
        """Act on the hope — the rigged clinical verdict (always unfit), raising sensitivity; he may
        spill on the rising risk. A no-op once he's already spilled."""
        if self.spilled:
            return Verdict(False, self._rng.choice(_VERDICTS[self._tone]), self.sensitivity, True)
        self.reaches += 1
        self.sensitivity = round(min(self.SPILL_AT, self.sensitivity + self.REACH_COST), 3)
        if self._rng.random() < self.sensitivity: # the rising spill risk — he bleeds toward it
            self.spilled = True
        line = self._rng.choice(_VERDICTS[self._tone])
        return Verdict(False, line, self.sensitivity, self.spilled)

    def restrain(self) -> None:
        """Don't reach — bank devotion; the opening closes gently, his seed preserved."""
        self.restraints += 1

    def witness(self) -> bool:
        """The breeding climax he's meant to witness — clean only if he hasn't already spilled.
        Returns whether the witness landed clean (the win-state)."""
        self.witnessed = not self.spilled
        return self.witnessed

    def outcome(self) -> str:
        """The session verdict: 'spilled_early' (the fail — wasted before the breeding) else
        'witnessed_clean' (the win — restrained, witnessed at full intensity, seed still wasted)."""
        return "spilled_early" if self.spilled else "witnessed_clean"

    def summary(self) -> dict:
        return {"reaches": self.reaches, "restraints": self.restraints,
                "sensitivity": round(self.sensitivity, 3), "spilled": self.spilled,
                "witnessed": self.witnessed, "outcome": self.outcome()}
