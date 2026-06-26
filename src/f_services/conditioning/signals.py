"""Conditioning signal keys — the ONE owner of the MemoryRepository key namespace for the
cross-service conditioning substrate.

The conditioning signals are a flat key->counter store (`MemoryRepository`). Before this module the
keys were raw string literals duplicated across the writer (`ui/web.py` had become the writer-of-record
for the learning signals) and the readers (`insecurity_learner`, `casino_service`, `report_service`) —
a contract enforced only by every file typing the same string, so renaming a key silently broke the
learner with no error. This module is the single definition: constants for fixed keys, builders for the
parameterized ones, and the prefix the learner scans on.

The key STRINGS are a persistence contract — existing `memory` rows use these exact keys, so the values
here are pinned by `tests/test_signals.py`; change a value only deliberately (it orphans logged data).

Intra-service families that already own both ends with their own module constants are deliberately left
where they are: `chastity.*` (chastity.py), `orgasm.*` (orgasm_log.py), `trigger.word`
(trigger_service.py), `land:*` (insecurity_learner.py). This module owns the CROSS-service signals.

DEAD signals (written, no reader yet) are grouped + labelled below — kept for now (removing a write is a
behaviour call, U7 in the plan), but named here so the deadness is visible.
"""
from __future__ import annotations

# --- live-session lifecycle ---
LIVE_SESSIONS = "live_sessions" # sessions started (web writes; learner reads = engagement)
LIVE_LAST_SEEN = "live_last_seen" # ISO date of the last session (web-internal recency)
LIVE_LAST_OUTCOME = "live_last_outcome" # the last session's end phase (web-internal)

# --- conditioning counters ---
MANTRAS = "conditioning.mantras" # mantra submissions (mantra_service writes; learner+report read)
SAFEWORD = "conditioning.safeword" # brake pulls (web writes; learner reads -> readiness damping)
DRAINED = "conditioning.drained" # credits bled to the bulls (casino writes; casino+report read)
SPINS = "conditioning.spins" # slot spins (casino writes; casino+report read)
LOSS_STREAK = "conditioning.loss_streak" # consecutive net-losing pulls (casino-internal)
NEAR_MISS = "conditioning.near_miss" # near-miss teases shown (casino-internal)

# --- the wasted-load counter — the bittersweet ledger ---
BREEDING = "breeding.count" # the bull's loads that breed her: the live holder bumps it on a
# granted climax; BreedingLog reads it for the
# tally vs his orgasm.count (every one of HIS = wasted, OrgasmLog owns)

# --- the earn-a-peek currency — CensorGame writes, learner reads ---
PEEK_CREDITS = "peek.credits" # uncensor-credits held now (earned by performing + bought via PPV,
# spent on a reveal); a live balance, not a monotonic signal
PEEKS_EARNED = "peek.earned" # performed-to-earn peeks (task/edge/mantra obeyed); learner reads
PEEKS_PAID = "peek.paid" # PPV peeks bought with credits (findom unlock); learner reads

# --- DEAD: written, no reader yet (wire-or-delete = U7) ---
MANTRA_PAIRED = "conditioning.mantra_paired" # web writes when the climax pairing fired
TRIGGER = "conditioning.trigger" # trigger_service writes (strengthen the pairing)
TASKS_ASSIGNED = "conditioning.tasks_assigned" # tasks.py
TASKS_DONE = "conditioning.tasks_done"
TASKS_SKIPPED = "conditioning.tasks_skipped"

# --- FORWARD-DECLARED: biofeedback — no writer yet; the post-session
# mining pass lands with the capture layer (Phase 1+). Reserved here so the namespace is owned in
# ONE place from the start (the literal-duplication bug this module exists to prevent). NB: the
# continuous values (arousal index, climax intensity) live on the SessionRecord's beats/event_data,
# NOT in this flat counter store — these are the COUNT-shaped biofeedback signals only. ---
BIO_PREFIX = "biofeedback."
BIO_CLIMAX = "biofeedback.climax" # detected orgasms (a hard-climax win counter; learner reads)
BIO_OVERSHOOT = "biofeedback.overshoot" # came-when-denial-was-intended — the dual learn-miss + safety
# over-shoot signal that pulls the readiness/backoff gate DOWN

# --- parameterized signal keys: builders keep the writer + reader in lockstep ---
WIN_MODE_PREFIX = "win:mode:" # the learner prefix-scans this; build via win_mode()


def rating(value: str) -> str:
    """A thumbs-rating bucket, e.g. ``rating:up`` (web writes)."""
    return f"rating:{value}"


def rating_persona(persona: str, value: str) -> str:
    """A per-persona thumbs rating, e.g. ``rating:persona:guide:up`` (web writes; learner reads)."""
    return f"rating:persona:{persona}:{value}"


def win_mode(mode: str) -> str:
    """A mode that led to release, e.g. ``win:mode:edging`` (web writes; learner prefix-scans)."""
    return f"{WIN_MODE_PREFIX}{mode}"


def win_persona(persona: str) -> str:
    """A persona that led to release, e.g. ``win:persona:bull`` (web writes; learner reads)."""
    return f"win:persona:{persona}"


def heat_moment(moment_id: int | str) -> str:
    """Per-clip edge/heat signal, e.g. ``heat:moment:42`` (+1 per edge, +3 per thumbs-up). Read by
    RetrievalService._score (B7) to bias content selection toward what he actually edges on."""
    return f"heat:moment:{moment_id}"
