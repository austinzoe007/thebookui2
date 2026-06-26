"""AcceptedWorld — the social-exposure status economy.

A world where his cuckoldry is openly accepted and exposed — everyone around him knows. The SPH
played in the SOCIAL dimension, not the sexual one. He moves through exposure scenes (a dinner,
a party, an introduction, a public errand); each is a normalization beat where everyone knows his
place, and each is a choice:

  ACCEPT — embrace it gracefully (the expected, "correct" play). Paradoxically it ACCELERATES his
            diminishment (his standing drops further, hers grows) — but embracing it is the reward
            (arousal builds; normalization IS the kink). The optimal play accelerates erasure.
  RESIST — futile. Standing drops anyway and it lands WORSE (the room cools; no arousal) — exposed
            and bitter instead of exposed and free.

After the scenes resolve: high embrace → ACCEPTED (the aroused, at-peace cuck — GRANT-MOST);
low embrace → BITTER (exposed all the same, but resentful — the worst of both). The shame isn't
a private taunt; it's that it's ORDINARY and WITNESSED, and the right move is to embrace it.

Pure of LLM/web/repos — stats + scripted beats only (content-light by design). The cast are
FICTIONAL characters (an invented social circle); the scenes are generic, role-only text. The
acceptance ARC across sessions is a higher-layer concern — this emits the per-scene beats, not the
normalization ledger.
"""
from __future__ import annotations

_SCENES = (
    "At the family dinner, her mother asks — warmly — how her bulls are treating her. Everyone "
    "waits for you to answer like it's the most normal thing. Because it is.",
    "A friend introduces you at the party: 'and this is her husband — he handles the "
    "arrangements.' A few knowing, kindly smiles.",
    "Out shopping, she runs into a man she sees. She introduces you as her husband; he shakes "
    "your hand and thanks you for understanding.",
    "A man at the gathering claps your back: 'good of you to keep her happy — even the parts you "
    "can't.' The table laughs, gently, with you.",
    "At the gathering she's the center of it, glowing and claimed. You're asked to fetch the "
    "drinks. Of course you are.",
    "Someone toasts the family. She is praised; the man who'll father the next one is praised. "
    "You're thanked, sincerely, for providing.",
)
_ACCEPT_LINES = (
    "You answer warmly, like it's the most natural thing — because it is. Something settles, "
    "and stirs.",
    "You smile and play your part gracefully. The room warms to you, and so does she. You're "
    "diminished, and you ache for it.",
)
_RESIST_LINES = (
    "You bristle and try to correct it. It lands wrong; the room cools, then moves on without "
    "you. You only made it worse.",
    "You push back. Nobody's cruel — they just look at you, a little embarrassed for you, and "
    "carry on. Exposed and sour.",
)


class AcceptedWorld:
    ACCEPT_DROP = 0.18 # accepting drops his standing MORE (the paradox) — but it's the reward
    RESIST_DROP = 0.11 # resisting still drops it (futile), just without the embrace
    HER_GROW = 0.16 # her standing rises as his falls
    EMBRACE_GAIN = 0.2 # accepting builds embrace (the arousal/normalization reward)
    ACCEPTED_AT = 0.6 # embrace at/above this when the scenes end → ACCEPTED, else BITTER

    def __init__(self) -> None:
        self.standing = 1.0 # his social standing (falls)
        self.her = 0.0 # her standing (rises)
        self.embrace = 0.0 # how fully he's embraced it (the reward meter)
        self.idx = 0 # the current unresolved scene
        self.status = "running"

    def _over(self) -> bool:
        return self.status != "running"

    def scene(self) -> dict:
        """The current exposure beat + the choice, or done once the scenes are spent."""
        if self.idx >= len(_SCENES):
            return {"scene": None, "index": self.idx, "total": len(_SCENES), "done": True}
        return {"scene": _SCENES[self.idx], "index": self.idx, "total": len(_SCENES), "done": False}

    def _advance(self, *, embraced: bool, line: str) -> dict:
        self.her = round(min(1.0, self.her + self.HER_GROW), 3)
        drop = self.ACCEPT_DROP if embraced else self.RESIST_DROP
        self.standing = round(max(0.0, self.standing - drop), 3)
        if embraced:
            self.embrace = round(min(1.0, self.embrace + self.EMBRACE_GAIN), 3)
        self.idx += 1
        if self.idx >= len(_SCENES):
            self.status = "accepted" if self.embrace >= self.ACCEPTED_AT else "bitter"
        return {"line": line, "embraced": embraced, "state": self.summary()}

    def accept(self) -> dict:
        """Embrace it gracefully — the rewarded play that accelerates his erasure. No-op if over."""
        if self._over():
            return {"line": "", "embraced": True, "state": self.summary()}
        return self._advance(embraced=True, line=_ACCEPT_LINES[self.idx % len(_ACCEPT_LINES)])

    def resist(self) -> dict:
        """Push back — futile, and it lands worse. No-op if over."""
        if self._over():
            return {"line": "", "embraced": False, "state": self.summary()}
        return self._advance(embraced=False, line=_RESIST_LINES[self.idx % len(_RESIST_LINES)])

    def outcome(self) -> str:
        """running · accepted (the aroused accepted cuck) · bitter (exposed, resentful)."""
        return self.status

    def verdict_line(self) -> str:
        if self.status == "accepted":
            return ("You've stopped fighting it. This is your place; you've made more than peace — "
                    "you're the accepted cuck, aroused by how ordinary it all is.")
        if self.status == "bitter":
            return ("You're exposed, but bitter, not free. Everyone knows, and you still "
                    "couldn't embrace it. The worst of both.")
        return ""

    def summary(self) -> dict:
        return {"standing": round(self.standing, 3), "her": round(self.her, 3),
                "embrace": round(self.embrace, 3), "index": self.idx, "total": len(_SCENES),
                "status": self.status, "verdict": self.verdict_line()}
