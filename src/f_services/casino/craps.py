"""Craps — game night with the guys, bulls as the shooters.

Real craps (come-out / point / seven-out — a true betting dice game) with his friends as the
shooters and the women on the table. The shooter is a BULL; **making his point = he breeds her**
(the spectacle, and the bull's tally ticks); a **hot streak** = the room piles on; **seven-out** =
his run ends and the dice — and her — pass to the next bull. The cuck bets the PASS LINE on each
bull's run; he never shoots. Women rotate through as the dice pass.

The twist: betting the pass line means he profits (credits) exactly when a bull breeds her — he's at
the rail funding and cheering his friends breeding the women. A lost bet (craps / seven-out) bleeds
to signals.DRAINED; a point made breeds her (signals.BREEDING). findom FICTIONAL (pass-line bets are
in-app credits).

NON-NEGOTIABLES: findom fictional · the shooters are invented handles · GRANT-MOST (a bull breeds
often — the spectacle is the grant) · love-core · the brake. The shooter-run scenes are
placeholder/generated content.
"""
from __future__ import annotations

from random import Random

from src.c_data.repositories import CreditRepository, MemoryRepository
from src.f_services.conditioning import signals

_SHOOTERS = ("Rook", "Drake", "Cobra", "Titan") # the bull shooters (invented handles)
_WOMEN = ("Nova", "Indigo", "Vesper") # the women who rotate as the dice pass


class CrapsTable:
    """Pass-line craps with bull shooters — make the point = he breeds her; seven-out passes on."""

    def __init__(self, memory: MemoryRepository, credits: CreditRepository, *,
                 rng: Random | None = None) -> None:
        self._memory = memory
        self._credits = credits
        self._rng = rng or Random()
        self.shooter_idx = 0
        self.woman_idx = 0
        self.phase = "comeout" # comeout · point
        self.point: int | None = None
        self.bet = 0 # the pass-line bet for this come-out
        self.hot = 0 # the shooter's consecutive pass wins (the room piles on)
        self.breeds = 0 # breedings this session (bull made his point)
        self.last_roll: tuple[int, int] | None = None
        self.outcome = ""
        self.line = ""

    # ---- read-outs ---------------------------------------------------------------------------
    def balance(self) -> int:
        return self._credits.balance()

    def shooter(self) -> str:
        return _SHOOTERS[self.shooter_idx % len(_SHOOTERS)]

    def woman(self) -> str:
        return _WOMEN[self.woman_idx % len(_WOMEN)]

    # ---- betting -----------------------------------------------------------------------------
    def place(self, amount: int) -> dict:
        """Place (add to) the pass-line bet — only on a come-out, before the roll (findom)."""
        if self.phase != "comeout":
            return {"ok": False, "line": "The point's set — the pass-line bet is locked. Roll.",
                    "state": self.summary()}
        amount = max(1, int(amount))
        if self.balance() < amount:
            return {"ok": False, "line": "Not enough credits for that bet.",
                    "state": self.summary()}
        self._credits.apply(-amount, "craps:pass")
        self.bet += amount
        return {"ok": True, "state": self.summary()}

    def clear_bet(self) -> dict:
        """Take the pass-line bet back — come-out only (pre-roll, so no information's been gained;
        once the point is set the bet is in action and stays). Mirrors SpinTheSlut.clear_bets."""
        if self.phase == "comeout" and self.bet:
            self._credits.apply(self.bet, "craps:clear")
            self.bet = 0
        return {"ok": True, "state": self.summary()}

    # ---- the dice ----------------------------------------------------------------------------
    def roll(self) -> dict:
        """Roll the bull's dice and resolve the pass line + the breeding spectacle."""
        d1, d2 = self._rng.randint(1, 6), self._rng.randint(1, 6)
        self.last_roll = (d1, d2)
        total = d1 + d2
        if self.phase == "comeout":
            if total in (7, 11):
                return self._win("natural", total)
            if total in (2, 3, 12):
                return self._lose("craps", total, pass_dice=False)
            self.point = total
            self.phase = "point"
            return self._event("point_set", total,
                               f"The point is {total}. {self.shooter()} must hit it to breed her.")
        if total == self.point:
            return self._win("point_made", total)
        if total == 7:
            return self._lose("seven_out", total, pass_dice=True)
        return self._event("point_roll", total,
                           f"{total} — not the point, not a seven. {self.shooter()} shoots again.")

    # ---- resolution --------------------------------------------------------------------------
    def _win(self, outcome: str, total: int) -> dict:
        """The bull succeeds — he breeds her; the cuck's pass-line bet pays. He stays hot."""
        if self.bet:
            self._credits.apply(self.bet * 2, f"craps:{outcome}")
        self._memory.bump(signals.BREEDING, 1)
        self.breeds += 1
        self.hot += 1
        verb = "rolls a natural" if outcome == "natural" else f"makes his point ({total})"
        line = (f"{self.shooter()} {verb} — and breeds {self.woman()}. "
                f"Your pass-line bet pays. {'The room is hot.' if self.hot >= 2 else ''}").strip()
        self.bet = 0
        self.point = None
        self.phase = "comeout"
        return self._done(outcome, total, breeds=True, pass_result="win", line=line)

    def _lose(self, outcome: str, total: int, *, pass_dice: bool) -> dict:
        if self.bet:
            self._memory.bump(signals.DRAINED, self.bet)
        if pass_dice: # seven-out: his run ends, the dice and her pass on
            self.shooter_idx += 1
            self.woman_idx += 1
            self.hot = 0
            line = (f"Seven-out! {_SHOOTERS[(self.shooter_idx - 1) % len(_SHOOTERS)]}'s run ends. "
                    f"The dice — and {self.woman()} — pass to {self.shooter()}.")
        else: # craps on the come-out: bet lost, dice stay
            line = f"Craps — {total}. Your bet's gone, but {self.shooter()} keeps the dice."
        self.bet = 0
        self.point = None
        self.phase = "comeout"
        return self._done(outcome, total, breeds=False, pass_result="lose", line=line)

    def _event(self, outcome: str, total: int, line: str) -> dict:
        return self._done(outcome, total, breeds=False, pass_result="", line=line)

    def _done(self, outcome: str, total: int, *, breeds: bool, pass_result: str, line: str) -> dict:
        self.outcome = outcome
        self.line = line
        return {"roll": list(self.last_roll), "total": total, "outcome": outcome, "breeds": breeds,
                "pass_result": pass_result, "line": line, "state": self.summary()}

    # ---- summary -----------------------------------------------------------------------------
    def summary(self) -> dict:
        return {"shooter": self.shooter(), "woman": self.woman(), "phase": self.phase,
                "point": self.point, "bet": self.bet, "hot": self.hot, "breeds": self.breeds,
                "last_roll": list(self.last_roll) if self.last_roll else None,
                "outcome": self.outcome, "balance": self.balance(), "line": self.line}
