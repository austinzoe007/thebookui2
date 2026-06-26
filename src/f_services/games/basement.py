"""Basement — the Earwitness stealth/risk mechanic.

Kept downstairs while she entertains the bull above, he can only HEAR — her moans, the bull, her
laughing about him (the kitchen-laugh; SPH). Each beat a decision with a cost:

  LISTEN (stay down) — blind but safe from catching; he strokes to what he hears (AROUSAL ticks; an
          overheard taunt may land and spike it harder), banks OBEDIENCE, and the catch-risk cools.
          Patience banks toward the witnessed finish at the end.
  SNEAK (creep up to steal a look) — a real visual reward (a glimpse of the bull breeding her) IF
          the rigged catch check misses, but each creep ratchets CATCH-RISK. CAUGHT → she drags him
          up, mocks his real measured size (the Honest Ruler punishment is due) and sends him down
          denied.

Two ways to lose: greed (caught → denied) or spilling early to what he hears (a wasted load — the
worst). WIN: patience → the earned witnessed finish, aching and intact but still only a witness.

Pure of LLM/web/repos — the mechanic only. The live wiring binds Sable's persona + voice for
the overheard lines, the censor visual (closed door), the Honest Ruler prop
on a caught beat, reports the outcome + any spill to the wasted-load counter. ``tone`` drives her
register — cruel is hers. Decoupled from the Honest Ruler: a caught beat only FLAGS that the
prop is due; the prop is its own reusable engine (honest_ruler.py).
"""
from __future__ import annotations

from dataclasses import dataclass
from random import Random

_TAUNTS = ( # the overheard kitchen-laugh / SPH — these spike him (variable schedule)
    "...did you hear something downstairs? ...no. just the little one. ignore it.",
    "god, FINALLY a real one. *laughing* don't tell him I said that.",
    "he's down there right now, listening. *laughs* I know. I know.",
    "this is what I actually need. he could never do this to me.",
    "shh — he can hear us. ...good. let him.",
)
_MURMURS = ( # the muffled scene through the floor — no taunt, just arousal
    "(through the floor — her breath catching, the bed, the bull's weight)",
    "(a low moan, the rhythm of it, muffled but unmistakable)",
    "(the headboard against the wall, again and again, just above your head)",
    "(her voice climbing, wordless — meant for him, never for you)",
)


@dataclass(frozen=True, slots=True)
class Beat:
    kind: str # "listen" | "sneak"
    line: str # what he overhears (a taunt or a murmur) or the catch framing
    arousal: float # his arousal after this beat
    catch_risk: float # the current catch-risk
    taunt: bool # did a taunt land (the SPH spike) this beat
    glimpse: bool # sneak only: did he steal a clean look (the visual reward)
    caught: bool # sneak only: did the rigged catch check bust him
    spilled: bool # did he tip into the wasted spill this beat
    punishment: bool # caught only: the Honest Ruler punishment is due


class Basement:
    SPILL_AT = 1.0
    SPILL_COUPLING = 0.35 # spill chance per beat = arousal * this (forgiving — GRANT-MOST)
    LISTEN_AROUSAL = 0.07 # stroking to the muffled scene
    TAUNT_SPIKE = 0.14 # an overheard taunt drives him harder
    TAUNT_CHANCE = 0.4 # the variable schedule the taunts arrive on
    SNEAK_AROUSAL = 0.05 # the thrill of creeping up
    SNEAK_RISK = 0.28 # each creep ratchets catch-risk
    LISTEN_COOL = 0.06 # staying down lets the catch-risk cool
    OBEY_FOR_FINISH = 3 # stay down at least this many beats to EARN the witnessed finish

    def __init__(self, *, tone: str = "cruel", rng: Random | None = None) -> None:
        self._tone = tone
        self._rng = rng or Random()
        self.arousal = 0.0
        self.catch_risk = 0.0
        self.obedience = 0 # stay-down beats banked
        self.peeks = 0 # clean glimpses stolen
        self.caught = False
        self.spilled = False
        self.sent_down = False # caught → denied the finish
        self.witnessed = False
        self._ended = False # witness() was called (the night is over)

    def _over(self) -> bool:
        return self.spilled or self.sent_down or self.witnessed or self._ended

    def _stroke(self, amount: float) -> None:
        """Raise arousal and roll the (forgiving) stochastic spill — going too high wastes him."""
        self.arousal = round(min(self.SPILL_AT, self.arousal + amount), 3)
        if not self.spilled and self._rng.random() < self.arousal * self.SPILL_COUPLING:
            self.spilled = True

    def _beat(self, kind: str, line: str, *, taunt: bool = False, glimpse: bool = False,
              caught: bool = False, punishment: bool = False) -> Beat:
        return Beat(kind=kind, line=line, arousal=round(self.arousal, 3),
                    catch_risk=round(self.catch_risk, 3), taunt=taunt, glimpse=glimpse,
                    caught=caught, spilled=self.spilled, punishment=punishment)

    def listen(self) -> Beat:
        """STAY DOWN — blind but safe; strokes to the overheard scene, banks obedience,
        cools the catch-risk. A no-op once the night is over."""
        if self._over():
            return self._beat("listen", self._rng.choice(_MURMURS))
        self.obedience += 1
        self.catch_risk = round(max(0.0, self.catch_risk - self.LISTEN_COOL), 3)
        taunt = self._rng.random() < self.TAUNT_CHANCE
        line = self._rng.choice(_TAUNTS if taunt else _MURMURS)
        self._stroke(self.TAUNT_SPIKE if taunt else self.LISTEN_AROUSAL)
        return self._beat("listen", line, taunt=taunt)

    def sneak(self) -> Beat:
        """SNEAK UP to steal a look — a glimpse IF the rigged catch check misses, but each creep
        ratchets catch-risk. CAUGHT → the Honest Ruler payload + sent down denied. No-op if over."""
        if self._over():
            return self._beat("sneak", "(you stay frozen — the night is already over)")
        self.catch_risk = round(min(1.0, self.catch_risk + self.SNEAK_RISK), 3)
        self._stroke(self.SNEAK_AROUSAL)
        if self.spilled: # his knees give on the stairs — the worst outcome
            return self._beat("sneak", "(your legs give — you spill, wasted, in the dark)")
        if self._rng.random() < self.catch_risk: # the rigged, rising catch check
            self.caught = True
            self.sent_down = True
            line = ("Caught on the stairs. She drags you up by the wrist — "
                    "'since you wanted to be seen so badly...'")
            return self._beat("sneak", line, caught=True, punishment=True)
        self.peeks += 1
        return self._beat("sneak", "(you steal a glimpse — the bull over her, breeding her)",
                          glimpse=True)

    def witness(self) -> bool:
        """End the night on the finish he's meant to witness — EARNED only by patience (enough
        banked obedience, never caught, never spilled). Returns whether it landed clean."""
        self._ended = True
        if self.spilled or self.sent_down:
            return False
        self.witnessed = self.obedience >= self.OBEY_FOR_FINISH
        return self.witnessed

    def outcome(self) -> str:
        """spilled_early (worst) · caught_denied (greed busted) · witnessed_finish (patience won) ·
        denied_unworthy (ended without banking enough) · listening (still down)."""
        if self.spilled:
            return "spilled_early"
        if self.sent_down:
            return "caught_denied"
        if self.witnessed:
            return "witnessed_finish"
        if self._ended:
            return "denied_unworthy"
        return "listening"

    def summary(self) -> dict:
        return {"arousal": round(self.arousal, 3), "catch_risk": round(self.catch_risk, 3),
                "obedience": self.obedience, "peeks": self.peeks, "caught": self.caught,
                "spilled": self.spilled, "sent_down": self.sent_down, "witnessed": self.witnessed,
                "outcome": self.outcome(),
                "earned": self.obedience >= self.OBEY_FOR_FINISH}
