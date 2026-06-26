"""SpinTheSlut — Roulette "Spin the Slut", a BETTING wheel (not the JOI one).

The wheel assigns bulls to her holes (mouth / pussy / ass) and rotates them — musical-holes — and he
places roulette-style bets on who's breeding the PUSSY when it lands. Real roulette math mapped onto
the rotation:
  STRAIGHT (inside) — a specific bull in the pussy; pays STRAIGHT_PAYOUT:1.
  GROUP (outside) — a bull from one half of the stable breeds her; pays 1:1.
A "miss" pocket (the green zero — she's passed over this spin) is the house edge; a landed bull
breeds her (signals.BREEDING — the spectacle, GRANT-MOST). Chips are in-app credits (findom
FICTIONAL); a net-losing spin bleeds to signals.DRAINED.

⚠ DISTINCT from FapRouletteService (the arcade/JOI mode) — this is its own betting wheel with its
own surface (/spin-the-slut), never reusing that engine or its template.

NON-NEGOTIABLES: findom fictional · consent double-gate (her + bulls real) · GRANT-MOST (a bull
breeds most spins) · the brake · **task limits** — anal is graded/gated HIGH, so the ass assignment carries an `ass_graded_high` flag for the UI to
gate. The per-hole / per-bull scenes are placeholder/generated content.
"""
from __future__ import annotations

from random import Random

from src.c_data.repositories import CreditRepository, MemoryRepository
from src.f_services.conditioning import signals

_BULLS = ("Rook", "Drake", "Cobra", "Titan", "Vex", "the new bull")
_GROUPS = ("the regulars", "the newcomers") # the two outside-bet halves of the stable


class SpinTheSlut:
    """A roulette betting wheel: bet who breeds the pussy when the musical-holes spin lands."""

    STRAIGHT_PAYOUT = 5 # a straight-up "this bull in the pussy" pays 5:1 (true 1/7 → edge)

    def __init__(self, memory: MemoryRepository, credits: CreditRepository, *,
                 rng: Random | None = None) -> None:
        self._memory = memory
        self._credits = credits
        self._rng = rng or Random()
        self._bets: list[dict] = []
        self.spins = 0
        self.breeds = 0
        self.last: dict | None = None

    # ---- read-outs ---------------------------------------------------------------------------
    def balance(self) -> int:
        return self._credits.balance()

    def bulls(self) -> list[dict]:
        return [{"idx": i, "name": n, "group": self._group_of(i)} for i, n in enumerate(_BULLS)]

    def groups(self) -> list[dict]:
        return [{"idx": i, "name": n} for i, n in enumerate(_GROUPS)]

    def staked(self) -> int:
        return sum(b["amount"] for b in self._bets)

    def _group_of(self, idx: int) -> int:
        return 0 if idx < len(_BULLS) // 2 else 1

    # ---- betting -----------------------------------------------------------------------------
    def place_straight(self, bull_idx: int, amount: int) -> dict:
        """Inside bet: a specific bull breeds the pussy (pays STRAIGHT_PAYOUT:1)."""
        return self._place("straight", int(bull_idx), amount, len(_BULLS))

    def place_group(self, group_idx: int, amount: int) -> dict:
        """Outside bet: a bull from this half of the stable breeds her (pays 1:1)."""
        return self._place("group", int(group_idx), amount, len(_GROUPS))

    def _place(self, kind: str, target: int, amount: int, ceiling: int) -> dict:
        if not 0 <= target < ceiling:
            return {"ok": False, "line": "No such thing to bet on.", "state": self.summary()}
        amount = max(1, int(amount))
        if self.balance() < amount:
            return {"ok": False, "line": "Not enough credits for that bet.",
                    "state": self.summary()}
        self._credits.apply(-amount, f"spin:{kind}")
        self._bets.append({"type": kind, "target": target, "amount": amount})
        return {"ok": True, "state": self.summary()}

    def clear_bets(self) -> dict:
        """Refund the chips on the table (before a spin)."""
        for b in self._bets:
            self._credits.apply(b["amount"], "spin:clear")
        self._bets = []
        return {"ok": True, "state": self.summary()}

    # ---- the spin ----------------------------------------------------------------------------
    def _assign(self, pocket: int, miss: bool) -> dict:
        """Who's in which hole this spin. ass is flagged graded-high for the UI to gate."""
        if miss:
            return {"pussy": None, "mouth": None, "ass": None, "ass_graded_high": True}
        n = len(_BULLS)
        return {"pussy": _BULLS[pocket], "mouth": _BULLS[(pocket + 1) % n],
                "ass": _BULLS[(pocket + 2) % n], "ass_graded_high": True}

    def spin(self) -> dict:
        """Spin the wheel — resolve the bets, breed her on a landed bull, rotate the holes."""
        if not self._bets:
            return {"ok": False, "line": "Place a bet on the table first.", "state": self.summary()}
        pocket = self._rng.randint(0, len(_BULLS)) # == len(_BULLS) → the miss (green zero)
        miss = pocket == len(_BULLS)
        staked = self.staked()
        returned = 0
        for b in self._bets:
            win = False
            if not miss and b["type"] == "straight" and b["target"] == pocket:
                win, pay = True, b["amount"] * (self.STRAIGHT_PAYOUT + 1)
            elif not miss and b["type"] == "group" and self._group_of(pocket) == b["target"]:
                win, pay = True, b["amount"] * 2
            if win:
                self._credits.apply(pay, f"spin:{b['type']}_win")
                returned += pay
        net = returned - staked
        if net < 0:
            self._memory.bump(signals.DRAINED, -net)
        assign = self._assign(pocket, miss)
        if not miss:
            self._memory.bump(signals.BREEDING, 1)
            self.breeds += 1
        self.spins += 1
        self._bets = []
        self.last = {"pocket": None if miss else _BULLS[pocket], "miss": miss, "assign": assign,
                     "net": net, "breeds": not miss, "line": self._line(miss, assign, net)}
        return {"ok": True, **self.last, "state": self.summary()}

    def _line(self, miss: bool, assign: dict, net: int) -> str:
        if miss:
            return "The ball skips her holes — passed over this spin. The table clears."
        money = (f"You're up {net}." if net > 0 else
                 (f"Down {-net}." if net < 0 else "You break even."))
        return f"{assign['pussy']} lands in the pussy and breeds her. {money}"

    # ---- summary -----------------------------------------------------------------------------
    def summary(self) -> dict:
        return {"bets": list(self._bets), "staked": self.staked(), "balance": self.balance(),
                "spins": self.spins, "breeds": self.breeds, "last": self.last,
                "straight_payout": self.STRAIGHT_PAYOUT}
