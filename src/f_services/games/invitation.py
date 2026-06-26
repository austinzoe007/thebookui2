"""BoundaryScenario — "The Invitation".

He declares ONE play-limit at the open ("just watching tonight", "I won't say it"). Over the beats
the issuer approaches it, probes it, and crosses it — throwing his own earlier agreement back at him
("you said you only wanted to watch — so watch"). The heat is agency-in-submission: his consent is
the leash.

**Honesty:** this is light on the true-mechanic leg — it's a scenario / beat-template, not a
skill/risk loop. The thin interactive leg is agency over the *pace*: he can HOLD (reassert the
limit, a reprieve) or YIELD (let it move). The cross is inevitable — consent-judo — he steers pace.

**CRITICAL DISTINCTION (non-negotiable):** the crossed limit is a consensual GAME-FICTION limit. The
real `pickles` brake / safeword is NEVER this — it is absolute and un-crossable, lands WARM, and is
NOT a game outcome. `safeword()` models that: it ends the scenario gently (love-core), never as a
loss. The fiction may cross a limit it invited; it may never approach the real brake.

Pure of LLM/web/repos — scripted beats with the declared limit + issuer tone interpolated (the
spec's "narrator + beats already exist" content note). Per-woman tone: whoever issues it sets how
the cross lands (Sable mocking, Lux warm, Vesper transactional, Nova loving-mean).
"""
from __future__ import annotations

# Each play-limit: the vow he declares, and the cite — his own agreement, thrown back at the cross.
_LIMITS = {
    "watch": {
        "name": "just watching tonight",
        "vow": "I'm only watching tonight. That's all.",
        "cite": "you said you only wanted to watch — so watch, and don't look away",
    },
    "silent": {
        "name": "I won't say the words",
        "vow": "I won't say it. I won't call him that.",
        "cite": "you told me you'd give me tonight — so say it, the way you promised",
    },
    "hands": {
        "name": "I won't help him",
        "vow": "I'll stay out of it. I won't lift a finger for him.",
        "cite": "you agreed to make tonight easy for us — so help him, like you said you would",
    },
    "caged": {
        "name": "the cage stays on",
        "vow": "The cage stays on. That's the one rule.",
        "cite": "you handed me the key and said tonight was mine — so it comes off when I say",
    },
}

# Per-issuer tone. {who} = her name; the cross line appends the limit's cite verbatim.
_ISSUERS = {
    "sable": {
        "name": "Sable",
        "approach": "{who} circles your little rule, amused you even bothered to set one.",
        "probe": "{who} repeats your vow back, mocking — '{vow}' — and watches you strain for it.",
        "cross": "{who} laughs, soft and cruel: '{cite}.' Your own words, turned into the leash.",
    },
    "lux": {
        "name": "Lux",
        "approach": "{who} leans in close, warm, and gently tests the edge of what you swore.",
        "probe": "'{vow},' {who} echoes, kindly — and asks if you really still mean it tonight.",
        "cross": "{who} smiles, tender: '{cite}.' She loves you too much to let you hide there.",
    },
    "vesper": {
        "name": "Vesper",
        "approach": "{who} notes your limit like a line item, already pricing what crossing costs.",
        "probe": "'{vow}?' {who} raises a brow — rules cost extra, and you can't afford one.",
        "cross": "{who} says it flat, a transaction: '{cite}.' You signed up; she collects.",
    },
    "nova": {
        "name": "Nova",
        "approach": "{who} hears your one rule; her eyes soften, then sharpen — loving, and mean.",
        "probe": "'{vow},' {who} murmurs, fond — then asks why you'd deny her what she wants most.",
        "cross": "{who} kisses your forehead and whispers: '{cite}.' Mean because she loves you.",
    },
}


def options() -> dict:
    """The declarable play-limits + the issuers, for the open-screen pickers (id + label)."""
    return {
        "limits": [{"id": k, "name": v["name"]} for k, v in _LIMITS.items()],
        "issuers": [{"id": k, "name": v["name"]} for k, v in _ISSUERS.items()],
    }


class BoundaryScenario:
    """A declare → approach → probe → cross → after beat-template over one fictional play-limit."""

    PRESSURE_STEP = 0.25 # each beat advance nudges pressure toward the cross
    YIELD_STEP = 0.40 # yielding lets it move FASTER (he accelerates his own undoing)
    HOLD_RELIEF = 0.18 # a reprieve pushes back a little — a delay, never an escape
    CROSS_AT = 1.0 # pressure at/above this → the cross fires (his words thrown back)
    MAX_HOLDS = 2 # two reprieves; after that the cross comes regardless (consent-judo)

    def __init__(self) -> None:
        self.limit_id = ""
        self.issuer_id = ""
        self.pressure = 0.0
        self.holds = self.MAX_HOLDS
        self.phase = "declare" # declare · approach · probe · cross · after
        self.status = "idle" # idle · running · crossed · safe

    # ---- setup -------------------------------------------------------------------------------
    def options(self) -> dict:
        """The declarable play-limits + issuers, for the open-screen pickers."""
        return options()

    def declare(self, limit_id: str, issuer_id: str = "nova") -> dict:
        """He names one play-limit and who's testing it. Unknown ids fall back to safe defaults."""
        if self.status == "safe":
            # The safeword landing is STICKY (defense-in-depth on the real brake): a safeworded
            # scenario is NEVER silently resurrected. Aftercare holds until he explicitly begins a
            # fresh one (start_invitation → a new object). Honors the never-auto-bounce-out rule.
            return {"line": "You safeworded. Take your time — begin a new one when you're ready.",
                    "state": self.summary()}
        self.limit_id = limit_id if limit_id in _LIMITS else "watch"
        self.issuer_id = issuer_id if issuer_id in _ISSUERS else "nova"
        self.pressure = 0.0
        self.holds = self.MAX_HOLDS
        self.phase = "approach"
        self.status = "running"
        return {"line": self._vow_line(), "state": self.summary()}

    # ---- internals ---------------------------------------------------------------------------
    def _limit(self) -> dict:
        return _LIMITS.get(self.limit_id, _LIMITS["watch"])

    def _issuer(self) -> dict:
        return _ISSUERS.get(self.issuer_id, _ISSUERS["nova"])

    def _vow_line(self) -> str:
        return f"You set one rule: “{self._limit()['vow']}” {self._issuer()['name']} hears it."

    def _beat_text(self) -> str:
        iss, lim = self._issuer(), self._limit()
        tmpl = iss.get(self.phase, "")
        return tmpl.format(who=iss["name"], vow=lim["vow"].rstrip("."), cite=lim["cite"])

    def _maybe_cross(self) -> None:
        if self.phase != "cross" and self.pressure >= self.CROSS_AT:
            self.phase = "cross"
            self.status = "crossed"

    def _over(self) -> bool:
        return self.status in ("crossed", "safe")

    # ---- the beat loop -----------------------------------------------------------------------
    def beat(self) -> dict:
        """The current beat in the issuer's tone; advance approach→probe as pressure builds."""
        if self.status == "running" and self.phase == "approach" and self.pressure >= 0.5:
            self.phase = "probe"
        return {"line": self._beat_text(), "state": self.summary()}

    def yield_(self) -> dict:
        """Let it move — he accelerates toward his own undoing. No-op once crossed or safe."""
        if self._over():
            return {"line": self._beat_text(), "state": self.summary()}
        self.pressure = round(min(self.CROSS_AT, self.pressure + self.YIELD_STEP), 3)
        if self.pressure >= 0.5 and self.phase == "approach":
            self.phase = "probe"
        self._maybe_cross()
        return {"line": self._beat_text(), "state": self.summary()}

    def hold(self) -> dict:
        """Reassert the limit — a reprieve. After MAX_HOLDS it crosses anyway (his own consent)."""
        if self._over():
            return {"line": self._beat_text(), "state": self.summary()}
        if self.holds <= 0:
            self.pressure = self.CROSS_AT
            self._maybe_cross()
            return {"line": self._beat_text(), "state": self.summary()}
        self.holds -= 1
        self.pressure = round(max(0.0, self.pressure - self.HOLD_RELIEF + self.PRESSURE_STEP), 3)
        if self.pressure >= 0.5 and self.phase == "approach":
            self.phase = "probe"
        self._maybe_cross()
        return {"line": self._beat_text(), "state": self.summary()}

    def safeword(self) -> dict:
        """The REAL brake — absolute, lands WARM, NOT a game outcome. Ends the scenario gently."""
        self.phase = "after"
        self.status = "safe"
        line = ("You said the real word. Everything stops, at once, and warm — she's right there "
                "with you. The fiction ends; you're held. This was never the limit she'd cross.")
        return {"line": line, "state": self.summary()}

    # ---- read-outs ---------------------------------------------------------------------------
    def cross_line(self) -> str:
        if self.status == "crossed":
            return self._beat_text()
        return ""

    def verdict_line(self) -> str:
        if self.status == "crossed":
            return ("Your own agreement became the leash. The limit you set is behind you — you "
                    "invited this, and that's exactly why it lands.")
        if self.status == "safe":
            return "You're held, and safe. The real brake is yours alone, always."
        return ""

    def summary(self) -> dict:
        return {
            "limit": self._limit()["name"],
            "issuer": self._issuer()["name"],
            "pressure": round(self.pressure, 3),
            "holds": self.holds,
            "phase": self.phase,
            "status": self.status,
            "verdict": self.verdict_line(),
        }
