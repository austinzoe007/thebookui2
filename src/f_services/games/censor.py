"""CensorGame — the earn-a-peek currency.

The home of the reward currency nearly every game reuses. The explicit scene plays CENSORED (the
director's ``s.censored`` blur — "you don't deserve to look"); he never just *sees* her with the
bull. He accrues **uncensor-credits** two ways — by PERFORMING (obedience: a task/edge/mantra obeyed
→ ``earn()``) or by PAYING (Pay-Per-View: fictional credits → ``buy()``) — then SPENDS one to peel
the censor (``reveal()``). Reveals are METERED by reveal-fatigue (~3-5 opens a window, then it
re-censors), so the skill is allocation under scarcity: small peeks now vs saving the money-shot.

This is the pure CURRENCY engine (memory counters + the credit ledger; no LLM/web/live-state). The
live wiring lifts the blur via ``director.censor(s, on=False)`` and tracks the per-session
fatigue count on the session; this engine owns only earn/buy/spend + the fatigue gate, so it is
unit-testable. GRANT-MOST holds: the uncensor is GRANTED on performance — gating is the tease, not a
wall (a ruined/denied finish censors elsewhere). Findom stays FICTIONAL — ``buy()`` only ever moves
``CreditRepository`` credits. The Eye-Drops gaze-peek variant (hardware-gated) reuses ``reveal()``
(gaze replaces the credit spend); deferred.
"""
from __future__ import annotations

import logging

from src.c_data.repositories import CreditRepository, MemoryRepository
from src.f_services.conditioning import signals

log = logging.getLogger(__name__)

# PPV price of one uncensor-credit, tiered by the cumulative findom bleed (the deeper he is in, the
# more a peek costs — "pay more, and thank them for it"). Mirrors casino_service._FINDOM_TIERS.
_COST_TIERS: list[tuple[int, int]] = [(0, 25), (300, 40), (1500, 60), (5000, 100)]


class CensorGame:
    # reveals allowed per session window before it re-censors (the spec's "~3-5 opens"). The live
    # wiring resets the per-session count each session, so this caps peeks WITHIN one sitting.
    FATIGUE_CAP = 4

    def __init__(self, memory: MemoryRepository, credits: CreditRepository) -> None:
        self._memory = memory
        self._credits = credits

    # --- the currency -----------------------------------------------------------------------------
    def credits_held(self) -> int:
        """Uncensor-credits he holds right now (accrued by earn/buy, spent on reveal)."""
        return self._memory.get_int(signals.PEEK_CREDITS)

    def cost(self) -> int:
        """The PPV price of one peek — tiered up by how much he's already bled to the bulls."""
        drained = self._memory.get_int(signals.DRAINED)
        price = _COST_TIERS[0][1]
        for floor, p in _COST_TIERS:
            if drained >= floor:
                price = p
        return price

    # --- accrue -----------------------------------------------------------------------------------
    def earn(self, reason: str = "perform") -> int:
        """Perform-to-earn: obedience (a completed task / held edge / recited mantra) buys ONE
        uncensor-credit for free. Returns the new credit total."""
        self._memory.bump(signals.PEEKS_EARNED)
        held = self._memory.bump(signals.PEEK_CREDITS)
        log.info("peek earned (%s) -> %d held", reason, held)
        return held

    def buy(self) -> dict:
        """Pay-Per-View: spend fictional credits for ONE uncensor-credit. GUARDED — a peek he can't
        afford is refused (CreditRepository.apply clamps at 0, so an unguarded spend would silently
        zero him). The spend feeds the findom bleed (signals.DRAINED). Returns the outcome."""
        cost = self.cost()
        balance = self._credits.balance()
        if balance < cost:
            return {"ok": False, "reason": "broke", "balance": balance, "cost": cost,
                    "credits": self.credits_held()}
        balance = self._credits.apply(-cost, "peek:ppv")
        self._memory.bump(signals.DRAINED, cost) # the cumulative findom bleed
        self._memory.bump(signals.PEEKS_PAID)
        held = self._memory.bump(signals.PEEK_CREDITS)
        log.info("peek bought for %d credits -> %d held, balance %d", cost, held, balance)
        return {"ok": True, "reason": "paid", "balance": balance, "cost": cost, "credits": held}

    # --- spend (lift the censor), metered by reveal-fatigue ---------------------------------------
    def reveal(self, peeks_used: int) -> dict:
        """Spend ONE uncensor-credit to peel the censor. Refused if the window is fatigued (~3-5
        opens this session, then it re-censors) or he holds no credit. On ``ok`` the live wiring
        lifts the blur (``director.censor(s, on=False)``) + increments the session's peek count.
        ``peeks_used`` is that per-session count (kept off this engine so it stays pure)."""
        held = self.credits_held()
        if peeks_used >= self.FATIGUE_CAP:
            return {"ok": False, "reason": "fatigued", "credits": held, "peeks_left": 0}
        if held <= 0:
            return {"ok": False, "reason": "no_credit", "credits": 0,
                    "peeks_left": self.FATIGUE_CAP - peeks_used}
        held = self._memory.bump(signals.PEEK_CREDITS, -1)
        return {"ok": True, "reason": "revealed", "credits": held,
                "peeks_left": self.FATIGUE_CAP - (peeks_used + 1)}

    def refund(self) -> int:
        """Give an uncensor-credit back — the route calls this if a reveal's blur-lift didn't land
        (a session that raced into a terminal phase between the spend and the lift)."""
        return self._memory.bump(signals.PEEK_CREDITS)

    def state(self, peeks_used: int) -> dict:
        """The earn-a-peek panel for the UI: what he holds, the PPV price, his balance, peeks left
        in the window, and whether a reveal is possible right now."""
        held = self.credits_held()
        peeks_left = max(0, self.FATIGUE_CAP - peeks_used)
        return {"credits": held, "cost": self.cost(), "balance": self._credits.balance(),
                "earned": self._memory.get_int(signals.PEEKS_EARNED),
                "paid": self._memory.get_int(signals.PEEKS_PAID),
                "peeks_left": peeks_left, "fatigued": peeks_left == 0,
                "can_reveal": held > 0 and peeks_left > 0}
