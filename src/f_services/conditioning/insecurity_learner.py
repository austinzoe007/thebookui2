"""InsecurityLearner — the self-learning loop, v1.

Reads ONLY the signals the app already logs about HIM (sessions, edges/heat, thumbs, mantra reps,
casino bleed, safe-words) and turns them into three actionable reads:

  * **escalation_level()** — how hard to run, in [0,1]. Rises with engagement (sessions + mantra
    reps), but is **readiness-gated**: frequent safe-wording damps it (he's near capacity — graded,
    don't push past it). Drives cross-session escalation (later sessions start harsher/longer).
  * **preferred_personas() / preferred_modes()** — which voice + mode actually land (thumbs + what
    led to release), so the guide leans on what works.
  * **note() / weights() / insecurities()** — accumulate which beats/themes land hardest (what he
    edges on / rates up) → weight which to deploy. The "learn his insecurities and use them" piece.

Self-directed: it only reads his own in-app behaviour; nothing external. Pure of GPU/LLM.
"""
from __future__ import annotations

import logging

from src.c_data.repositories import MemoryRepository
from src.f_services.conditioning import signals

log = logging.getLogger(__name__)

_PERSONAS = ("guide", "her", "bull")
_ESCALATION_FLOOR = 0.3 # heavy braking damps toward this, never to zero
_READY_THRESHOLD = 0.6 # readiness_factor above this = ok to escalate further
_TONE_BASELINE = 0.35 # the gentlest starting tone the escalation ramp ever suggests
_TONE_GAIN = 0.5 # how much FULL engagement adds on top of the baseline


class InsecurityLearner:
    def __init__(self, memory: MemoryRepository) -> None:
        self._memory = memory

    # --- escalation ramp (engagement -> harder; cold-start readiness brake) ------------------
    # Two-learner contract (B3, docs/.md): this counter readiness is only the
    # COLD-START stand-in. Once durable SessionRecords exist, SessionLearner.readiness() wins and
    # supersedes it for the web tone gate (never double-applied). See `web._suggested_tone`.
    def escalation_progress(self) -> float:
        """Raw engagement progress in [0,1] — rises with sessions + mantra reps; the UN-gated ramp
        input (how far along the cross-session curve he is BEFORE any backoff). web gates this by
        the authoritative readiness; the counter brake below is only the cold-start gate."""
        sessions = self._memory.get_int(signals.LIVE_SESSIONS)
        mantras = self._memory.get_int(signals.MANTRAS)
        return min(1.0, sessions * 0.06 + mantras * 0.008)

    def escalation_level(self) -> float:
        """Engagement progress damped by the cold-start readiness brake, [0,1]. Kept brake-damped
        for the consumers with NO other readiness gate (the graded task ceiling, the agent read);
        the web tone path uses the un-gated ramp + the authoritative readiness instead."""
        return round(max(0.0, min(1.0, self.escalation_progress() * self.readiness_factor())), 3)

    def readiness_factor(self) -> float:
        """The COLD-START readiness gate, [floor,1.0]: frequent safe-wording (per session) damps
        intensity. A crude LIFETIME brake-rate that never recovers — so once SessionRecords exist
        the recency-weighted SessionLearner.readiness() supersedes it (the two-learner contract)."""
        sessions = self._memory.get_int(signals.LIVE_SESSIONS)
        safewords = self._memory.get_int(signals.SAFEWORD)
        brake_rate = safewords / max(1, sessions)
        return max(_ESCALATION_FLOOR, 1.0 - 1.5 * brake_rate)

    def readiness_ok(self) -> bool:
        """Whether it's safe to push intensity UP (not braking much lately)."""
        return self.readiness_factor() >= _READY_THRESHOLD

    def recommended_tone(self) -> float:
        """Starting tone (0 soft .. 1 harsh) from the cold-start-gated escalation — the agent read.
        The web /live form uses ramp_tone() gated by the authoritative readiness instead."""
        return round(_TONE_BASELINE + _TONE_GAIN * self.escalation_level(), 2)

    def ramp_tone(self) -> float:
        """The UN-gated engagement tone target [baseline .. baseline+gain] — the cross-session ramp
        BEFORE the safety backoff. web multiplies this by the ONE authoritative readiness gate
        (records win once they exist), so the backoff is applied exactly once (the B3 contract)."""
        return round(_TONE_BASELINE + _TONE_GAIN * self.escalation_progress(), 2)

    # --- preferences (what lands) -----------------------------------------------------------
    def preferred_personas(self) -> list[tuple[str, int]]:
        """Personas ranked by what lands: thumbs-up + releases, minus thumbs-down."""
        scored = []
        for p in _PERSONAS:
            score = (2 * self._memory.get_int(signals.rating_persona(p, "up"))
                     + self._memory.get_int(signals.win_persona(p))
                     - self._memory.get_int(signals.rating_persona(p, "down")))
            scored.append((p, score))
        return sorted(scored, key=lambda x: x[1], reverse=True)

    def preferred_modes(self) -> list[tuple[str, int]]:
        """Modes ranked by how often each led to release (win:mode:<mode>)."""
        raw = self._memory.prefixed(signals.WIN_MODE_PREFIX)
        modes = {k.split(signals.WIN_MODE_PREFIX, 1)[1]: v for k, v in raw.items()}
        return sorted(modes.items(), key=lambda x: x[1], reverse=True)

    # --- insecurity weighting (which beats/themes to lean on) -------------------------------
    def note(self, dimension: str, value: str, weight: int = 1) -> None:
        """Record that a (dimension, value) LANDED — he edged on / rated up / replayed it."""
        if value:
            self._memory.bump(f"land:{dimension}:{value}", weight)

    def weights(self, dimension: str) -> dict[str, float]:
        """Normalised [0,1] landing weights for a dimension (e.g. which beats hit hardest)."""
        raw = self._memory.prefixed(f"land:{dimension}:")
        if not raw:
            return {}
        peak = max(raw.values()) or 1
        return {k.split(f"land:{dimension}:", 1)[1]: round(v / peak, 3) for k, v in raw.items()}

    def insecurities(self, dimension: str = "beat", top: int = 3) -> list[str]:
        """His top-landing values on a dimension — what to lean on (e.g. the beats that break him)."""
        return [k for k, _ in sorted(self.weights(dimension).items(),
                                     key=lambda x: x[1], reverse=True)[:top]]
