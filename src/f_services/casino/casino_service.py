"""CasinoService — the Huff-style slot played against the bulls.

Spins the 243-ways house-building machine and moves credits: a bet is deducted, any win paid back,
the net drain logged as conditioning (under the hood). A credit sink — watching the balance bleed to
the bulls IS the hierarchy. The full spin result (grid, free-spin frames, house reveals, wheel) is
returned so the web layer can animate it (symbols render as glyphs).
"""
from __future__ import annotations

import logging
import random
from dataclasses import dataclass

from src.c_data.repositories import CreditRepository, MemoryRepository
from src.d_learning.huff_slot import (
    FREE_SPINS_TRIGGER,
    JACKPOTS,
    WHEEL_TRIGGER,
    HuffSlot,
    SpinResult,
)
from src.f_services.conditioning import signals

log = logging.getLogger(__name__)

# casino-addiction mechanics, cuck-twisted — the manipulation AND the humiliation are the same beat.
# Real slot psychology applied to himself, consensually + brake-gated.
_NEAR_HARDHAT = FREE_SPINS_TRIGGER - 1 # 5 hard hats = ONE short of the free-spin build
_NEAR_BUZZSAW = WHEEL_TRIGGER - 1 # 2 buzz saws = ONE short of the wheel
_MAX_CHASE_BET = 500 # cap the escalating "chase" bet suggestion


# findom framing: the guide's commentary on the cumulative bleed-to-the-bulls — the "you'll pay"
# sting, escalating with the sunk cost (findom is FICTIONAL — in-app credits only).
_FINDOM_TIERS: list[tuple[int, str]] = [
    (0, "Every credit you lose here goes to the bulls. Start paying."),
    (300, "You've fed them {drained} already. They don't even notice. Keep pulling."),
    (1500, "{drained} gone to better men. This is what your money is for."),
    (5000, "{drained} drained into them — and you'll pay more, and thank them for it."),
]


def findom_line(drained: int) -> str:
    """The guide's findom taunt for the cumulative amount bled to the bulls (escalating tiers)."""
    line = _FINDOM_TIERS[0][1]
    for floor, txt in _FINDOM_TIERS:
        if drained >= floor:
            line = txt
    return line.format(drained=max(0, int(drained)))


@dataclass(frozen=True, slots=True)
class SpinOutcome:
    ok: bool
    balance: int
    bet: int
    win: int = 0
    top_jackpot: str | None = None
    result: SpinResult | None = None
    jackpot_moment_id: int | None = None
    message: str = ""
    # addiction mechanics: the near-miss tease, the loss-disguised-as-win, the chase
    near_miss: bool = False # one symbol short of a feature — "she almost chose you"
    ldw: bool = False # loss disguised as a win (0 < win < bet, celebrated anyway)
    streak: int = 0 # consecutive net-losing pulls (sunk-cost / chasing)
    suggested_bet: int = 0 # the escalating "chase it" bet nudge
    chase: str = "" # the sunk-cost / near-miss taunt line


class CasinoService:
    def __init__(
        self,
        credits: CreditRepository,
        memory: MemoryRepository,
        *,
        rng: random.Random | None = None,
    ) -> None:
        self._credits = credits
        self._memory = memory
        self._rng = rng or random.Random()

    def jackpots(self) -> dict[str, int]:
        return dict(JACKPOTS)

    def findom(self) -> dict:
        """The cumulative findom state + the guide's 'you'll pay' commentary, read from the
        ``conditioning.*`` counters the spins log under the hood."""
        drained = self._memory.get_int(signals.DRAINED)
        spins = self._memory.get_int(signals.SPINS)
        return {"drained": drained, "spins": spins, "line": findom_line(drained)}

    def spin(self, bet: int = 20) -> SpinOutcome:
        bet = max(1, int(bet))
        balance = self._credits.balance()
        if balance < bet:
            log.debug("spin refused: balance %d < bet %d", balance, bet)
            return SpinOutcome(False, balance, bet, message="Not enough credits.")
        balance = self._credits.apply(-bet, "slots:bet")
        res = HuffSlot(rng=self._rng).spin(bet)
        if res.total_win:
            reason = f"slots:{res.top_jackpot}" if res.top_jackpot else "slots:win"
            balance = self._credits.apply(res.total_win, reason)

        self._memory.bump(signals.SPINS, 1)
        self._memory.bump(signals.DRAINED, max(0, bet - res.total_win))
        near, ldw, streak, suggested, chase = self._mechanics(res, bet)
        log.info("spin bet=%d win=%d jackpot=%s near=%s ldw=%s streak=%d -> balance=%d",
                 bet, res.total_win, res.top_jackpot, near, ldw, streak, balance)
        return SpinOutcome(
            True, balance, bet, res.total_win, res.top_jackpot, res,
            message=self._message(res),
            near_miss=near, ldw=ldw, streak=streak, suggested_bet=suggested, chase=chase)

    def _mechanics(self, res: SpinResult, bet: int) -> tuple[bool, bool, int, int, str]:
        """Real slot-addiction psychology, cuck-twisted: the near-miss tease, the loss-disguised-
        as-win, and the sunk-cost loss-streak that escalates the 'chase' bet. Pure of FX (UI does
        that); logs the conditioning counters under the hood."""
        near = res.hardhats == _NEAR_HARDHAT or res.buzzsaws == _NEAR_BUZZSAW
        ldw = 0 < res.total_win < bet # "a win!" that is really a net loss
        net_loss = res.total_win < bet
        streak = self._memory.get_int(signals.LOSS_STREAK) + 1 if net_loss else 0
        self._memory.upsert(signals.LOSS_STREAK, str(streak), weight=0.0)
        if near:
            self._memory.bump(signals.NEAR_MISS)
        # chasing: each losing pull nudges a bigger bet (capped) — the escalation trap, opt-in
        suggested = min(_MAX_CHASE_BET, int(round(bet * (1 + min(streak, 6) * 0.5)))) if streak \
            else bet
        return near, ldw, streak, suggested, self._chase_line(near, ldw, streak)

    @staticmethod
    def _chase_line(near: bool, ldw: bool, streak: int) -> str:
        if near:
            return "She ALMOST chose you — one symbol short. So close. Pull again."
        if ldw:
            return "A win! …well — less than you bet. But it lit up, didn't it? Again."
        if streak >= 5:
            return f"{streak} pulls, nothing. You're in far too deep to walk now. Chase it."
        if streak >= 3:
            return "You've fed them this much already. Stopping now would waste it. One more."
        return ""

    @staticmethod
    def _message(res: SpinResult) -> str:
        if res.top_jackpot == "grand":
            return "GRAND — the bull blew the whole house down. The house still owns you."
        if res.top_jackpot:
            return f"{res.top_jackpot.upper()} jackpot — and still, you lose in the end."
        if res.free_spins:
            return "Hard hats! He's building on her. Watch the houses go up."
        if res.total_win:
            return f"A teasing +{res.total_win}. Keep pulling."
        return "Gone. The bulls always win."
