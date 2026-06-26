"""MakingRent — the financial-desperation standout.

You're broke; the only way to keep the lights on — rent, bills, debt — is HER selling herself.
You're the booker. A survival economy with
three coupled pressures:

  DEPRAVITY → INCOME — each act tier prices higher, so escalating depravity IS the income curve. To
                       make rent you push her further; higher tiers unlock as her corruption climbs.
  THE LOVE-METER — the emergent cost: as she escalates she starts catching feelings for the
                       clients/a regular. It only creeps; pay the rent and she cools a little ("just
                       work"), miss it and the stress keeps it high. Tip it over → she leaves.
  THE BILL CLOCK — rent comes due every week and grows. Can't pay → a strike; two strikes →
                       eviction (economic ruin).

Two failures (evicted = economic loss · she_left = she fell for a client) and one sweet spot:
survive TARGET_WEEKS while keeping her — used up funding you, but still yours.

This is the **inverse of findom** (she earns, you're still ruined/excluded), so the survival cash is
its own internal ledger — NOT the CreditRepository findom pool. Pure engine (no rng/repos): scripted
act tiers + a deterministic economy. The corruption staircase names mirror
(choukyou → kairaku-ochi → mesu-ochi). NON-NEGOTIABLES: adults only · T4
ceiling · findom fictional · love-core (she stays loving) · the brake. Adults only.
"""
from __future__ import annotations

# The depravity ladder = the income curve. Each act: what it pays, how much it creeps her love for
# the clients, how much it corrupts her (gates the higher tiers), and the corruption it needs first.
_ACTS = (
    {"id": "date", "name": "a paid date", "pay": 70, "love": 0.06, "depr": 0.10, "gate": 0.0},
    {"id": "regular", "name": "a regular", "pay": 120, "love": 0.10, "depr": 0.12, "gate": 0.0},
    {"id": "party", "name": "a party", "pay": 200, "love": 0.07, "depr": 0.18, "gate": 0.30},
    {"id": "rough", "name": "rough trade", "pay": 300, "love": 0.04, "depr": 0.22, "gate": 0.55},
    {"id": "breeding", "name": "a breeding", "pay": 420, "love": 0.15, "depr": 0.25, "gate": 0.70},
)


def _stage(corruption: float) -> str:
    """The corruption staircase, named."""
    if corruption < 0.33:
        return "resisting"
    if corruption < 0.66:
        return "kairaku-ochi (slipping)"
    if corruption < 0.90:
        return "deep"
    return "mesu-ochi (fallen)"


class MakingRent:
    """A survival-economy booker loop: escalate her depravity for cash, manage the love it costs."""

    RENT_START = 200
    RENT_GROWTH = 1.15 # the rent grows every week — the debt spiral
    WEEK_SESSIONS = 3 # rent comes due every three bookings
    STRIKES_TO_EVICT = 2 # two missed rents → eviction
    LOVE_LEAVE = 1.0 # her love for the clients at/above this → she leaves
    LOVE_COOL = 0.92 # paying the rent cools her a little ("it's just work")
    TARGET_WEEKS = 4 # survive this many weeks with her → safe-harbor (the win)
    START_CASH = 100
    START_DEBT = 150 # he's already behind

    def __init__(self) -> None:
        self.cash = self.START_CASH
        self.debt = self.START_DEBT
        self.rent = self.RENT_START
        self.love = 0.0 # her creeping love for the clients (the cost)
        self.corruption = 0.0 # how far she's fallen (gates the acts)
        self.sessions = 0
        self.week = 0
        self.strikes = 0
        self.status = "running" # running · evicted · she_left · safe_harbor
        self.line = ""
        self.reported = False # has this run's outcome been logged to the GameLearner (route-set)

    def run_value(self) -> float:
        """The run's SELF-SCORED reward in [0,1] for the GameLearner — did the survival booker LAND.
        Safe-harbor (survived with her) is the win; the failure ends score lower but scale with the
        weeks survived (a long desperate run engaged more than an instant collapse)."""
        span = min(1.0, self.week / self.TARGET_WEEKS)
        if self.status == "safe_harbor":
            return 0.9
        if self.status == "she_left":
            return round(0.30 + 0.40 * span, 4)
        if self.status == "evicted":
            return round(0.15 + 0.35 * span, 4)
        return round(0.30 + 0.30 * span, 4) # not resolved (abandoned) — weak

    # ---- read-outs ---------------------------------------------------------------------------
    def _act(self, act_id: str) -> dict | None:
        return next((dict(a) for a in _ACTS if a["id"] == act_id), None)

    def acts(self) -> list[dict]:
        """Every act tier with whether her corruption has unlocked it yet."""
        return [{**a, "unlocked": self.corruption >= a["gate"]} for a in (dict(x) for x in _ACTS)]

    def _over(self) -> bool:
        return self.status != "running"

    # ---- the loop ----------------------------------------------------------------------------
    def book(self, act_id: str) -> dict:
        """Book her a session at an act tier. Earns cash + corrupts her + creeps her love. Higher
        tiers must be unlocked by her corruption. Every WEEK_SESSIONS bookings, rent comes due."""
        if self._over():
            return {"ok": False, "line": "", "state": self.summary()}
        act = self._act(act_id)
        if act is None:
            return {"ok": False, "line": "No such booking.", "state": self.summary()}
        if self.corruption < act["gate"]:
            return {"ok": False, "state": self.summary(),
                    "line": f"She won't do {act['name']} yet — she's not that far gone."}
        self.cash += act["pay"]
        self.love = round(min(1.0, self.love + act["love"]), 3)
        self.corruption = round(min(1.0, self.corruption + act["depr"]), 3)
        self.sessions += 1
        line = f"She turns {act['name']} — +{act['pay']}. {self._stage_note(act)}"
        if self.love >= self.LOVE_LEAVE: # she fell for a client → she leaves
            self.status = "she_left"
            self.line = self._verdict()
            return {"ok": True, "rent_due": False, "line": self.line, "state": self.summary()}
        rent_event = None
        if self.sessions % self.WEEK_SESSIONS == 0: # a week passes — rent is due
            rent_event = self._rent_due()
        if self.status == "running" and self.week >= self.TARGET_WEEKS:
            self.status = "safe_harbor"
            self.line = self._verdict()
            return {"ok": True, "rent_due": bool(rent_event), "line": self.line,
                    "state": self.summary()}
        self.line = (rent_event or line)
        return {"ok": True, "rent_due": bool(rent_event), "line": self.line,
                "state": self.summary()}

    def _rent_due(self) -> str:
        self.week += 1
        if self.cash >= self.rent:
            self.cash -= self.rent
            if self.debt and self.cash > 0: # chip at the debt when flush
                paid = min(self.debt, self.cash)
                self.debt -= paid
                self.cash -= paid
            self.love = round(self.love * self.LOVE_COOL, 3) # she cools — "just work"
            event = f"Rent week {self.week}: paid {self.rent}. The lights stay on."
        else:
            self.strikes += 1
            self.debt += (self.rent - self.cash)
            self.cash = 0
            if self.strikes >= self.STRIKES_TO_EVICT:
                self.status = "evicted"
                return self._verdict()
            event = (f"Rent week {self.week}: SHORT. Strike {self.strikes}/"
                     f"{self.STRIKES_TO_EVICT}, debt now {self.debt}.")
        self.rent = round(self.rent * self.RENT_GROWTH)
        return event

    def _stage_note(self, act: dict) -> str:
        return f"She's {_stage(self.corruption)}."

    def _verdict(self) -> str:
        if self.status == "safe_harbor":
            return (f"{self.TARGET_WEEKS} weeks. The lights are still on, and she's still yours — "
                    "used up funding your survival, but she stayed. You made it, together.")
        if self.status == "evicted":
            return ("The notice is on the door. You couldn't make rent even off her body, and now "
                    "there's nothing left. Ruined.")
        if self.status == "she_left":
            return ("She's gone — caught feelings and walked into a regular's arms. The thing "
                    "keeping you afloat was the thing taking her. Alone, and still broke.")
        return ""

    # ---- summary -----------------------------------------------------------------------------
    def summary(self) -> dict:
        return {"cash": self.cash, "debt": self.debt, "rent": self.rent,
                "love": round(self.love, 3),
                "corruption": round(self.corruption, 3), "stage": _stage(self.corruption),
                "sessions": self.sessions, "week": self.week, "target_weeks": self.TARGET_WEEKS,
                "strikes": self.strikes, "status": self.status, "line": self.line}
