"""ThroughputEngine — the management/throughput floor.

ONE real-time routing/throughput mechanic with three SETTING skins:

  GANGBANG — Fluff the Queue: the cuck as unpaid logistics manager of his wife's gangbang.
              Waiting bulls boil over; he milks them (collects the load) and routes them on. He
              orchestrates it all, never gets a turn — the exclusion IS the mechanic.
  HOUSEHOLD — Free-Use Day: free-use demands interrupt; he services his own replacement.
  PARTY — The Party: guests circle; he works the room, steering the night out from under
              himself.

The loop is identical: demands ARRIVE on an escalating cadence, each with a PATIENCE meter rising
toward a boil-over; he SERVES them before
they boil. Let one boil over and it's a punishment (a strike). Get enough through → the night is
won (every load collected, and not one was his — GRANT-MOST: the throughput success is the payoff).
Too many boil-overs → it falls apart.

Pure of LLM/web/repos — the mechanic only; deterministic under an injected rng so the web layer can
drive ticks on a timer and the tests can script arrivals. The collected-load → breeding bump is the
web layer's job (it owns the signal namespace), mirroring the other games. Skill = prioritisation/
throughput under rising load (Diner-Dash/Overcooked); the mechanic embodies the kink (he services
everyone, is serviced by none).
"""
from __future__ import annotations

import threading
from dataclasses import dataclass
from random import Random

GANGBANG, HOUSEHOLD, PARTY = "gangbang", "household", "party"

_SETTINGS = {
    GANGBANG: {
        "title": "Fluff the Queue",
        "subject": "Nova",
        "serve": "Milk",
        "blurb": "She's being taken by all of them. You run the floor — milk the bulls before "
                 "they boil over, route them on, and never once get a turn.",
        "kinds": ("a fresh bull", "the big one", "an eager one", "a regular", "the rough one",
                  "a young buck"),
        "boil": "boiled over — he takes it out on you, then on her, rough.",
        "win": "You got her through the night. Every load collected, and none of them yours.",
        "lose": "It fell apart. The bulls turned on you — and you earned it.",
    },
    HOUSEHOLD: {
        "title": "Free-Use Day",
        "subject": "Nova",
        "serve": "Handle",
        "blurb": "She's free-use today. Keep the house running and serve their access to her — "
                 "the better you enable your own replacement, the better you do.",
        "kinds": ("let a bull in", "prep her", "fetch for them", "clean up after", "the doorbell",
                  "a demand from upstairs"),
        "boil": "went unhandled — she's displeased, and a bull takes it out on you.",
        "win": "A day run smoothly. You facilitated your own erasure flawlessly.",
        "lose": "You dropped too much. The day collapsed around you.",
    },
    PARTY: {
        "title": "The Party",
        "subject": "Nova",
        "serve": "Attend",
        "blurb": "Everyone knows. She's the centerpiece; bulls circle. Work the room, steer the "
                 "night toward her being taken, while your own standing quietly recedes.",
        "kinds": ("a guest needs a drink", "introduce her", "take the coats",
                  "a toast to the bull", "go check on a room", "step aside"),
        "boil": "was left too long — an awkward scene, and the night turns on you.",
        "win": "The party flowed perfectly — toward her, away from you. Exactly as it should.",
        "lose": "The night soured. You couldn't keep it moving and everyone noticed.",
    },
}


@dataclass
class Demand:
    id: int
    kind: str # a flavour label from the setting's pool
    patience: float # 0..1, fills toward the boil-over
    rate: float # per-tick fill


@dataclass(frozen=True, slots=True)
class Tick:
    arrived: list[int] # ids that arrived this tick
    boiled: list[int] # ids that boiled over this tick
    strikes: int
    status: str


class ThroughputEngine:
    TARGET_SERVED = 12 # get this many through → the night is won
    STRIKES_TO_FAIL = 3 # this many boil-overs → it falls apart
    BOIL_AT = 1.0
    BASE_RATE = 0.045 # patience fill per tick
    RATE_JITTER = 0.04 # per-demand variation
    MAX_QUEUE = 6 # past this the floor is overwhelmed → everything fills faster
    OVERFLOW_MULT = 1.6
    ARRIVE_BASE = 0.28 # arrival chance per tick...
    ARRIVE_RAMP = 0.012 # ...rising each tick (the escalation)
    ARRIVE_MAX = 0.85

    def __init__(self, *, setting: str = GANGBANG, rng: Random | None = None) -> None:
        self._setting = setting if setting in _SETTINGS else GANGBANG
        self._rng = rng or Random()
        self._lock = threading.Lock() # tick (timer) + serve (clicks) hit the shared singleton
        self.tick_count = 0
        self.queue: list[Demand] = []
        self.served = 0
        self.strikes = 0
        self.status = "running"
        self._next_id = 0
        self._spawn() # open with a couple already waiting
        self._spawn()

    def _spawn(self) -> Demand:
        self._next_id += 1
        kind = self._rng.choice(_SETTINGS[self._setting]["kinds"])
        rate = round(self.BASE_RATE + self._rng.random() * self.RATE_JITTER, 3)
        d = Demand(self._next_id, kind, 0.0, rate)
        self.queue.append(d)
        return d

    def tick(self) -> Tick:
        """Advance one time-step: maybe a new demand arrives (escalating), every demand fills
        toward its boil-over; any boiling over become strikes. A no-op once the night is over.
        Locked: the client's timer-tick and click-serves race on the shared singleton."""
        with self._lock:
            if self.status != "running":
                return Tick([], [], self.strikes, self.status)
            self.tick_count += 1
            arrived: list[int] = []
            prob = min(self.ARRIVE_MAX, self.ARRIVE_BASE + self.tick_count * self.ARRIVE_RAMP)
            if self._rng.random() < prob:
                arrived.append(self._spawn().id)
            mult = self.OVERFLOW_MULT if len(self.queue) > self.MAX_QUEUE else 1.0
            boiled: list[int] = []
            for d in list(self.queue):
                d.patience = round(min(self.BOIL_AT, d.patience + d.rate * mult), 3)
                if d.patience >= self.BOIL_AT:
                    self.queue.remove(d)
                    boiled.append(d.id)
            if boiled:
                self.strikes += len(boiled)
                if self.strikes >= self.STRIKES_TO_FAIL:
                    self.status = "lost"
            return Tick(arrived, boiled, self.strikes, self.status)

    def serve(self, demand_id: int) -> Demand | None:
        """Service a waiting demand — a collected load (→ breeding economy, the web layer bumps it).
        Returns the served demand, or None if it's gone / the night is over. Locked (see tick)."""
        with self._lock:
            if self.status != "running":
                return None
            for d in list(self.queue):
                if d.id == demand_id:
                    self.queue.remove(d)
                    self.served += 1
                    if self.served >= self.TARGET_SERVED:
                        self.status = "won"
                    return d
            return None

    def labels(self) -> dict:
        return _SETTINGS[self._setting]

    def summary(self) -> dict:
        s = _SETTINGS[self._setting]
        with self._lock: # a consistent snapshot while tick/serve may be mutating the queue
            q = [{"id": d.id, "kind": d.kind, "patience": d.patience} for d in list(self.queue)]
            return {"setting": self._setting, "title": s["title"], "subject": s["subject"],
                    "serve": s["serve"], "blurb": s["blurb"], "win": s["win"], "lose": s["lose"],
                    "tick": self.tick_count, "served": self.served, "target": self.TARGET_SERVED,
                    "strikes": self.strikes, "max_strikes": self.STRIKES_TO_FAIL,
                    "status": self.status, "queue": q}
