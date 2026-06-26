"""DressAndHeels — budgeted curation + heel-worship.

He funds and curates how she looks FOR THE BULL — the provider who can't have her still gets to make
her beautiful for someone else — and worships the heels he bought her. Two real
mechanics (not a swipe-to-scene):

  CURATION — items (outfits, heels) cost credits and carry taste values for HER and for the BULL. He
             optimises her look to both within a finite budget — real allocation + matching, and the
             spend IS the findom provider beat (buying her things for him). One item per slot;
             buying a replacement is more spend (no refund — that's the point).
  HEEL CARE — a small worship sub-loop: clean → shine → buckle them, in order, to a standard →
             earn a PEEK.

The chosen look then drives the scene (her in it, bred) — the payoff; the GAME is the budgeted
curation + the worship. Service-style (memory + credits); findom is FICTIONAL (in-app credits, the
bleed logged to signals.DRAINED). Here the chosen look is a stat/overlay (placeholder content).
"""
from __future__ import annotations

from random import Random

from src.c_data.repositories import CreditRepository, MemoryRepository
from src.f_services.conditioning import signals

# the wardrobe: each item is taste-valued for HER (does she like it) and the BULL (does it
# get her most bred). The skill is matching both within the budget. (slot, cost, her, bull)
_CATALOG = (
    {"id": "slip", "name": "the red slip dress", "slot": "outfit", "cost": 120,
     "her": 0.8, "bull": 0.9},
    {"id": "sun", "name": "the sundress", "slot": "outfit", "cost": 60, "her": 0.9, "bull": 0.5},
    {"id": "latex", "name": "the latex dress", "slot": "outfit", "cost": 200,
     "her": 0.5, "bull": 0.95},
    {"id": "stilettos", "name": "the black stilettos", "slot": "heels", "cost": 140,
     "her": 0.6, "bull": 0.95},
    {"id": "reds", "name": "the red-soled heels", "slot": "heels", "cost": 110,
     "her": 0.85, "bull": 0.8},
    {"id": "kitten", "name": "the kitten heels", "slot": "heels", "cost": 50,
     "her": 0.8, "bull": 0.4},
)
_CARE = ("clean", "shine", "buckle") # the heel-worship sequence, in order
_SLOTS = ("outfit", "heels") # a complete look fills both


class DressAndHeels:
    HER_WEIGHT = 0.6 # her taste weighs a bit more (she has to want it) ...
    BULL_WEIGHT = 0.4 # ... but the bull's pull matters (what gets her bred)

    def __init__(self, memory: MemoryRepository, credits: CreditRepository,
                 *, rng: Random | None = None) -> None:
        self._memory = memory
        self._credits = credits
        self._rng = rng or Random()
        self.chosen: dict[str, dict] = {} # slot -> item
        self.bled = 0 # credits spent on her look (findom)
        self.care_idx = 0 # progress through the heel-care sequence
        self.peeks = 0 # peeks earned by worshipping the heels

    def balance(self) -> int:
        return self._credits.balance()

    def catalog(self) -> list[dict]:
        return [dict(i) for i in _CATALOG]

    def _find(self, item_id: str) -> dict | None:
        return next((dict(i) for i in _CATALOG if i["id"] == item_id), None)

    def buy(self, item_id: str) -> dict:
        """Buy an item for her look (findom spend). Fails if unaffordable; a new item replaces its
        slot (no refund). Choosing heels resets the worship sequence."""
        item = self._find(item_id)
        if item is None:
            return {"ok": False, "line": "No such thing in the shop."}
        if self.balance() < item["cost"]:
            return {"ok": False, "line": "You can't afford that for her. Earn more, provider."}
        self._credits.apply(-item["cost"], f"dress:{item['id']}")
        self.bled += item["cost"]
        self._memory.bump(signals.DRAINED, item["cost"])
        self.chosen[item["slot"]] = item
        if item["slot"] == "heels":
            self.care_idx = 0 # new heels to worship
        return {"ok": True, "item": item, "look": self.look_score(),
                "line": f"You buy her {item['name']} — for him to enjoy. You pay; she wears."}

    def look_score(self) -> float:
        """How well the chosen look matches her taste + the bull's (0–100). Empty slots score 0."""
        if not self.chosen:
            return 0.0
        total = sum(i["her"] * self.HER_WEIGHT + i["bull"] * self.BULL_WEIGHT
                    for i in self.chosen.values())
        return round(total / len(_SLOTS) * 100.0, 1)

    def care(self) -> dict:
        """Worship the heels he bought — clean → shine → buckle, in order. Completing the sequence
        earns a PEEK. Needs heels chosen."""
        if "heels" not in self.chosen:
            return {"ok": False, "line": "Buy her heels first — then you may tend to them."}
        step = _CARE[self.care_idx]
        self.care_idx += 1
        if self.care_idx >= len(_CARE):
            self.care_idx = 0
            self.peeks += 1
            return {"ok": True, "step": step, "peek": True,
                    "line": "Buckled, gleaming, ready for him. For that, you've earned a look."}
        return {"ok": True, "step": step, "peek": False,
                "line": f"You {step} the heels he'll enjoy on her — careful, reverent."}

    def summary(self) -> dict:
        return {"chosen": {s: i["name"] for s, i in self.chosen.items()}, "look": self.look_score(),
                "bled": self.bled, "balance": self.balance(), "peeks": self.peeks,
                "care_step": _CARE[self.care_idx], "care_idx": self.care_idx}
