"""Poker — "Bet the Wife", heads-up Hold'em where she is the pot.

Real poker (a true game of skill / odds / bluff) with the women as the stakes: heads-up Texas
Hold'em vs a bull. When he LOSES a hand the winning bull takes her over the felt (the at-the-table
scene plays) while the next hand deals; a rare WON hand is a rare reward (GRANT-MOST). His skill is
real — correct hand ranking, betting, and bluffing all matter.

The skill core is a correct 7-card evaluator (best five of seven). Betting is a simplified-but-real
heads-up loop: an ante, then one check/bet decision per street, with the bull calling or folding by
its made-hand strength — so value-betting AND bluffing both work. Chips are in-app credits (findom
FICTIONAL); a lost hand bleeds to signals.DRAINED.

NON-NEGOTIABLES: findom fictional (chips) · consent double-gate (her + bulls real) · GRANT-MOST (a
won hand rewards) · love-core (she's enjoying it — not degradation) · the brake. The at-the-table
scene + bull art + the "bulls run hotter" difficulty knob are the gen-/content-gated build-up.
"""
from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from itertools import combinations
from random import Random

from src.c_data.repositories import CreditRepository, MemoryRepository
from src.f_services.conditioning import signals

_RANK_STR = {14: "A", 13: "K", 12: "Q", 11: "J", 10: "10", 9: "9", 8: "8",
             7: "7", 6: "6", 5: "5", 4: "4", 3: "3", 2: "2"}
_SUIT_STR = "♠♥♦♣"
_CAT = {8: "straight flush", 7: "four of a kind", 6: "full house", 5: "flush",
        4: "straight", 3: "three of a kind", 2: "two pair", 1: "pair", 0: "high card"}


def card_str(card: tuple[int, int]) -> str:
    return _RANK_STR[card[0]] + _SUIT_STR[card[1]]


def _eval5(cards: list[tuple[int, int]]) -> tuple:
    """Rank exactly five cards → a comparable (category, *tiebreakers) tuple. Higher is better."""
    ranks = sorted((c[0] for c in cards), reverse=True)
    is_flush = len({c[1] for c in cards}) == 1
    distinct = sorted(set(ranks), reverse=True)
    straight_high = None
    if len(distinct) == 5:
        if distinct[0] - distinct[4] == 4:
            straight_high = distinct[0]
        elif distinct == [14, 5, 4, 3, 2]: # the wheel (A-2-3-4-5)
            straight_high = 5
    counts = Counter(ranks)
    by = sorted(counts.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    pat = [n for _, n in by]
    ord_ranks = [r for r, _ in by]
    if straight_high and is_flush:
        return (8, straight_high)
    if pat[0] == 4:
        return (7, ord_ranks[0], ord_ranks[1])
    if pat[0] == 3 and pat[1] >= 2:
        return (6, ord_ranks[0], ord_ranks[1])
    if is_flush:
        return (5, *ranks)
    if straight_high:
        return (4, straight_high)
    if pat[0] == 3:
        kick = sorted((r for r in ranks if r != ord_ranks[0]), reverse=True)[:2]
        return (3, ord_ranks[0], *kick)
    if pat[0] == 2 and pat[1] == 2:
        pairs = sorted((r for r, n in counts.items() if n == 2), reverse=True)
        kicker = max(r for r in ranks if r not in pairs)
        return (2, pairs[0], pairs[1], kicker)
    if pat[0] == 2:
        kick = sorted((r for r in ranks if r != ord_ranks[0]), reverse=True)[:3]
        return (1, ord_ranks[0], *kick)
    return (0, *ranks)


def best_hand(cards: list[tuple[int, int]]) -> tuple:
    """Best five-card value from 5–7 cards."""
    if len(cards) <= 5:
        return _eval5(cards)
    return max(_eval5(list(c)) for c in combinations(cards, 5))


def hand_name(value: tuple) -> str:
    return _CAT.get(value[0], "high card")


class PokerTable:
    """A heads-up Hold'em hand vs a bull — she is the pot; lose and he hands her over the felt."""

    STREETS = ("preflop", "flop", "turn", "river")

    def __init__(self, memory: MemoryRepository, credits: CreditRepository, *,
                 rng: Random | None = None, bull: str = "the bull",
                 deck_factory: Callable[[], list[tuple[int, int]]] | None = None) -> None:
        self._memory = memory
        self._credits = credits
        self._rng = rng or Random()
        self.bull = bull
        self._deck_factory = deck_factory or self._shuffled_deck
        self._deck: list[tuple[int, int]] = []
        self.player: list[tuple[int, int]] = []
        self.bull_hole: list[tuple[int, int]] = []
        self.board: list[tuple[int, int]] = []
        self.ante = 0
        self.bet_unit = 0
        self.pot = 0
        self.player_in = 0
        self.street = "preflop"
        self.status = "idle" # idle · acting · settled
        self.outcome = "" # "" · won · lost · folded · bull_folded
        self.line = ""

    # ---- read-outs ---------------------------------------------------------------------------
    def balance(self) -> int:
        return self._credits.balance()

    def _shuffled_deck(self) -> list[tuple[int, int]]:
        deck = [(r, s) for r in range(2, 15) for s in range(4)]
        self._rng.shuffle(deck)
        return deck

    def _draw(self) -> tuple[int, int]:
        return self._deck.pop(0)

    # ---- the hand ----------------------------------------------------------------------------
    def deal(self, ante: int = 20) -> dict:
        """Ante up and deal a fresh hand (she's the pot). One check/bet decision per street."""
        if self.status == "acting":
            return {"ok": False, "line": "Play out the hand you're in first.",
                    "state": self.summary()}
        ante = max(1, int(ante))
        if self.balance() < ante:
            return {"ok": False, "line": "Not enough chips to ante.", "state": self.summary()}
        self._credits.apply(-ante, "poker:ante")
        self.ante = ante
        self.bet_unit = ante
        self.pot = ante * 2 # the bull antes too (abstract)
        self.player_in = ante
        self._deck = list(self._deck_factory())
        self.player = [self._draw(), self._draw()]
        self.bull_hole = [self._draw(), self._draw()]
        self.board = []
        self.street = "preflop"
        self.outcome = ""
        self.line = ""
        self.status = "acting"
        return {"ok": True, "state": self.summary()}

    def check(self) -> dict:
        """Check — commit nothing this street; the bull checks back. Advance."""
        if self.status != "acting":
            return {"ok": False, "line": "Deal a hand first.", "state": self.summary()}
        return self._advance_street()

    def bet(self) -> dict:
        """Bet one unit (value or bluff). The bull calls with a made hand, else folds (you win)."""
        if self.status != "acting":
            return {"ok": False, "line": "Deal a hand first.", "state": self.summary()}
        if self.balance() < self.bet_unit:
            return {"ok": False, "line": "Not enough chips to bet.", "state": self.summary()}
        self._credits.apply(-self.bet_unit, "poker:bet")
        self.player_in += self.bet_unit
        self.pot += self.bet_unit
        if self._bull_calls():
            self.pot += self.bet_unit # the bull calls (abstract)
            return self._advance_street()
        return self._finish("bull_folded") # bluff/value got through — a rare win

    def fold(self) -> dict:
        """Fold — forfeit her. The bull takes the pot, and her, at the table."""
        if self.status != "acting":
            return {"ok": False, "line": "Deal a hand first.", "state": self.summary()}
        return self._finish("folded")

    # ---- internals ---------------------------------------------------------------------------
    def _bull_calls(self) -> bool:
        if self.street == "preflop":
            r = sorted((c[0] for c in self.bull_hole), reverse=True)
            return r[0] == r[1] or r[0] >= 12 # a pair or a Q+ high card
        return best_hand(self.bull_hole + self.board)[0] >= 1 # any made pair or better

    def _advance_street(self) -> dict:
        idx = self.STREETS.index(self.street)
        if idx == 0:
            self.board += [self._draw(), self._draw(), self._draw()]
            self.street = "flop"
        elif idx in (1, 2):
            self.board.append(self._draw())
            self.street = "turn" if idx == 1 else "river"
        else:
            return self._showdown()
        return {"ok": True, "state": self.summary()}

    def _showdown(self) -> dict:
        mine = best_hand(self.player + self.board)
        theirs = best_hand(self.bull_hole + self.board)
        return self._finish("won" if mine > theirs else ("lost" if mine < theirs else "split"))

    def _finish(self, outcome: str) -> dict:
        self.outcome = outcome
        self.status = "settled"
        won_pot = outcome in ("won", "bull_folded")
        if won_pot:
            self._credits.apply(self.pot, f"poker:{outcome}")
        elif outcome == "split":
            self._credits.apply(self.player_in, "poker:split") # chips back, no winnings
        else:
            self._memory.bump(signals.DRAINED, self.player_in) # she's taken; chips gone
        self.line = self._line(outcome)
        return {"ok": True, "result": outcome, "reward": won_pot,
                "bull": outcome in ("lost", "folded"), "line": self.line, "state": self.summary()}

    def _line(self, outcome: str) -> str:
        if outcome == "won":
            return "You take the hand — and her. A rare night the table is yours. She's delighted."
        if outcome == "bull_folded":
            return f"{self.bull} folds — your bet got through. You keep her this hand. Savour it."
        if outcome == "split":
            return "A split pot. Nobody takes her cleanly this time. Deal again."
        if outcome == "folded":
            return f"You fold and hand her over. {self.bull} takes her at the table as you rebuy."
        return f"{self.bull} out-played you. He collects the pot — and takes her over the felt."

    # ---- summary -----------------------------------------------------------------------------
    def summary(self) -> dict:
        show_bull = self.status == "settled"
        cards = self.player + self.board
        made = best_hand(cards) if len(cards) >= 5 else None # a hand needs 5 cards to name
        return {"bull": self.bull, "player": [card_str(c) for c in self.player],
                "bull_hole": [card_str(c) for c in self.bull_hole] if show_bull else ["??", "??"],
                "board": [card_str(c) for c in self.board], "pot": self.pot,
                "player_in": self.player_in, "street": self.street, "status": self.status,
                "outcome": self.outcome, "hand_name": hand_name(made) if made else "",
                "reward": self.outcome in ("won", "bull_folded"),
                "bull_takes": self.outcome in ("lost", "folded"),
                "balance": self.balance(), "line": self.line}
