"""Huff-style slot engine — 243-ways base + the full Huff N' Even More Puff feature set.

Faithful to the *mechanics* of Huff N' Even More Puff (Light & Wonder) — replicated, not copied:
generic symbol keys (themed to real assets by CasinoService), no trade dress.

  - Base game: 5 reels x 3 rows, **243 ways**, left-to-right on adjacent reels; pays x bet/20.
    WILD (her, reels 2-4) substitutes. Scatters: HARD HAT, BUZZ SAW, GOLD BUZZ SAW.
  - **6+ HARD HATs -> Free Spins**: each free spin lays/upgrades FRAMES (none->straw->stick->brick);
    at the end every framed cell becomes a HOUSE and reveals a prize (straw small ... brick Grand).
  - **3+ BUZZ SAWs -> Wheel** -> a jackpot OR a feature: Free Spins / **Buzz Saw** (saws sweep a
    row, framing along the path) / **Mega Hat** (a giant hat frames a whole block) / **Mansions**
    (brick frames only — premium) / Upgrade.
  - **2+ BUZZ SAW + GOLD SAW -> Upgrade Wheel** -> the **Super** features (grid expands to 6 rows)
    or Super/Grand/Major jackpots.
  - Jackpots: Mini / Minor / Major / Grand / Super.

Pure + seedable: the whole outcome — base grid, every feature spin's frame snapshot, the house
reveals, the wheel — is computed up front so the web layer just animates it. RTP tuned by
simulation (`simulate_rtp`).
"""
from __future__ import annotations

import random
from dataclasses import dataclass

REELS, ROWS_BASE, ROWS_SUPER = 5, 3, 6
WILD = "wild"
HARDHAT = "hardhat"
BUZZSAW = "buzzsaw"
GOLDSAW = "goldsaw"
FREE_SPINS_TRIGGER = 6
WHEEL_TRIGGER = 3
SPINS = 6
NONE, STRAW, STICK, BRICK = 0, 1, 2, 3
_FRAME_NAME = {STRAW: "straw", STICK: "stick", BRICK: "brick"}

# feature kinds (each is a frame-building bonus that ends in house reveals)
FREESPINS, BUZZ, MEGA, MANSIONS = "freespins", "buzzsaw", "megahat", "mansions"

JACKPOTS = {"mini": 30, "minor": 120, "major": 500, "grand": 2500, "super": 8000}

_PAYS = {
    "fucking": (6, 20, 66),
    "blowjob": (4, 12, 38),
    "handjob": (2, 6, 20),
    "her": (1, 4, 12),
    "him": (1, 3, 8),
}
PAY_SYMBOLS = tuple(_PAYS)

_WEIGHTS = {
    "fucking": 6, "blowjob": 8, "handjob": 10, "her": 13, "him": 18,
    WILD: 3, HARDHAT: 7, BUZZSAW: 2, GOLDSAW: 1,
}


@dataclass
class WaysWin:
    symbol: str
    length: int
    ways: int
    win: int


@dataclass
class House:
    col: int
    row: int
    kind: str
    credits: int
    jackpot: str | None = None


@dataclass
class FeatureSpin:
    frames: list[list[int]] # frame level per cell AFTER this spin (cols x rows)
    note: str = "" # what happened ("hard hats", "saw sweep", ...)
    retrigger: bool = False


@dataclass
class FeatureResult:
    kind: str
    rows: int
    super: bool
    spins: list[FeatureSpin]
    houses: list[House]
    jackpots: list[str]
    total: int
    retriggers: int = 0


@dataclass
class WheelResult:
    upgrade: bool
    segment: str # a jackpot key, a feature kind, or 'upgrade'
    credits: int
    jackpot: str | None
    feature: FeatureResult | None


@dataclass
class SpinResult:
    grid: list[list[str]]
    ways_wins: list[WaysWin]
    base_win: int
    hardhats: int
    buzzsaws: int
    goldsaws: int
    free_spins: FeatureResult | None
    wheel: WheelResult | None
    total_win: int
    top_jackpot: str | None


class HuffSlot:
    def __init__(self, *, weights: dict[str, int] | None = None,
                 rng: random.Random | None = None) -> None:
        w = weights or _WEIGHTS
        self._bag = [k for k, n in w.items() for _ in range(n)]
        self._feat_bag = [k for k in self._bag if k not in (BUZZSAW, GOLDSAW)]
        self._rng = rng or random.Random()

    # --- public ------------------------------------------------------------------
    def spin(self, bet: int) -> SpinResult:
        bet = max(1, int(bet))
        grid = self._roll(self._bag)
        ways = self._ways_wins(grid, bet)
        base_win = sum(w.win for w in ways)
        hh, bz, gs = (self._count(grid, k) for k in (HARDHAT, BUZZSAW, GOLDSAW))

        free = self._run_feature(FREESPINS, bet, trigger_grid=grid) \
            if hh >= FREE_SPINS_TRIGGER else None
        wheel = None
        if gs >= 1 and bz >= 2:
            wheel = self._wheel(bet, upgrade=True)
        elif bz >= WHEEL_TRIGGER:
            wheel = self._wheel(bet)

        total = base_win + (free.total if free else 0)
        jackpots = list(free.jackpots if free else [])
        if wheel:
            total += wheel.credits + (wheel.feature.total if wheel.feature else 0)
            if wheel.jackpot:
                jackpots.append(wheel.jackpot)
            if wheel.feature:
                jackpots += wheel.feature.jackpots
        return SpinResult(grid, ways, base_win, hh, bz, gs, free, wheel, total,
                          self._top(jackpots))

    def simulate_rtp(self, spins: int, bet: int = 20) -> float:
        return sum(self.spin(bet).total_win for _ in range(spins)) / (spins * bet)

    # --- base game ---------------------------------------------------------------
    def _roll(self, bag: list[str]) -> list[list[str]]:
        grid = [[self._rng.choice(bag) for _ in range(ROWS_BASE)] for _ in range(REELS)]
        for col in (0, 4): # WILD only on reels 2-4
            for row in range(ROWS_BASE):
                while grid[col][row] == WILD:
                    grid[col][row] = self._rng.choice(bag)
        return grid

    def _ways_wins(self, grid: list[list[str]], bet: int) -> list[WaysWin]:
        wins: list[WaysWin] = []
        for sym in PAY_SYMBOLS:
            counts = []
            for col in range(REELS):
                c = sum(1 for row in range(ROWS_BASE)
                        if grid[col][row] == sym or (grid[col][row] == WILD and 1 <= col <= 3))
                counts.append(c)
            length, ways = 0, 1
            for col in range(REELS):
                if counts[col] == 0:
                    break
                length += 1
                ways *= counts[col]
            if length >= 3:
                win = round(_PAYS[sym][length - 3] * ways * bet / 20)
                if win:
                    wins.append(WaysWin(sym, length, ways, win))
        return wins

    @staticmethod
    def _count(grid: list[list[str]], key: str) -> int:
        return sum(1 for col in grid for cell in col if cell == key)

    # --- features: build straw -> stick -> brick houses --------------------------
    def _run_feature(self, kind: str, bet: int, *, super_: bool = False,
                     trigger_grid: list[list[str]] | None = None) -> FeatureResult:
        rows = ROWS_SUPER if super_ else ROWS_BASE
        frames = [[NONE] * rows for _ in range(REELS)]
        if kind == FREESPINS and trigger_grid is not None:
            for c in range(REELS):
                for r in range(min(rows, ROWS_BASE)):
                    if trigger_grid[c][r] == HARDHAT:
                        frames[c][r] = STRAW
        spins: list[FeatureSpin] = []
        remaining, retriggers, steps = SPINS, 0, 0
        while remaining > 0 and steps < 40:
            remaining -= 1
            steps += 1
            note, retrig = self._feature_step(kind, frames, rows, bet, steps)
            if retrig:
                remaining += 1
                retriggers += 1
            spins.append(FeatureSpin([col[:] for col in frames], note, retrig))

        houses = [self._reveal_house(c, r, frames[c][r], bet, super_)
                  for c in range(REELS) for r in range(rows) if frames[c][r] != NONE]
        jackpots = sorted({h.jackpot for h in houses if h.jackpot})
        total = sum(h.credits for h in houses) + sum(JACKPOTS[h.jackpot]
                                                     for h in houses if h.jackpot)
        return FeatureResult(kind, rows, super_, spins, houses, jackpots, total, retriggers)

    def _feature_step(self, kind: str, frames, rows: int, bet: int, step: int) -> tuple[str, bool]:
        """One feature spin: lay frames according to the feature's signature mechanic."""
        if kind == BUZZ:
            row, start = self._rng.randrange(rows), self._rng.randrange(REELS)
            for col in range(start, min(REELS, start + self._rng.randint(1, 3))):
                self._place_frame(frames, col, row, rows) # one saw sweeps part of a row
            return "saw sweep", False
        if kind == MEGA:
            if step == 1: # the giant hat drops once, framing a block
                c0, r0 = self._rng.randrange(REELS - 1), self._rng.randrange(rows - 1)
                for c in (c0, c0 + 1):
                    for r in (r0, r0 + 1):
                        self._place_frame(frames, c, r, rows)
                return "mega hat 2x2", False
            return self._lay_hats(frames, rows, self._rng.randint(0, 1))
        if kind == MANSIONS: # premium: brick frames only, sparse
            c, r = self._rng.randrange(REELS), self._rng.randrange(rows)
            if frames[c][r] != BRICK:
                frames[c][r] = BRICK
            return "brick", False
        return self._lay_hats(frames, rows, self._rng.randint(0, 2)) # FREESPINS

    def _lay_hats(self, frames, rows: int, hats: int) -> tuple[str, bool]:
        for _ in range(hats):
            self._place_frame(frames, self._rng.randrange(REELS), self._rng.randrange(rows), rows)
        return f"{hats} hard hats", hats >= 3

    def _place_frame(self, frames, col: int, row: int, rows: int) -> None:
        if frames[col][row] < BRICK:
            frames[col][row] += 1
            return
        flat = [(c, r) for c in range(REELS) for r in range(rows) if (c, r) != (col, row)]
        for level in (STICK, STRAW):
            ups = [(c, r) for c, r in flat if frames[c][r] == level]
            if ups:
                c, r = self._rng.choice(ups)
                frames[c][r] += 1
                return
        frameless = [(c, r) for c, r in flat if frames[c][r] == NONE]
        if frameless:
            c, r = self._rng.choice(frameless)
            frames[c][r] = STRAW

    def _reveal_house(self, col: int, row: int, level: int, bet: int, super_: bool) -> House:
        kind = _FRAME_NAME[level]
        if level == STRAW:
            return House(col, row, kind, self._rng.randint(1, 3) * bet // 6) # ~0.16-0.5x
        if level == STICK:
            r = self._rng.random()
            if r < 0.015:
                return House(col, row, kind, 0, "minor")
            if r < 0.06:
                return House(col, row, kind, 0, "mini")
            return House(col, row, kind, self._rng.randint(1, 3) * bet // 2) # 0.5-1.5x
        # brick
        r = self._rng.random()
        if super_ and r < 0.0008:
            return House(col, row, kind, 0, "super")
        if r < 0.003:
            return House(col, row, kind, 0, "grand")
        if r < 0.012:
            return House(col, row, kind, 0, "major")
        if r < 0.040:
            return House(col, row, kind, 0, "minor")
        if r < 0.100:
            return House(col, row, kind, 0, "mini")
        return House(col, row, kind, self._rng.randint(2, 8) * bet // 2) # 1-4x

    # --- wheels ------------------------------------------------------------------
    def _wheel(self, bet: int, upgrade: bool = False) -> WheelResult:
        if upgrade: # rarer, premium: mostly SUPER features
            segs = (["super"] * 1 + ["grand"] * 2 + ["major"] * 5
                    + [(BUZZ,), (MEGA,), (MANSIONS,)] * 10)
            seg = self._rng.choice(segs)
            if isinstance(seg, tuple):
                feat = self._run_feature(seg[0], bet, super_=True)
                return WheelResult(True, seg[0], 0, None, feat)
            return WheelResult(True, seg, JACKPOTS[seg], seg, None)
        # regular wheel: mostly features + Mini; bigger jackpots are tiny slices
        segs = (["mini"] * 20 + ["minor"] * 4 + ["major"] * 1 + ["upgrade"] * 2
                + [(FREESPINS,), (BUZZ,), (MEGA,), (MANSIONS,)] * 8)
        seg = self._rng.choice(segs)
        if seg == "upgrade":
            return self._wheel(bet, upgrade=True)
        if isinstance(seg, tuple):
            feat = self._run_feature(seg[0], bet)
            return WheelResult(False, seg[0], 0, None, feat)
        return WheelResult(False, seg, JACKPOTS[seg], seg, None)

    @staticmethod
    def _top(jackpots: list[str]) -> str | None:
        for j in ("super", "grand", "major", "minor", "mini"):
            if j in jackpots:
                return j
        return None
