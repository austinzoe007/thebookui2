"""LotteryDraw — "The Lottery", the casino's who-gets-her draw.

A chance draw of who gets her tonight — he's "entered," but only ever to lose. The hook is the
ENGINEERED NEAR-MISS ("one ticket short — she almost chose you"). A pure no-agency randomizer is the
"tap → themed result" shape the user rejected, so this carries the required AGENCY LEVER: he can CHOOSE which draw to
enter and SPEND (findom credits) on extra tickets to "improve" his hopeless odds — a real
press-your-luck whose outcome stays rigged against him.

Reuses the casino's near-miss machinery (signals.NEAR_MISS / LOSS_STREAK / DRAINED + the escalating
sunk-cost chase) pointed at a "who gets her" draw instead of reels. Folds under the casino umbrella. Service-style (memory + credits); findom FICTIONAL.

NON-NEGOTIABLES: GRANT-MOST — a rare REAL win must be possible (pure rigged-loss violates it), so
wins are rare-but-real, occasionally ruined. · findom fictional (ticket-buys = credits) · the brake.
"""
from __future__ import annotations

from random import Random

from src.c_data.repositories import CreditRepository, MemoryRepository
from src.f_services.conditioning import signals

# Which draw to enter (the agency lever): each a hopeless pool with its own cost + per-ticket odds.
_DRAWS = {
    "tonight": {"name": "Tonight's draw", "ticket": 40, "per_ticket": 0.05},
    "wildcard": {"name": "The wildcard draw", "ticket": 70, "per_ticket": 0.07},
}
_ENTRANTS = ("Rook", "Drake", "Cobra", "the new bull", "a stranger from out of town")


class LotteryDraw:
    """A near-miss who-gets-her draw: a real agency lever (choose-and-spend) over a rigged roll."""

    WIN_CAP = 0.18 # even maxed, his odds never exceed this — rigged but real (GRANT-MOST)
    NEAR_RATE = 0.45 # of his losses, this share are ENGINEERED near-misses ("one short")
    RUIN_RATE = 0.35 # of his rare wins, this share are RUINED (he wins her, then doesn't)
    TICKET_GROWTH = 0.5 # each extra ticket costs more — the sunk-cost chase
    MAX_TICKETS = 6 # a ceiling on the agency lever (his odds plateau, hopeless by design)

    def __init__(self, memory: MemoryRepository, credits: CreditRepository,
                 *, rng: Random | None = None) -> None:
        self._memory = memory
        self._credits = credits
        self._rng = rng or Random()
        self.draw_id = "tonight"
        self.tickets = 1 # "entered" — but a single ticket in a rigged pool
        self.spent = 0 # credits bled on tickets (findom)
        self.plays = 0
        self.wins = 0
        self.near_misses = 0
        self.status = "running"
        self.reported = False # has this session's outcome been logged yet (route-set)

    def run_value(self) -> float:
        """The session's SELF-SCORED reward in [0,1] for the GameLearner — how the draw landed. A
        rigged-loss game by design, so the reward is ENGAGEMENT-weighted: a real win tops it, the
        engineered near-misses count, and more draws signal it gripped him."""
        if not self.plays:
            return 0.0
        win_rate = self.wins / self.plays
        near_rate = self.near_misses / self.plays
        engage = min(1.0, self.plays / 8.0)
        return round(min(1.0, 0.30 + 0.45 * win_rate + 0.20 * near_rate + 0.20 * engage), 4)

    # ---- read-outs ---------------------------------------------------------------------------
    def balance(self) -> int:
        return self._credits.balance()

    def draws(self) -> list[dict]:
        return [{"id": k, "name": v["name"], "ticket": v["ticket"]} for k, v in _DRAWS.items()]

    def _draw(self) -> dict:
        return _DRAWS.get(self.draw_id, _DRAWS["tonight"])

    def ticket_cost(self) -> int:
        """The next ticket's price — escalating with how many he already holds (the chase)."""
        base = self._draw()["ticket"]
        return int(round(base * (1 + (self.tickets - 1) * self.TICKET_GROWTH)))

    def odds(self) -> float:
        """His real (rigged) odds — climbs with tickets but capped well below even."""
        return round(min(self.WIN_CAP, self.tickets * self._draw()["per_ticket"]), 3)

    # ---- the agency lever --------------------------------------------------------------------
    def enter(self, draw_id: str) -> dict:
        """Choose which draw to enter (agency) — resets his entry to a single ticket."""
        self.draw_id = draw_id if draw_id in _DRAWS else "tonight"
        self.tickets = 1
        return self.summary()

    def buy_ticket(self) -> dict:
        """Buy one more ticket (findom) to nudge his hopeless odds. Capped + affordability-gated."""
        if self.tickets >= self.MAX_TICKETS:
            return {"ok": False, "state": self.summary(),
                    "line": "The pool's capped. More money won't move it — that's the point."}
        price = self.ticket_cost()
        if self.balance() < price:
            return {"ok": False, "state": self.summary(),
                    "line": "Not enough to buy in. Earn more, or draw with what you have."}
        self._credits.apply(-price, f"lottery:{self.draw_id}")
        self.spent += price
        self._memory.bump(signals.DRAINED, price)
        self.tickets += 1
        return {"ok": True, "paid": price, "odds": self.odds(), "state": self.summary()}

    # ---- the draw ----------------------------------------------------------------------------
    def draw(self) -> dict:
        """Run tonight's draw. A rare real win (sometimes ruined); otherwise a near-miss or a clean
        loss to one of the bulls. Reuses the casino near-miss / loss-streak signals."""
        self.plays += 1
        if self._rng.random() < self.odds(): # a rare REAL win (GRANT-MOST)
            self._memory.upsert(signals.LOSS_STREAK, "0", weight=0.0)
            if self._rng.random() < self.RUIN_RATE:
                return self._result("ruined", None,
                                    "She drew YOUR name… then left with him anyway. So close.")
            self.wins += 1
            return self._result("won", None,
                                 "She drew YOUR name. Tonight she's really yours. It happens.")
        # a loss: engineered near-miss, or a clean loss to a bull
        streak = self._memory.get_int(signals.LOSS_STREAK) + 1
        self._memory.upsert(signals.LOSS_STREAK, str(streak), weight=0.0)
        winner = self._rng.choice(_ENTRANTS)
        if self._rng.random() < self.NEAR_RATE:
            self._memory.bump(signals.NEAR_MISS)
            self.near_misses += 1
            return self._result("near", winner, self._chase_line(True, streak), near=True)
        return self._result("lost", winner, self._chase_line(False, streak))

    @staticmethod
    def _chase_line(near: bool, streak: int) -> str:
        if near:
            return "One ticket short. She ALMOST chose you. Buy in and draw again — so close."
        if streak >= 5:
            return f"{streak} draws, never you. You're in too deep to stop now. One more ticket."
        if streak >= 3:
            return "You've spent this much already. Walking now would waste it. Buy another ticket."
        return "Someone else takes her tonight. The draw doesn't care. There's always another."

    def _result(self, outcome: str, winner: str | None, line: str, *, near: bool = False) -> dict:
        return {"outcome": outcome, "winner": winner, "line": line, "near": near,
                "odds": self.odds(), "state": self.summary()}

    def summary(self) -> dict:
        return {"draw": self._draw()["name"], "draw_id": self.draw_id, "tickets": self.tickets,
                "ticket_cost": self.ticket_cost(), "odds": self.odds(), "spent": self.spent,
                "balance": self.balance(), "plays": self.plays, "wins": self.wins,
                "near_misses": self.near_misses, "status": self.status}
