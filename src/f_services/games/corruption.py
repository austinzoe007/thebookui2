"""Corruption — "The Corruption", the NTR/corruption touchstone.

Get a resistant friend hooked: a two-phase arc, NOT a randomizer.

  PHASE 1 — CORRUPT (resistance → hooked): you wear down her resistance with three levers — the
            bull's attention, the circle's parties (peer pressure), and funding/exposing her (the
            Prep layer). YOU enable, but you are NOT her emotional hook — the bull is. The twist is
            the **neglect ledger** (the most potent device): each lever exploits an axis you've
            UNDER-INVESTED in (attention / passion / security), and the more you neglected it, the
            harder that lever lands — so the fall is *causally your fault*. Pushing raises SUSPICION
            (a risk budget); too much and she catches on (fail). COVER to bleed it. Resistance to
            zero = her "first time" — the **point-of-no-return** (one-way).

  PHASE 2 — SUPPLY (hooked → managed): once past the lock she's hooked; you fund a light supply loop
            (the bull as her supplier, you paying). She settles BONDED but on safe-harbor —
            caught feelings, but she stays.

Pure deterministic engine (no rng/repos). The staircase is named per the JP-NTR ladder
(choukyou → kairaku-ochi → mesu-ochi). NON-NEGOTIABLES: consent double-gate (the friend is REAL) ·
T4 ceiling · findom fictional · love-core (she stays loving on safe-harbor) · the brake. Adults only. The corruption-scene content + spine ties are the gated
build-up; here it's the stage logic.
"""
from __future__ import annotations

# Your neglect ledger — how much you provide on each axis. LOW = neglected = the matching corruption
# lever lands harder. The established setup (you under-invested); the fall exploits the gaps.
_NEGLECT = {"attention": 0.20, "passion": 0.45, "security": 0.30}

# The three levers. Each exploits one neglected axis; potency scales PURELY with how low it is
# (uniform base, so the ledger drives it). Suspicion varies: pushing the axis she's SECURE on
# (passion) lands weakly AND draws most suspicion — push your worst neglect, not her best.
_LEVERS = (
    {"id": "attention", "name": "the bull's attention", "axis": "attention",
     "resist": 0.18, "susp": 0.14},
    {"id": "passion", "name": "the circle's parties", "axis": "passion",
     "resist": 0.18, "susp": 0.22},
    {"id": "security", "name": "funding her lifestyle", "axis": "security",
     "resist": 0.18, "susp": 0.12},
)


def _stage(resistance: float, phase: str) -> str:
    """The corruption staircase, named (JP-NTR ladder)."""
    if phase == "supply":
        return "mesu-ochi (fallen)"
    if resistance > 0.66:
        return "resisting (choukyou)"
    if resistance > 0.33:
        return "kairaku-ochi (slipping)"
    return "almost gone"


class Corruption:
    """A two-phase arc: wear resistance down under a suspicion budget, then a supply loop."""

    COVER_RELIEF = 0.15 # covering your tracks bleeds this much suspicion
    SUPPLY_NEEDED = 3 # supply runs to settle her bonded (safe-harbor) in phase 2

    def __init__(self) -> None:
        self.neglect = dict(_NEGLECT)
        self.resistance = 1.0
        self.suspicion = 0.0
        self.phase = "corrupt" # corrupt · supply
        self.supplied = 0
        self.status = "running" # running · caught · bonded
        self.first_time = False # the point-of-no-return has been crossed (one-way)
        self.line = ""
        self.reported = False # has this run's outcome been logged yet (route-set)

    def run_value(self) -> float:
        """The run's SELF-SCORED reward in [0,1] for the GameLearner — did the corruption LAND.
        Bonded (corrupted AND she stays) is the win; caught is the fail (scaled by how far she fell
        first); past the point-of-no-return but unresolved still counts (the fall happened)."""
        if self.status == "bonded":
            return 0.9
        if self.status == "caught":
            return round(0.15 + 0.35 * (1.0 - self.resistance), 4)
        if self.first_time:
            return 0.65 # past the point-of-no-return but not yet bonded
        return round(0.25 + 0.30 * (1.0 - self.resistance), 4)

    # ---- read-outs ---------------------------------------------------------------------------
    def _lever(self, lever_id: str) -> dict | None:
        return next((dict(x) for x in _LEVERS if x["id"] == lever_id), None)

    def _effect(self, lever: dict) -> float:
        """Resistance reduction — scaled by how neglected the targeted axis is (the ledger)."""
        return round(lever["resist"] * (0.5 + (1.0 - self.neglect[lever["axis"]])), 3)

    def levers(self) -> list[dict]:
        """The levers + their (neglect-scaled) potency, so the player can read the ledger."""
        return [{"id": x["id"], "name": x["name"], "axis": x["axis"],
                 "neglect": self.neglect[x["axis"]], "potency": self._effect(x)} for x in _LEVERS]

    def _over(self) -> bool:
        return self.status != "running"

    # ---- phase 1: corrupt --------------------------------------------------------------------
    def push(self, lever_id: str) -> dict:
        """Push a corruption lever — wears down resistance (harder on a neglected axis) but raises
        suspicion. Suspicion maxing before she falls = caught. Resistance to zero = the point-of-no-
        return (her first time → phase 2)."""
        if self._over() or self.phase != "corrupt":
            return {"ok": False, "line": "", "state": self.summary()}
        lev = self._lever(lever_id)
        if lev is None:
            return {"ok": False, "line": "No such lever.", "state": self.summary()}
        self.resistance = round(max(0.0, self.resistance - self._effect(lev)), 3)
        self.suspicion = round(min(1.0, self.suspicion + lev["susp"]), 3)
        if self.resistance <= 0.0: # the point-of-no-return — her first time
            self.first_time = True
            self.phase = "supply"
            self.line = self._verdict("first_time")
            return {"ok": True, "first_time": True, "line": self.line, "state": self.summary()}
        if self.suspicion >= 1.0: # she caught on before she fell
            self.status = "caught"
            self.line = self._verdict("caught")
            return {"ok": True, "first_time": False, "line": self.line, "state": self.summary()}
        self.line = (f"You work {lev['name']} against the gap you left in her. She resists less — "
                     f"and never sees your hand in it.")
        return {"ok": True, "first_time": False, "line": self.line, "state": self.summary()}

    def cover(self) -> dict:
        """Cover your tracks — bleed suspicion, no progress. The risk-budget management move."""
        if self._over() or self.phase != "corrupt":
            return {"ok": False, "line": "", "state": self.summary()}
        self.suspicion = round(max(0.0, self.suspicion - self.COVER_RELIEF), 3)
        self.line = "You play the attentive partner a night. Her guard — and her suspicion — drop."
        return {"ok": True, "line": self.line, "state": self.summary()}

    # ---- phase 2: supply ---------------------------------------------------------------------
    def supply(self) -> dict:
        """Fund the supply that keeps her hooked (the bull as supplier). Settles her bonded."""
        if self._over() or self.phase != "supply":
            return {"ok": False, "line": "", "state": self.summary()}
        self.supplied += 1
        if self.supplied >= self.SUPPLY_NEEDED:
            self.status = "bonded"
            self.line = self._verdict("bonded")
            return {"ok": True, "line": self.line, "state": self.summary()}
        self.line = (f"You keep her supplied — run {self.supplied}/{self.SUPPLY_NEEDED}. She leans "
                     "into him, fed and kept, and never asks who's paying.")
        return {"ok": True, "line": self.line, "state": self.summary()}

    # ---- verdicts ----------------------------------------------------------------------------
    def _verdict(self, which: str) -> str:
        if which == "first_time":
            return ("Her first time with him — no taking it back. The night you funded and set up "
                    "and stood outside of. She's his now; you built the door she walked out.")
        if which == "caught":
            return ("She catches the pattern — the parties, the money, the man you kept pushing at "
                    "her. She sees your hand, and is gone in disgust. You pushed too fast.")
        if which == "bonded":
            return ("Hooked, kept, and quietly bonded to him — but she stays with you, the one who "
                    "funds it. Caught feelings, safe harbor. You corrupted her — and she still "
                    "loves you.")
        return ""

    # ---- summary -----------------------------------------------------------------------------
    def summary(self) -> dict:
        return {"resistance": round(self.resistance, 3), "suspicion": round(self.suspicion, 3),
                "phase": self.phase, "stage": _stage(self.resistance, self.phase),
                "neglect": dict(self.neglect), "supplied": self.supplied,
                "supply_needed": self.SUPPLY_NEEDED, "first_time": self.first_time,
                "status": self.status, "line": self.line}
