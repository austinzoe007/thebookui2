"""RentGame — the Provider Loop.

Vesper rents a room; on paper he's the landlord, in practice he PAYS her — funds her lifestyle, buys
her favor, tributes her bulls — and the scraps of access she grants keep him paying. A true
budget-allocation mechanic (NOT pay-to-see): each cycle a finite wallet vs an ESCALATING demand,
every allocation a real trade-off:

  LABOR — edge for her; held-back release becomes credits. His own denial funds his replacement.
            Limited per cycle (you can only edge so much) — the MANUAL degrade of the deferred
            biometric income.
  FAVOR — buy heels/gifts. COMPOUNDS: raises favor → discounts every future demand (an investment
            with a delayed payoff — the skill move).
  TRIBUTE — fund her bull. Bleeds to the findom counter (signals.DRAINED), hotter breeding,
            buys HIM nothing directly.
  SELF — a scrap/peek now. Instant, the worst long-term value.
  Then CLOSE the cycle: cover the rent (kept in the house, a scrap granted) or fall short (a strike;
  two in a row, or stone broke, and she leaves — the abandonment beat).

The squeeze: demands escalate faster than max labor, so banked surplus + the favor-discount are the
only runway. GRANT-MOST: scraps ARE granted each sustained cycle; abandonment is rare and a
fully-paid cycle clears the strike. FINDOM IS FICTIONAL — every credit is in-app, never real
money; the rigged CreditRepository economy already guarantees it.

Wires to the REAL economy (mostly assembly): CreditRepository for the moves, signals.DRAINED for the
bleed. ``tone="rival"`` drives her demanding register (she out-desires Nova for his money).
Deferred to the spine: the cross-session escalation/compounding + the corruption arc — this loop
EMITS the per-cycle outcome; it does not own the cross-week ledger.
"""
from __future__ import annotations

from dataclasses import dataclass
from random import Random

from src.c_data.repositories import CreditRepository, MemoryRepository
from src.f_services.conditioning import signals

ALIVE, LEFT = "alive", "left"

_SCRAP_LINES = (
    "Good boy. Rent's paid — you can stay. Maybe I'll let you watch later.",
    "On time. See, this is why I keep you around. A little something for the effort.",
    "Paid in full. Nova wishes she had someone this trained. Here — a taste.",
)
_HOT_SCRAP_LINES = (
    "Ooh — you funded him too? Then you've EARNED this. Watch how he takes me.",
    "That tribute is why he's so good to me tonight. Stay and listen, sweetheart.",
)
_STRIKE_LINES = (
    "You're SHORT? After everything I do for you? One more slip and I'm gone. Find the money.",
    "Not enough. I have other options — better-funded ones. Don't make me call them.",
)
_LEFT_LINES = (
    "We're done. You couldn't keep me, and Nova's man could. Don't call.",
    "Broke and useless. I'm taking my things — and the better men. Goodbye.",
)


@dataclass(frozen=True, slots=True)
class CycleResult:
    cycle: int # the cycle that was just settled
    demand: int # the effective demand he faced (after the favor discount)
    paid: bool # did he cover the rent
    bind: str # ALIVE | LEFT
    line: str # Vesper's line (scrap granted / strike threat / she left)
    scrap: bool # was a scrap granted this cycle (GRANT-MOST)
    sustained: int # cycles sustained so far


class RentGame:
    START_STAKE = 600 # grubstake into the shared wallet (no-op if the casino already seeded)
    START_DEMAND = 150
    DEMAND_GROWTH = 1.2 # the escalation, on a PAID cycle only (loss-aversion machinery)
    DEMAND_CAP = 220 # the rent plateaus here — a sustainable-but-draining steady state,
    # below max labor income (MAX_LABOR*LABOR_WAGE) so diligent play
    # sustains the bind; over-tributing breaks it (GRANT-MOST).
    LABOR_WAGE = 60 # credits per manual edge (the deferred biometric income degraded)
    MAX_LABOR = 4 # edges allowed per cycle — you can only edge so much
    FAVOR_FULL = 1500 # favor for the max discount
    FAVOR_MAX_DISCOUNT = 0.40
    STRIKES_TO_LEAVE = 2

    def __init__(self, memory: MemoryRepository, credits: CreditRepository, *,
                 tone: str = "rival", rng: Random | None = None) -> None:
        self._memory = memory
        self._credits = credits
        self._tone = tone
        self._rng = rng or Random()
        self.cycle = 0
        self.demand = self.START_DEMAND
        self.favor = 0
        self.labor_left = self.MAX_LABOR
        self.tributed = False # tributed the bull THIS cycle (a hotter scrap)
        self.strikes = 0
        self.sustained = 0
        self.bled = 0 # credits bled to the bull this run (the findom total)
        self.bind = ALIVE
        self.reported = False # has this run's outcome been logged yet (route-set)

    def balance(self) -> int:
        return self._credits.balance()

    def effective_demand(self) -> int:
        discount = min(self.FAVOR_MAX_DISCOUNT, self.favor / self.FAVOR_FULL)
        return max(1, round(self.demand * (1 - discount)))

    def _over(self) -> bool:
        return self.bind == LEFT

    def start(self) -> dict:
        """Begin the bind — seed the wallet (idempotent) and open cycle 1."""
        self._credits.grubstake(self.START_STAKE)
        self.cycle = 1
        self.demand = self.START_DEMAND
        self.favor = 0
        self.labor_left = self.MAX_LABOR
        self.tributed = False
        self.strikes = 0
        self.sustained = 0
        self.bled = 0
        self.bind = ALIVE
        self.reported = False
        return self.summary()

    def run_value(self) -> float:
        """The run's SELF-SCORED reward in [0,1] for the GameLearner — did the provider bind LAND.
        Sustaining the bind across cycles is the win (engagement + the GRANT-MOST scraps earned);
        losing her early is the low end. Scales with cycles sustained, capped lower if she LEFT.
        Scores how the GAME landed, not arousal (that stays the live loop's signal)."""
        base = min(1.0, self.sustained / 6.0) # ~6 sustained cycles = a fully-gripping run
        if self.bind == LEFT:
            return round(0.15 + 0.45 * base, 4) # she left — a long run still counts
        return round(0.45 + 0.55 * base, 4) # bound — the win, scales with the hold

    def labor(self) -> dict:
        """Edge for her — release becomes credits. Limited per cycle. No-op if spent/over."""
        if self._over() or self.labor_left <= 0:
            return self.summary()
        self.labor_left -= 1
        self._credits.apply(self.LABOR_WAGE, "rent:labor")
        return self.summary()

    def _spend(self, amount: int, reason: str) -> int:
        """Spend up to ``amount`` (clamped to the balance and >= 0). Returns the amount spent."""
        amount = min(max(0, int(amount)), self.balance())
        if amount:
            self._credits.apply(-amount, reason)
        return amount

    def buy_favor(self, amount: int) -> dict:
        """Invest in favor — compounds into a discount on every future demand. No-op if over."""
        if self._over():
            return self.summary()
        self.favor += self._spend(amount, "rent:favor")
        return self.summary()

    def tribute(self, amount: int) -> dict:
        """Fund her bull — bleeds to the findom counter, hotter breeding, buys him nothing."""
        if self._over():
            return self.summary()
        spent = self._spend(amount, "rent:tribute")
        if spent:
            self.tributed = True
            self.bled += spent
            self._memory.bump(signals.DRAINED, spent)
        return self.summary()

    def treat_self(self, amount: int) -> dict:
        """A scrap/peek now — instant, the worst long-term value. No-op if over."""
        if self._over():
            return self.summary()
        self._spend(amount, "rent:self")
        return self.summary()

    def close_cycle(self) -> CycleResult:
        """Settle the rent. Cover the effective demand → kept (a scrap granted, the strike cleared,
        the demand escalates); fall short → a strike (two in a row or broke, she leaves)."""
        if self._over():
            eff = self.effective_demand()
            return self._result(self.cycle, eff, False, self._left_line(), False)
        settled, eff = self.cycle, self.effective_demand()
        if self.balance() >= eff:
            self._credits.apply(-eff, "rent:rent")
            self.sustained += 1
            self.strikes = 0
            line = self._rng.choice(_HOT_SCRAP_LINES if self.tributed else _SCRAP_LINES)
            self._advance(escalate=True)
            return self._result(settled, eff, True, line, True)
        self.strikes += 1
        if self.strikes >= self.STRIKES_TO_LEAVE or self.balance() <= 0:
            self.bind = LEFT
            return self._result(settled, eff, False, self._left_line(), False)
        self._advance(escalate=False)
        return self._result(settled, eff, False, self._rng.choice(_STRIKE_LINES), False)

    def _advance(self, *, escalate: bool) -> None:
        self.cycle += 1
        if escalate:
            self.demand = min(self.DEMAND_CAP, round(self.demand * self.DEMAND_GROWTH))
        self.labor_left = self.MAX_LABOR
        self.tributed = False

    def _left_line(self) -> str:
        return self._rng.choice(_LEFT_LINES)

    def _result(self, cycle: int, demand: int, paid: bool, line: str, scrap: bool) -> CycleResult:
        return CycleResult(cycle=cycle, demand=demand, paid=paid, bind=self.bind, line=line,
                           scrap=scrap, sustained=self.sustained)

    def demand_line(self) -> str:
        """Vesper's opening demand for the cycle — escalating rival/transactional register."""
        if self.bind == LEFT:
            return "She's gone."
        eff = self.effective_demand()
        if self.sustained >= 4:
            return f"Rent's {eff} now — and you'll find it, because you can't lose me. Pay."
        if self.sustained >= 2:
            return f"{eff} this cycle. You're in deep now. Thank me for taking it."
        return f"Rent's {eff}. You pay to keep me here. That's the arrangement."

    def summary(self) -> dict:
        discount = min(self.FAVOR_MAX_DISCOUNT, self.favor / self.FAVOR_FULL)
        return {"cycle": self.cycle, "demand": self.effective_demand(), "base_demand": self.demand,
                "balance": self.balance(), "favor": self.favor, "labor_left": self.labor_left,
                "strikes": self.strikes, "sustained": self.sustained, "bled": self.bled,
                "tributed": self.tributed, "bind": self.bind, "discount": round(discount, 3),
                "line": self.demand_line()}
