"""LiveReporting — "Live Reporting".

She's out *locally* with a bull (two streets over, coming home to him — NOT a far-away trip, per the
cold-setting caution); he's home, refreshing his phone, paying for scraps of her night. Three real
mechanics, not a passive drip:

  PAY-GATE (findom) — each update arrives LOCKED; he spends credits to unlock it (the bleed logged
                       to signals.DRAINED). Costs climb as the night escalates.
  RESOURCE GAMBLE — he can UNLOCK or SKIP. Skipping saves credits but the scrap is gone for good.
                       Some updates are DECOYS (a blurry nothing / a "lol jk") — he paid and got
                       toyed with. Spend-now-vs-save with real risk.
  REPLY-INFLUENCE — between updates he can REPLY (encourage / jealous / beg). What he texts back
                       shifts how much she shares and how far the night goes — at a standing cost.

Love-core: she's texting *him* — the connection is real even as she's out (warm-then-ache; she comes
home to him). Per-woman tone via the reporter (warm: Nova/Lux; sharp: Sable/Vesper). Service-style
(memory + credits); findom FICTIONAL (in-app credits). Here the updates are stat/text beats.
"""
from __future__ import annotations

from src.c_data.repositories import CreditRepository, MemoryRepository
from src.f_services.conditioning import signals

# The night, in order and LOCAL — leaving, the bar, his place down the block, coming home. "real"
# updates carry the escalation; "decoy" updates are the gamble (paid-for nothing). (kind, caption)
_BEATS = (
    ("real", "Heels on, lipstick dark. She blows you a kiss at the door — 'don't wait up, baby.'"),
    ("real", "The bar. A photo over his shoulder: his hand at the small of her back, her smile."),
    ("decoy", "A blurry shot of the ceiling. 'oops 😅' — you paid for nothing. She's laughing."),
    ("real", "His place, two streets over. 'close enough you could hear me. you won't, though.'"),
    ("decoy", "'lol jk we're still getting drinks' — she's toying with you, and you bit."),
    ("real", "Lights off down the block. One word, an hour late: 'soon.'"),
    ("real", "2am, headlights in the drive. 'coming home to you. leave the light on.'"),
)

# Reply tones: each shifts how much she shares + the night's escalation, and costs him standing.
_REPLIES = {
    "encourage": {"share": 0.15, "esc": 0.18, "stand": 0.05},
    "jealous": {"share": -0.10, "esc": 0.05, "stand": 0.02}, # she withholds, but it stings hotter
    "beg": {"share": 0.05, "esc": 0.08, "stand": 0.12}, # a warm scrap; he sinks lowest
}
# The reporter's tonal reply, by (tone, warm?). {who} = her name. Warm carries the love-core.
_REPLY_LINES = {
    ("encourage", True): "Enjoy him, you say. {who}: 'god, I love that you want this for me.'",
    ("encourage", False): "Enjoy him, you say. {who}: 'good boy. watch what you're missing.'",
    ("jealous", True): "You can't stand it. {who}: 'aww, still yours. mostly.' She holds back.",
    ("jealous", False): "You can't stand it. {who}: 'jealous? cute. then imagine this part.'",
    ("beg", True): "You beg for one more. {who}: 'okay — just for you, baby.' You sink lower.",
    ("beg", False): "You beg for one more. {who}: 'beg properly. pathetic, and you love it.'",
}
_REPORTERS = {
    "nova": {"name": "Nova", "warm": True},
    "lux": {"name": "Lux", "warm": True},
    "sable": {"name": "Sable", "warm": False},
    "vesper": {"name": "Vesper", "warm": False},
}


class LiveReporting:
    """A drip-feed + pay-gate(findom) + reply-influence loop over one local night out."""

    UNLOCK_BASE = 50 # credits to unlock the first update ...
    UNLOCK_STEP = 20 # ... climbing as the night escalates
    REAL_ESC = 0.12 # escalation a real unlock adds (plus a share-driven bonus)
    SHARE_BONUS = 0.10 # how much her shared-ness amplifies a real unlock's heat

    def __init__(self, memory: MemoryRepository, credits: CreditRepository,
                 reporter: str = "nova") -> None:
        self._memory = memory
        self._credits = credits
        self.reporter = reporter if reporter in _REPORTERS else "nova"
        self.idx = 0 # the current (locked) update
        self.seen = 0 # real photos actually unlocked
        self.bled = 0 # credits spent unlocking (findom)
        self.escalation = 0.3 # how far the night has gone
        self.share = 0.5 # how forthcoming she is (replies steer this)
        self.standing = 1.0 # his standing (replies cost it)
        self.can_reply = True # one reply per update
        self.status = "running"

    # ---- read-outs ---------------------------------------------------------------------------
    def balance(self) -> int:
        return self._credits.balance()

    def _reporter(self) -> dict:
        return _REPORTERS.get(self.reporter, _REPORTERS["nova"])

    def cost(self) -> int:
        return self.UNLOCK_BASE + self.UNLOCK_STEP * self.idx

    def feed(self) -> dict:
        """The current LOCKED update — kind/caption hidden until he unlocks (or skips)."""
        done = self.idx >= len(_BEATS)
        return {"index": self.idx, "total": len(_BEATS), "locked": not done, "done": done,
                "cost": self.cost(), "can_reply": self.can_reply and not done}

    # ---- internals ---------------------------------------------------------------------------
    def _advance(self) -> None:
        self.idx += 1
        self.can_reply = True
        if self.idx >= len(_BEATS):
            self.status = "home"

    def _over(self) -> bool:
        return self.status != "running"

    # ---- the loop ----------------------------------------------------------------------------
    def reply(self, tone: str) -> dict:
        """Text her back — steers how much she shares + the escalation, and costs him standing.
        One reply per update. No-op once she's home."""
        spec = _REPLIES.get(tone)
        if self._over() or spec is None:
            return {"ok": False, "line": "", "state": self.summary()}
        if not self.can_reply:
            return {"ok": False, "line": "You've said your piece. Wait for her next photo.",
                    "state": self.summary()}
        self.can_reply = False
        self.share = round(min(1.0, max(0.0, self.share + spec["share"])), 3)
        self.escalation = round(min(1.0, self.escalation + spec["esc"]), 3)
        self.standing = round(max(0.0, self.standing - spec["stand"]), 3)
        line = _REPLY_LINES[(tone, self._reporter()["warm"])].format(who=self._reporter()["name"])
        return {"ok": True, "line": line, "state": self.summary()}

    def unlock(self) -> dict:
        """Pay to unlock the current update (findom). Real → escalation + a kept photo; decoy → you
        paid to be toyed with. Unaffordable is rejected (skip instead)."""
        if self._over():
            return {"ok": False, "line": "She's home. The phone's quiet now.",
                    "state": self.summary()}
        price = self.cost()
        if self.balance() < price:
            return {"ok": False, "decoy": False,
                    "line": "Not enough to unlock that one. Skip it, or earn more.",
                    "state": self.summary()}
        self._credits.apply(-price, f"live-reporting:{self.idx}")
        self.bled += price
        self._memory.bump(signals.DRAINED, price)
        kind, caption = _BEATS[self.idx]
        decoy = kind == "decoy"
        if not decoy:
            self.seen += 1
            self.escalation = round(min(1.0, self.escalation + self.REAL_ESC
                                        + self.share * self.SHARE_BONUS), 3)
        self._advance()
        return {"ok": True, "decoy": decoy, "caption": caption, "paid": price,
                "state": self.summary()}

    def skip(self) -> dict:
        """Save the credits; the scrap is gone for good — you'll never know if it was real."""
        if self._over():
            return {"ok": False, "line": "She's home. Nothing left to skip.",
                    "state": self.summary()}
        self._advance()
        return {"ok": True, "line": "You let it pass unopened. Whatever it was, it's gone.",
                "state": self.summary()}

    def verdict_line(self) -> str:
        if self.status != "home":
            return ""
        if self.seen == 0:
            return ("You watched none of it — saved every credit, saw nothing. She's home anyway, "
                    "curled into you, smelling of someone else. The ache is you'll never know.")
        return ("She's home, yours again — warm, used, telling you everything now that it's "
                f"too late to stop. You paid {self.bled} to watch from here. Worth every credit.")

    def summary(self) -> dict:
        return {"reporter": self._reporter()["name"], "index": self.idx, "total": len(_BEATS),
                "seen": self.seen, "bled": self.bled, "balance": self.balance(),
                "escalation": round(self.escalation, 3), "share": round(self.share, 3),
                "standing": round(self.standing, 3), "status": self.status,
                "verdict": self.verdict_line()}
