"""Milker — "The Milker", the wasted-loads auto-toy.

He's "too sensitive," so a hands-free machine just *takes* it — mechanical, hollow, loveless release
— while a real man's seed breeds her. The contrast is the whole point. The home game of
the wasted-load counter: his loads are all WASTED (OrgasmLog), rendered against the bull's
that bred (BreedingLog.tally).

Two modes:
  HARVEST — let the machine milk him to completion. It drains faster than he can resist ("too
               sensitive"); on completion his load is logged WASTED. A granted release (GRANT-MOST),
               framed wasted.
  ENDURANCE — the machine won't slow; his job is to OUT-LAST it (survive N pulses without
               spilling). His agency is to RESIST (steel himself, shave the charge). A real
               fail-state: spilling early logs a wasted load; out-lasting is the win (he held).

Build-now tier: a VISUAL/click milker (the real toy.milk() auto-stroker is the needs-hardware seam,
wired at the web/device layer). The BRAKE stops the machine INSTANTLY (toy.stop()) and lands neutral
— never a fail. Adjustable intensity (gentle / standard / relentless) — the sensory knob.

NON-NEGOTIABLES: **no pain-play / no overstim** — the drain is mechanical and hollow, never painful
or raw. · the brake stops
it at once · GRANT-MOST (harvest is a granted release) · the wasted-load counter · the breeding
contrast is just framing, not a logged event.
"""
from __future__ import annotations

from src.f_services.conditioning.breeding_log import BreedingLog
from src.f_services.conditioning.orgasm_log import OrgasmLog

_INTENSITY = {"gentle": 0.7, "standard": 1.0, "relentless": 1.3} # the machine's pace (the knob)

# Who's being bred while he's milked — her tone frames the release (mock vs pity/maintenance).
_FRAMERS = {
    "nova": {
        "name": "Nova",
        "harvest": "{who}'s bred next door while the machine empties you. Quiet, useless, hers.",
        "outlast": "You held — the machine got nothing. {who} almost looks proud. Almost.",
        "spill": "The machine took it, like always. {who}'s load is the one that counts.",
    },
    "sable": {
        "name": "Sable",
        "harvest": "{who} laughs — the machine does what she never would. Drained, on schedule.",
        "outlast": "You out-lasted the machine. {who}: 'cute. it doesn't care, and neither do I.'",
        "spill": "{who} didn't even watch. The machine drained you while a real man finished her.",
    },
}


class Milker:
    """A denial-vs-harvest loop against a (visual) auto-milker on the wasted-load counter."""

    HARVEST_BASE = 0.30 # charge per pulse in harvest — fast ("too sensitive", he can't resist)
    ENDURANCE_BASE = 0.20 # charge per pulse in endurance — slower, but it never stops
    RESIST_RELIEF = 0.16 # how much steeling himself shaves the charge (endurance only)
    SURVIVE_TICKS = 6 # pulses he must out-last in endurance to win

    def __init__(self, orgasms: OrgasmLog, breeding: BreedingLog) -> None:
        self._orgasms = orgasms
        self._breeding = breeding
        self.mode = "harvest"
        self.intensity = "standard"
        self.framer = "nova"
        self.charge = 0.0 # 0..1 toward release
        self.ticks = 0 # pulses applied
        self.status = "idle" # idle · running · harvested · outlasted · spilled · stopped
        self.wasted_this_run = False
        self.reported = False # has this run's verdict been logged to the GameLearner (route-set)

    def run_value(self) -> float:
        """The run's SELF-SCORED reward in [0,1] for the GameLearner — did the milker LAND. Out-
        lasting it (endurance win) tops it; a harvested release (granted, wasted) satisfies;
        spilling early is the fail. The brake ('stopped') is a SAFETY landing, never recorded as a
        taste signal (the route excludes it)."""
        if self.status == "outlasted":
            return 0.85
        if self.status == "harvested":
            return 0.72
        if self.status == "spilled":
            return 0.35
        return 0.0 # idle/running/stopped — not a recordable verdict

    # ---- setup -------------------------------------------------------------------------------
    def start(self, mode: str = "harvest", intensity: str = "standard",
              framer: str = "nova") -> dict:
        """(Re)start the machine. mode harvest|endurance · intensity gentle|standard|relentless."""
        self.mode = "endurance" if mode == "endurance" else "harvest"
        self.intensity = intensity if intensity in _INTENSITY else "standard"
        self.framer = framer if framer in _FRAMERS else "nova"
        self.charge = 0.0
        self.ticks = 0
        self.status = "running"
        self.wasted_this_run = False
        self.reported = False
        return self.summary()

    # ---- internals ---------------------------------------------------------------------------
    def _framer(self) -> dict:
        return _FRAMERS.get(self.framer, _FRAMERS["nova"])

    def _rate(self) -> float:
        base = self.ENDURANCE_BASE if self.mode == "endurance" else self.HARVEST_BASE
        return base * _INTENSITY.get(self.intensity, 1.0)

    def _over(self) -> bool:
        return self.status != "running"

    def _waste(self) -> None:
        """Log his wasted load (the wasted-load counter). Breeding tally is read-only contrast."""
        self.wasted_this_run = True
        self._orgasms.log()

    # ---- the loop ----------------------------------------------------------------------------
    def milk(self) -> dict:
        """One machine pulse. Harvest → drives to completion (wasted). Endurance → a pulse to
        out-last; spilling before SURVIVE_TICKS wastes a load, surviving them all is the win."""
        if self._over():
            return self.summary()
        self.charge = round(min(1.0, self.charge + self._rate()), 3)
        self.ticks += 1
        if self.mode == "harvest":
            if self.charge >= 1.0:
                self.status = "harvested"
                self._waste()
        else: # endurance
            if self.charge >= 1.0:
                self.status = "spilled"
                self._waste()
            elif self.ticks >= self.SURVIVE_TICKS:
                self.status = "outlasted" # he held — the machine got nothing
        return self.summary()

    def resist(self) -> dict:
        """Steel himself — shave the charge. Endurance only; in harvest the machine takes it."""
        if self._over() or self.mode != "endurance":
            return self.summary()
        self.charge = round(max(0.0, self.charge - self.RESIST_RELIEF), 3)
        return self.summary()

    def stop(self) -> dict:
        """The BRAKE — halt the machine INSTANTLY (toy.stop()). Neutral landing, never a fail, no
        wasted load logged. The real safety control, always available."""
        self.status = "stopped"
        return self.summary()

    # ---- read-outs ---------------------------------------------------------------------------
    def verdict_line(self) -> str:
        f = self._framer()
        if self.status == "harvested":
            return f["harvest"].format(who=f["name"])
        if self.status == "outlasted":
            return f["outlast"].format(who=f["name"])
        if self.status == "spilled":
            return f["spill"].format(who=f["name"])
        if self.status == "stopped":
            return "The machine stops the instant you say so. Everything's quiet. You're alright."
        return ""

    def summary(self) -> dict:
        return {"mode": self.mode, "intensity": self.intensity, "framer": self._framer()["name"],
                "charge": round(self.charge, 3), "ticks": self.ticks,
                "survive_ticks": self.SURVIVE_TICKS, "status": self.status,
                "wasted_this_run": self.wasted_this_run, "tally": self._breeding.tally(),
                "verdict": self.verdict_line()}
