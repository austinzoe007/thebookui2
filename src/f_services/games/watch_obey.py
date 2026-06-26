"""WatchObey — gaze/attention discipline.

He must watch his replacement and isn't allowed to look away — SHE directs his eyes. A real
attention/discipline loop:

  CUE — she calls where to look ("watch his cock," "look at where he's breeding her," "don't look
         away"). One target is live at a time.
  LOOK — he answers with his gaze. Correct → he obeys: arousal builds (sustained witnessing is the
         reward). Wrong (a drift — eyes where they shouldn't be) → a penalty: arousal drops and a
         drift is logged.

Sustained obedience fills his arousal → he EARNS the witnessed finish (GRANT-MOST: watching properly
is the grant). Drift too many times → he couldn't even watch right → DENIED, sent away. The mechanic
embodies the kink: she owns his attention; his job is to witness what he can't do.

Pure of LLM/web/repos — deterministic under an injected rng (it picks the cue). Build-now
is the honor-system version (he clicks where he's looking); the build-up swaps in the dormant
WebcamEyeTracker → SensorSource/fusion seam so a real gaze enforces it (and pupil drives arousal).
"""
from __future__ import annotations

from dataclasses import dataclass
from random import Random

_CUES = { # gaze target -> her instruction (the forced-witness direction)
    "his cock": "Watch his cock. Don't you dare look away.",
    "the breeding": "Look at where he's breeding her. THAT is what you'll never do.",
    "her face": "Look at her face — see what he does to her that you can't.",
    "their hands": "Watch his hands on her. See how she arches for him.",
}
_TARGETS = tuple(_CUES)


@dataclass(frozen=True, slots=True)
class Look:
    obeyed: bool # did his gaze match the cue
    line: str
    arousal: float # his arousal after this look (fills to the grant)
    drifts: int # drifts logged so far
    status: str # running | granted | failed


class WatchObey:
    GRANT_AT = 1.0
    OBEY_AROUSAL = 0.14 # correct sustained gaze builds toward the grant
    DRIFT_PENALTY = 0.18 # looking away drops his arousal
    DRIFTS_TO_FAIL = 3 # this many drifts → he couldn't watch → denied, sent away

    def __init__(self, *, rng: Random | None = None) -> None:
        self._rng = rng or Random()
        self.arousal = 0.0
        self.obeyed = 0
        self.drifts = 0
        self.target: str | None = None # the live cue's required gaze target
        self.status = "running"

    def targets(self) -> list[str]:
        return list(_TARGETS)

    def cue(self) -> dict:
        """She calls the next place to look. No-op once the night is over."""
        if self.status != "running":
            return {"instruction": "", "target": self.target, "targets": self.targets()}
        self.target = self._rng.choice(_TARGETS)
        return {"instruction": _CUES[self.target], "target": self.target, "targets": self.targets()}

    def look(self, where: str) -> Look:
        """Answer the live cue with his gaze. Correct → obey (arousal builds); wrong → a drift
        (arousal drops). Reaching the grant ends it as won; too many drifts as denied."""
        if self.status != "running" or self.target is None:
            return self._look(False, "There's no cue to answer.")
        if where == self.target:
            self.obeyed += 1
            self.arousal = round(min(self.GRANT_AT, self.arousal + self.OBEY_AROUSAL), 3)
            self.target = None
            if self.arousal >= self.GRANT_AT:
                self.status = "granted"
                return self._look(True, "You watched it all, exactly as told. You may finish.")
            return self._look(True, "Good. Eyes right where she wants them. It builds.")
        self.drifts += 1
        self.arousal = round(max(0.0, self.arousal - self.DRIFT_PENALTY), 3)
        self.target = None
        if self.drifts >= self.DRIFTS_TO_FAIL:
            self.status = "failed"
            return self._look(False, "You looked away again. You can't even do this. Get out.")
        return self._look(False, "Eyes back. You looked away — that costs you.")

    def _look(self, obeyed: bool, line: str) -> Look:
        return Look(obeyed=obeyed, line=line, arousal=round(self.arousal, 3),
                    drifts=self.drifts, status=self.status)

    def outcome(self) -> str:
        return self.status

    def summary(self) -> dict:
        return {"arousal": round(self.arousal, 3), "obeyed": self.obeyed, "drifts": self.drifts,
                "max_drifts": self.DRIFTS_TO_FAIL, "target": self.target, "status": self.status}
