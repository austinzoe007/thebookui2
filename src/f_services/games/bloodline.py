"""Bloodline — the breeding pipeline.

He can't breed them, so he arranges their breeding by superior men, then PROVIDES for and raises
another man's children — who take after the bull, look down on the not-dad, and grow into the next
generation. Two phases:

  BREED — pick the pairing (sire × dam) and optimise the eugenics (FLAVOR-ONLY, kept light). The
          creampie is the CONCEPTION ROLL — a trait-inheritance gacha: the offspring inherits a
          breeding POTENTIAL from the bull and LOOKS from the woman, plus a roll; pay TRIBUTE
          (credits, findom — FICTIONAL) to bias the odds. No child is his → the wasted-load ticks.
  RAISE — a light, ABSTRACT provider/stat progression: he PROVIDES (credits) for the not-his child
          as a maturity stat climbs; the child takes after the bull and disrespects the man funding
          it (not-dad SPH — money/status/lineage, never anything else); at adulthood it MATURES into
          a next-generation stat entity (a bull or a hotwife) that feeds the roster.

⚠ ABSOLUTE SAFETY BOUNDARY (non-negotiable, overrides all flavor): the "kids" are ABSTRACT, STAT
game entities. There is NO sexual content involving minors, ever. The raise phase is funding + a
maturity number + non-sexual disrespect text; offspring are never depicted or sexualised — only the
ADULT outcome (a stat entity) connects to the breeding roster. Eugenics/interracial = spice only.

Service-style (memory + credits) like RentGame. The long multi-generation DYNASTY persistence is
spine territory — this owns the per-cycle breed→raise + emits the generation count, not the ledger.
"""
from __future__ import annotations

from random import Random

from src.c_data.repositories import CreditRepository, MemoryRepository
from src.f_services.conditioning import signals

_DISRESPECT = ( # not-dad SPH — money / status / lineage ONLY, never anything else
    "Another man's child in your house, on your money. Keep providing.",
    "It already has the bull's features. It will never call you dad.",
    "She barely looks at you over the crib — like you're the staff who pays for it.",
    "Funded by you, fathered by him. Everyone knows which half mattered.",
)
_GRADES = (("runt", 0.45), ("fair", 0.65), ("strong", 0.85)) # by potential; above → "elite"


class Bloodline:
    TRIBUTE_FOR_MAX_BIAS = 600 # credits of tribute for the full conception bias
    MAX_BIAS = 0.3
    PROVIDE_FOR_MAX_BOOST = 800 # credits provided for the full adult-outcome boost
    MAX_BOOST = 0.2
    RAISE_STEP = 0.34 # maturity per raise step (~3 steps to adulthood — a time-skip)

    def __init__(self, memory: MemoryRepository, credits: CreditRepository,
                 *, rng: Random | None = None) -> None:
        self._memory = memory
        self._credits = credits
        self._rng = rng or Random()
        self.generation = 0
        self.kid: dict | None = None # the current abstract offspring being raised, or None
        self.roster: list[dict] = [] # matured ADULT outcomes (next-gen stat entities)
        self._next_id = 0

    def balance(self) -> int:
        return self._credits.balance()

    def _spend(self, amount: int, reason: str) -> int:
        amount = min(max(0, int(amount)), self.balance())
        if amount:
            self._credits.apply(-amount, reason)
        return amount

    def _grade(self, potential: float) -> str:
        for name, bound in _GRADES:
            if potential < bound:
                return name
        return "elite"

    def breed(self, *, bull: dict, woman: dict, tribute: int = 0) -> dict:
        """The conception roll — inherit POTENTIAL (bull) + LOOKS (woman), biased by the tribute.
        Bumps the wasted-load counter (no child is his). One in the nursery at a time."""
        if self.kid is not None:
            return {"ok": False, "line": "Raise the one you have before you arrange another."}
        spent = self._spend(tribute, "bloodline:tribute")
        bias = round(min(self.MAX_BIAS, spent / self.TRIBUTE_FOR_MAX_BIAS * self.MAX_BIAS), 3)
        roll = self._rng.random
        potential = round(min(1.0, bull.get("size", 0.5) * 0.7 + roll() * 0.3 + bias), 3)
        looks = round(min(1.0, woman.get("looks", 0.6) * 0.7 + roll() * 0.3 + bias), 3)
        sex = "son" if roll() < 0.5 else "daughter"
        self._next_id += 1
        self.kid = {"id": self._next_id, "generation": self.generation + 1, "sex": sex,
                    "potential": potential, "looks": looks, "maturity": 0.0, "provided": 0}
        self._memory.bump(signals.BREEDING, 1) # a bull bred her — the wasted-load tally
        return {"ok": True, "kid": dict(self.kid), "grade": self._grade(potential),
                "biased": bias, "line": f"Bred. A {self._grade(potential)} {sex} on the way — "
                "another that will never be yours."}

    def provide(self, amount: int) -> dict:
        """Fund the not-his child (the provider thread) — banked toward a better adult outcome."""
        if self.kid is None:
            return {"ok": False, "line": "No child to provide for. Arrange a breeding first."}
        spent = self._spend(amount, "bloodline:provide")
        self.kid["provided"] += spent
        return {"ok": True, "provided": self.kid["provided"],
                "line": "You pay. He fathered it; you fund it. That's the arrangement."}

    def raise_step(self) -> dict:
        """Advance the maturity one time-skip + a (non-sexual) disrespect beat. Ready at 1.0."""
        if self.kid is None:
            return {"ok": False, "line": "No child to raise."}
        self.kid["maturity"] = round(min(1.0, self.kid["maturity"] + self.RAISE_STEP), 3)
        return {"ok": True, "maturity": self.kid["maturity"], "ready": self.kid["maturity"] >= 1.0,
                "line": self._rng.choice(_DISRESPECT)}

    def mature(self) -> dict:
        """At adulthood, the child becomes a next-gen ADULT stat entity (a bull or a hotwife) on the
        roster — provided funds boost its outcome. Advances the generation (the spine sequences the
        dynasty). No-op until fully grown."""
        if self.kid is None or self.kid["maturity"] < 1.0:
            return {"ok": False, "line": "Not grown yet — keep providing."}
        prov = self.kid["provided"]
        boost = min(self.MAX_BOOST, prov / self.PROVIDE_FOR_MAX_BOOST * self.MAX_BOOST)
        kind = "bull" if self.kid["sex"] == "son" else "hotwife"
        adult = {"id": self.kid["id"], "generation": self.kid["generation"], "kind": kind,
                 "score": round(min(1.0, self.kid["potential"] + boost), 3),
                 "looks": self.kid["looks"]}
        self.roster.append(adult)
        self.generation = self.kid["generation"]
        line = ("Grown — into a bull twice the man you are; he pities you."
                if kind == "bull" else
                "Grown — into a woman like her mother, for better men than you.")
        self.kid = None
        return {"ok": True, "adult": adult, "generation": self.generation, "line": line}

    def run_value(self) -> float:
        """The latest lineage cycle's SELF-SCORED reward in [0,1] for the GameLearner — the matured
        adult's score (breeding potential + how well it was provided for). A strong, well-funded
        next-gen entity is the payoff; an empty roster scores 0 (nothing matured yet)."""
        return self.roster[-1]["score"] if self.roster else 0.0

    def summary(self) -> dict:
        return {"generation": self.generation, "balance": self.balance(),
                "kid": dict(self.kid) if self.kid else None,
                "roster": [dict(a) for a in self.roster], "roster_size": len(self.roster)}


_SIRES = (
    {"id": "zane", "name": "Zane", "size": 0.88},
    {"id": "drake", "name": "Drake", "size": 0.95},
    {"id": "rook", "name": "Rook", "size": 0.66},
)
_DAMS = (
    {"id": "nova", "name": "Nova", "looks": 0.85},
    {"id": "onyx", "name": "Onyx", "looks": 0.8},
    {"id": "lux", "name": "Lux", "looks": 0.9},
)


def sires() -> list[dict]:
    """Build-now sire presets (clips bulls) — the web picks one as the breeding bull. The build-up
    swaps these for the real bull stable + LeagueRow genes."""
    return [dict(s) for s in _SIRES]


def dams() -> list[dict]:
    """Build-now dam presets (the household women) — the web picks the woman to be bred."""
    return [dict(d) for d in _DAMS]
