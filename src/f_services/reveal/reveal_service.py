"""RevealService — the "confession" payload, SYNTHETIC / fictional-cast version.

It surfaces a fictional character's in-fiction "debrief / confession" line — placeholder text
from an authored pool (or lines supplied per character); the optional audio is rendered by a
generic TtsClient voice (a synthetic narrator voice).

Same surface the games (the Diary) expect — `confession_tape(out_path) -> Reveal | None`
plus `next()` — so nothing downstream changes. Pure selection logic (seedable RNG); the TTS
sits behind the TtsClient port so it stays testable and optional (text-only when absent).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from random import Random

from src.a_interfaces.ports import TtsClient

log = logging.getLogger(__name__)

# Authored, fictional placeholder confessions. Swap/extend per character via the constructor.
# Invented lines for original characters.
_DEFAULT_LINES: tuple[str, ...] = (
    "She told me she'd been thinking about it all week, and that she finally let it happen.",
    "She said he didn't even ask — he just took his time, and she let him.",
    "She admitted she liked being wanted like that, and that she's not sorry.",
    "She whispered that it was better than she expected, and that there'll be a next time.",
    "She said you should hear how she sounded — and that you already know your place.",
)


@dataclass(frozen=True, slots=True)
class Reveal:
    kind: str # words | surprise | confession
    text: str
    bull_id: str | None = None
    moment_id: int | None = None # kept for interface parity (unused in the clean repo)
    audio_path: str | None = None # a GENERIC synthetic-voice render (confession), or None


class RevealService:
    def __init__(
        self,
        *,
        lines: tuple[str, ...] | None = None,
        tts: TtsClient | None = None,
        voice_ref: str | None = None,
        rng: Random | None = None,
    ) -> None:
        self._lines = lines or _DEFAULT_LINES
        self._tts = tts
        self._voice_ref = voice_ref
        self._rng = rng or Random()

    def words_on_clips(self) -> Reveal | None:
        """A fictional line (no scene link in the clean repo)."""
        if not self._lines:
            return None
        return Reveal("words", self._rng.choice(self._lines))

    def surprise_drop(self) -> Reveal | None:
        """An unprompted fictional line."""
        if not self._lines:
            return None
        return Reveal("surprise", self._rng.choice(self._lines))

    def confession_tape(self, out_path: str) -> Reveal | None:
        """A fictional confession line, optionally voiced by a GENERIC synthetic voice."""
        if not self._lines:
            return None
        text = self._rng.choice(self._lines)
        if self._tts is None or not self._voice_ref:
            return Reveal("confession", text) # text-only when no voice configured
        if not self._tts.synthesize(text=text, voice_id=self._voice_ref, out_path=out_path):
            log.warning("confession tape: TTS synth produced nothing -> %s", out_path)
            return Reveal("confession", text) # graceful: still return the text
        log.info("confession tape: rendered %d-char fictional line -> %s", len(text), out_path)
        return Reveal("confession", text, audio_path=out_path)

    def next(self) -> Reveal | None:
        """Mood-pick a non-confession reveal."""
        for pick in self._rng.sample(("words", "surprise"), k=2):
            r = self.words_on_clips() if pick == "words" else self.surprise_drop()
            if r:
                return r
        return None
