"""Blackjack — "Good Job Honey", the canonical casino through-line.

Real blackjack (hit / stand / double — a true decision+odds game) driving the cuck through-line:
  WIN → "good job honey," and she rewards him (the toy strokes him — her touch). GRANT-MOST: wins
         reward warmly, and they come often enough to keep him at the table.
  LOSE → the bull takes his turn with her (the scene plays).
The house edge means he loses more than he wins — so the bull gets most turns, and the warm wins are
*just enough* to keep him there: the quiet provider/pity retention bind. This is
the CANONICAL win=her-touch / lose=bull's-turn instance — prototyped here, then applied to the rest.

Service-style (memory + credits); findom FICTIONAL (bets are in-app credits; the net loss bleeds to
signals.DRAINED). The win-reward drives the toy seam (toy.milk/vibrate — Intiface, OUTPUT-only,
hardware-gated; degrades to an on-screen handjob clip) at the device/web layer; the BRAKE stops the
toy instantly. Here the engine flags the reward; the embodied toy + the lose→bull scene are the
gen-/hardware-gated build-up.

NON-NEGOTIABLES: findom fictional · no pain/overstim (the toy reward is gentle/milking) · the brake
stops the toy at once · GRANT-MOST (wins DO reward) · love-core (the "good job honey" warmth is the
heart of it) · adults only.
"""
from __future__ import annotations

from collections.abc import Callable
from random import Random

from src.c_data.repositories import CreditRepository, MemoryRepository
from src.f_services.conditioning import signals

_RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
_HOSTS = {"nova": "Nova", "lux": "Lux", "sable": "Sable"}


def _value(rank: str) -> int:
    if rank == "A":
        return 11
    if rank in ("10", "J", "Q", "K"):
        return 10
    return int(rank)


def hand_value(cards: list[str]) -> tuple[int, bool]:
    """Best total for a hand + whether it's soft (an ace still counted as 11)."""
    total = sum(_value(c) for c in cards)
    aces = sum(1 for c in cards if c == "A")
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total, aces > 0 and total <= 21


class Blackjack:
    """A real hit/stand/double engine on the through-line (win=her-touch / lose=bull's-turn)."""

    def __init__(self, memory: MemoryRepository, credits: CreditRepository, *,
                 rng: Random | None = None, host: str = "nova",
                 deck_factory: Callable[[], list[str]] | None = None) -> None:
        self._memory = memory
        self._credits = credits
        self._rng = rng or Random()
        self.host = host if host in _HOSTS else "nova"
        self._deck_factory = deck_factory or self._shuffled_deck
        self._deck: list[str] = []
        self.player: list[str] = []
        self.dealer: list[str] = []
        self.bet = 0
        self.doubled = False
        self.outcome = "" # "" · blackjack · win · push · lose
        self.status = "idle" # idle · player · dealer · settled

    # ---- read-outs ---------------------------------------------------------------------------
    def balance(self) -> int:
        return self._credits.balance()

    def _shuffled_deck(self) -> list[str]:
        deck = [r for r in _RANKS for _ in range(4)]
        self._rng.shuffle(deck)
        return deck

    def _draw(self) -> str:
        return self._deck.pop(0)

    # ---- the hand ----------------------------------------------------------------------------
    def deal(self, bet: int) -> dict:
        """Place a bet and deal a fresh hand. Naturals settle at once. No re-deal mid-hand."""
        if self.status == "player":
            return {"ok": False, "line": "Finish the hand you're in first.",
                    "state": self.summary()}
        bet = max(1, int(bet))
        if self.balance() < bet:
            return {"ok": False, "line": "Not enough credits for that bet.",
                    "state": self.summary()}
        self._credits.apply(-bet, "blackjack:bet")
        self.bet = bet
        self.doubled = False
        self.outcome = ""
        self._deck = list(self._deck_factory())
        self.player = [self._draw(), self._draw()]
        self.dealer = [self._draw(), self._draw()]
        pv, _ = hand_value(self.player)
        dv, _ = hand_value(self.dealer)
        if pv == 21 or dv == 21: # a natural on either side settles immediately
            self.status = "dealer"
            return self._settle(natural=True)
        self.status = "player"
        return {"ok": True, "state": self.summary()}

    def hit(self) -> dict:
        """Draw a card. Bust → the bull's turn; exactly 21 → auto-stand."""
        if self.status != "player":
            return {"ok": False, "line": "Deal a hand first.", "state": self.summary()}
        self.player.append(self._draw())
        pv, _ = hand_value(self.player)
        if pv > 21:
            self.status = "dealer"
            return self._settle()
        if pv == 21:
            return self._stand()
        return {"ok": True, "state": self.summary()}

    def stand(self) -> dict:
        """Hold — the dealer plays it out, then the hand settles."""
        if self.status != "player":
            return {"ok": False, "line": "Deal a hand first.", "state": self.summary()}
        return self._stand()

    def double(self) -> dict:
        """Double the bet for exactly one more card, then stand. Only on the opening two cards."""
        if self.status != "player" or len(self.player) != 2:
            return {"ok": False, "line": "You can only double on your first two cards.",
                    "state": self.summary()}
        if self.balance() < self.bet:
            return {"ok": False, "line": "Not enough credits to double.", "state": self.summary()}
        self._credits.apply(-self.bet, "blackjack:double")
        self.bet += self.bet
        self.doubled = True
        self.player.append(self._draw())
        if hand_value(self.player)[0] > 21:
            self.status = "dealer"
            return self._settle()
        return self._stand()

    # ---- internals ---------------------------------------------------------------------------
    def _stand(self) -> dict:
        self.status = "dealer"
        while hand_value(self.dealer)[0] < 17: # dealer stands on all 17 (incl. soft 17)
            self.dealer.append(self._draw())
        return self._settle()

    def _settle(self, *, natural: bool = False) -> dict:
        pv, _ = hand_value(self.player)
        dv, _ = hand_value(self.dealer)
        if pv > 21:
            result = "lose" # he busted
        elif natural:
            pbj = pv == 21 and len(self.player) == 2
            dbj = dv == 21 and len(self.dealer) == 2
            result = "push" if pbj and dbj else ("blackjack" if pbj else "lose")
        elif dv > 21 or pv > dv:
            result = "win"
        elif pv < dv:
            result = "lose"
        else:
            result = "push"
        payback = {"blackjack": self.bet + int(self.bet * 3 / 2), "win": self.bet * 2,
                   "push": self.bet}.get(result, 0)
        if payback:
            self._credits.apply(payback, f"blackjack:{result}")
        self._memory.bump(signals.DRAINED, max(0, self.bet - payback))
        self.outcome = result
        self.status = "settled"
        return {"ok": True, "result": result, "reward": result in ("win", "blackjack"),
                "bull": result == "lose", "line": self._line(), "state": self.summary()}

    def _line(self) -> str:
        who = _HOSTS[self.host]
        if self.outcome in ("win", "blackjack"):
            return f"“Good job, honey.” {who} rewards you — her touch, warm and proud of you."
        if self.outcome == "push":
            return "A push. No reward, no bull — the table just resets. Again?"
        if self.outcome == "lose":
            return f"You lost the hand. {who} turns to the bull — it's his turn with her now."
        return ""

    # ---- summary -----------------------------------------------------------------------------
    def summary(self) -> dict:
        pv, psoft = hand_value(self.player) if self.player else (0, False)
        if self.status == "player" and self.dealer:
            dealer_cards = [self.dealer[0], "??"] # hole card hidden during his turn
            dv = _value(self.dealer[0])
        else:
            dealer_cards = list(self.dealer)
            dv = hand_value(self.dealer)[0] if self.dealer else 0
        return {"host": _HOSTS[self.host], "player": list(self.player), "dealer": dealer_cards,
                "player_value": pv, "player_soft": psoft, "dealer_value": dv, "bet": self.bet,
                "doubled": self.doubled, "balance": self.balance(), "status": self.status,
                "outcome": self.outcome, "reward": self.outcome in ("win", "blackjack"),
                "bull": self.outcome == "lose", "line": self._line()}
