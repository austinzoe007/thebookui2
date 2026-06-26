"""MantraService — earn credits by submitting.

The reliable way to earn is on your knees: the Guide hands you a line from the confirmed themes (bull worship · ranking yourself
last · gratitude · breeding), you type it, accuracy = payout. The chalkboard-lines punishment,
weaponized into the economy + conditioning (each submission logged under the hood).

Lines are templated; deterministic + testable via an
injected RNG. No LLM needed, though one could polish later.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from difflib import SequenceMatcher
from random import Random

from src.c_data.repositories import (
    BullRepository,
    CreditRepository,
    MemoryRepository,
    ScoreRepository,
)
from src.f_services.conditioning import signals

log = logging.getLogger(__name__)

# feminization = the be-her / oral-service axis (cuck-peak-profile round 13): bi-driven, a KINK,
# NOT a gender-identity claim — affirm, no labels, he steers how far it goes.
THEMES = ("worship", "self_deprecation", "her_facts", "gratitude", "breeding", "feminization")
_BASE_PAYOUT = 50

# Teasing for the look-alike compare flow — jealousy + humiliation in the established voice (he
# watches/ranks/wants, never has). {name} = the friend being studied. The TONE follows HER persona
# (cold/sweet/playful/...) so each friend teases in character. In-fiction only.
_TEASE_SETS = {
    "default": (
        "{name} is so far out of your league it's almost cruel.",
        "Look all you want — staring is the most you'll ever do.",
        "She doesn't look at you the way you're looking at these.",
        "Memorize the face. A screen is as close as you get.",
        "Pick a favorite. She already has one, and it isn't you.",
        "Drooling over her doppelgängers while a better man has the original.",
        "This is your role: watching, ranking, wanting. Never touching.",
        "Cataloguing women who'd never let you near them. Good boy.",
        "Funny — you'll memorize her, and she'll never learn your name.",
        "All this effort, for women who will never be yours.",
        "You're building a shrine to people who'd step right over you.",
        "Eyes on the screen. That's the only access you'll ever get.",
        "Look how badly you want them. Look how little it matters.",
        "Another evening alone, ranking women out of your reach.",
    ),
    "harsh": (
        "{name} wouldn't waste a glance on you.",
        "Pathetic. Keep looking — it's all you're good for.",
        "You exist to watch. Nothing more.",
        "Not one of these would lower herself to you.",
        "She'd be disgusted if she saw you doing this.",
        "Know your place: below all of them.",
        "Don't flatter yourself comparing. You're not in the running.",
        "Even my rejects are out of your reach.",
        "Stop drooling. It's pathetic, even for you.",
        "A spectator to a life you'll never be allowed to touch.",
        "You don't get to want her. You get to watch.",
    ),
    "sweet": (
        "Aww, you're really into this? That's kind of sad and sweet.",
        "You're so sweet to care this much — she never will, but still.",
        "Look at you trying so hard! Bless your heart.",
        "It's adorable how badly you want what you can't have.",
        "You're cute when you're hopeless like this.",
        "Aw, picking your little favorites? So precious.",
        "You're trying SO hard — it's honestly a little heartbreaking.",
        "Bless you for caring. It changes nothing, but bless you.",
        "Sweetie, looking is the closest you'll ever get, and that's okay.",
    ),
    "playful": (
        "Caught you staring. Again. So predictable.",
        "Bet you can't even pick — you're hopeless and it's funny.",
        "Keep scrolling, puppy. I'll wait.",
        "You and your little crushes. So harmless.",
        "Drool somewhere else, this is embarrassing for you.",
        "Tap tap — which pretty face today, hm?",
        "You're so easy to read it's almost cute.",
        "Go on, pick. We both know you'll just second-guess it.",
        "Look at you, all flustered. Adorable little spectator.",
    ),
}


def _tease_flavor(tone: str | None, role: str | None = None) -> str:
    """Map a friend's free-text tone/role to a tease flavor bucket."""
    t = f"{tone or ''} {role or ''}".lower()
    if any(w in t for w in ("cold", "dismiss", "cruel", "mean", "domme", "mistress", "findom",
                            "strict", "harsh", "humiliat")):
        return "harsh"
    if any(w in t for w in ("sweet", "oblivious", "bubbly", "cute", "kind", "gentle", "innocent")):
        return "sweet"
    if any(w in t for w in ("playful", "smug", "teasing", "bratty", "flirt", "smirk")):
        return "playful"
    return "default"


@dataclass(frozen=True, slots=True)
class MantraResult:
    accuracy: float
    earned: int
    balance: int


def _norm(s: str) -> str:
    return " ".join(s.lower().split())


class MantraService:
    def __init__(
        self,
        bulls: BullRepository,
        scores: ScoreRepository,
        credits: CreditRepository,
        memory: MemoryRepository,
        *,
        rng: Random | None = None,
    ) -> None:
        self._bulls = bulls
        self._scores = scores
        self._credits = credits
        self._memory = memory
        self._rng = rng or Random()

    def generate(self, theme: str | None = None) -> str:
        theme = theme or self._rng.choice(THEMES)
        bull = self._pick_bull()
        name = bull.display_name if bull else "him"
        if theme == "her_facts" and bull:
            sc = self._scores.list_for(bull.id)
            if sc:
                s = self._rng.choice(sc)
                return f"{name} scored {s.value:.1f} for {s.axis.value}, and I never could."
        return {
            "worship": f"{name} is more of a man than I will ever be.",
            "self_deprecation": "I rank last, where I belong.",
            "her_facts": f"She gave herself to {name} because he earned it.",
            "gratitude": f"Thank you for letting me watch her take {name}.",
            "breeding": f"Her body is {name}'s to breed, not mine.",
            "feminization": f"I'd get on my knees and take {name} in my mouth, just like she does.",
        }[theme]

    def tease(self, name: str = "her", tone: str | None = None, role: str | None = None) -> str:
        """A teasing line for the look-alike compare flow, IN HER CHARACTER — the flavor (harsh /
        sweet / playful / default) follows her persona tone+role. ~1-in-4 chance of a bull-grounded
        mantra for variety. Same voice as generate(); in-fiction only."""
        if self._rng.random() < 0.25:
            return self.generate()
        return self._rng.choice(_TEASE_SETS[_tease_flavor(tone, role)]).format(name=name or "her")

    def submit(self, target: str, typed: str, *, base: int = _BASE_PAYOUT) -> MantraResult:
        accuracy = SequenceMatcher(None, _norm(target), _norm(typed)).ratio()
        earned = int(round(base * accuracy))
        balance = self._credits.apply(earned, "mantra") if earned else self._credits.balance()
        self._memory.bump(signals.MANTRAS, 1)
        log.info("mantra submit: accuracy=%.3f earned=%d -> balance=%d",
                 accuracy, earned, balance)
        return MantraResult(round(accuracy, 3), earned, balance)

    def _pick_bull(self):
        eligible = [b for b in self._bulls.list() if not b.is_self]
        return self._rng.choice(eligible) if eligible else None
