"""Shared domain dataclasses — the vocabulary every layer speaks.

Frozen by default (immutable value objects). Persistence is handled in c_data; these
carry no DB logic. See DESIGN.md (data model) and (the real roster).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class Provenance(StrEnum):
    """Where a fact came from — the input sources merged per bull.

    Ordered by trust: CONFIRMED (you answered the "what I'm unsure about" Q&A) is the
    highest authority and is never silently overwritten by an automated tagger.
    """

    FORM = "form" # Google-Form CSV
    VISION = "vision" # an automated content tagger
    AUTHORED = "authored" # the user briefing the Guide (also: media-less/pre-form bulls)
    CONFIRMED = "confirmed" # you answered/corrected it in the review UI — ground truth


class Dimension(StrEnum):
    """The canonical tag axes for the queryable clip library.

    This enum is the *known* vocabulary, NOT a hard constraint: tags persist the
    dimension as plain TEXT, so adding a brand-new thing to find is just
    ``Tag(dimension="lighting", value="dark")`` — zero schema change.
    """

    ACT = "act" # position / act: doggy, cowgirl, blowjob, missionary...
    BODY = "body" # body part in focus: cock, pussy, tits, ass, anus
    SUBJECT = "subject" # who is on screen: her, bull
    PRESENCE = "presence" # composition: her_solo, both, bull_solo (findable "her alone")
    PROMINENCE = "prominence" # how much of frame a subject fills (value=her/bull, score=frac)
    DEMEANOR = "demeanor" # submissive, dominant, eager, reluctant...
    AFFECTION = "affection" # tender <-> rough (how loving they are)
    AFFECT = "affect" # HER state, value=pleasure/arousal/pain/climax, score=level 0..1
    FRAMING = "framing" # closeup, wide, pov, angle
    CONTEXT = "context" # bedroom, hotel, outdoor...
    CUM = "cum" # cum event: creampie, facial, oral, on-body...
    FAVORITE = "favorite" # you starred this clip (value="yes", provenance=confirmed)
    PHASE = "phase" # 4-tier arc: talk/foreplay/sex/afterglow (on phase + position moments)
    BEAT = "beat" # 4-tier event beats: makeout/talks_about_you/dirty_talk/undress/...


class Axis(StrEnum):
    """League scoring axes."""

    SIZE = "size"
    STAMINA = "stamina"
    ENJOYMENT = "enjoyment"
    OVERALL = "overall"
    OTHER = "other"


@dataclass(frozen=True, slots=True)
class Bull:
    """The organizing unit. Profile + (separately) encounters + media hang off the id.

    A bull is first-class with ANY subset of data: clips-only,
    data-only / media-less, or both.
    """

    id: str # canonical slug
    display_name: str # human-facing name/handle
    is_self: bool = False # the husband ("you")
    is_media_less: bool = False # no clips by his rule (the unseeable apex)
    has_form_data: bool = False # False for pre-form bulls (clips but no form row)
    race: str | None = None
    notes: str | None = None
    # Authored ordering prior: the user's reverence rank seed that the
    # analyst respects until form/vision data refines it. Lower = higher on the board.
    rank_prior: int | None = None
    breeding_score: float | None = None # computed by the League analyst (d_learning)


@dataclass(frozen=True, slots=True)
class Orgasm:
    n: int | None # which orgasm (1, 2, ...) — None if unnumbered
    location: str # collapsed from the form's 13 "Where did he cum? [x]" columns
    raw: str = "" # original cell text, kept for audit


@dataclass(frozen=True, slots=True)
class Asset:
    """A non-destructive reference INTO a master.

    Never duplicates pixels — it's a master + an in/out range + edits, rendered on demand.
    crop = (x, y, w, h) zoom/crop box in master pixels; speed 1.0 = normal; loop = repeat
    count (Cock Hero holds). Seeded from a moment but free-standing once placed in a session.
    """

    media_id: int
    t_in: float
    t_out: float
    crop: tuple[int, int, int, int] | None = None
    speed: float = 1.0
    loop: int = 1
    label: str = ""
    moment_id: int | None = None


class CueKind(StrEnum):
    """A timed Cock Hero instruction.

    The real genre talks to the viewer — pace calls, edge/rest valleys, hand switches,
    round titles, the finish. We emit these as data so they can be BOTH burned as on-screen
    text and spoken by the Live Guide from one source of truth.
    """

    ROUND = "round" # section boundary title card ("Round 2")
    STROKE = "stroke" # baseline pace call ("stroke")
    FASTER = "faster" # the section drives harder than the last
    SLOWER = "slower" # the section eases off
    EDGE = "edge" # back off — don't cum (the low-energy valley)
    SWITCH = "switch" # switch hands
    REST = "rest" # a break
    CLIMAX = "climax" # the finish, in the final/peak section
    MANTRA = "mantra" # an openly-shown mantra to read/recite (the hypno-PMV layer, G5)


@dataclass(frozen=True, slots=True)
class Section:
    """One music section = one Cock Hero round.

    ``energy`` is mean loudness normalized 0..1 across the track — it (plus the rising arc)
    sets the round's cut pace and stroke intensity. ``index`` is the round number (0-based).
    """

    start: float
    end: float
    energy: float = 0.5
    index: int = 0

    @property
    def length(self) -> float:
        return max(0.0, self.end - self.start)


@dataclass(frozen=True, slots=True)
class MusicAnalysis:
    """The full structural read of a beat track.

    ``beats`` drive the on-screen stroke meter; ``downbeats`` are the phrase grid scenes cut
    on; ``sections`` are the rounds. Empty everywhere = a bad/missing track (never raises).
    """

    beats: tuple[float, ...] = ()
    downbeats: tuple[float, ...] = ()
    sections: tuple[Section, ...] = ()
    tempo: float = 0.0
    duration: float = 0.0


@dataclass(frozen=True, slots=True)
class Cue:
    """A timed instruction in a Cock Hero session — burned on-screen and/or spoken (EL5)."""

    t: float
    kind: str = CueKind.STROKE.value # a CueKind value, free TEXT for extensibility
    text: str = ""


@dataclass(frozen=True, slots=True)
class SessionFile:
    """An editable composition of assets — the .psd-style project.

    The canonical output of every builder (compilation / Cock Hero / Climax Swap). Persisted
    as portable JSON; the Guide authors it, you hand-edit it, the renderer turns it into mp4.
    """

    name: str
    kind: str = "compilation" # compilation | cockhero | climax_swap | ...
    assets: tuple[Asset, ...] = ()
    audio_path: str | None = None # music track to mux (Cock Hero)
    beats: tuple[float, ...] = () # Cock Hero stroke-meter grid (the overlay pulses on these)
    cues: tuple[Cue, ...] = () # Cock Hero timed instructions (meter text + spoken Guide)


@dataclass(frozen=True, slots=True)
class Score:
    id: int | None
    bull_id: str
    axis: Axis
    value: float
    provenance: Provenance


@dataclass(frozen=True, slots=True)
class Quote:
    id: int | None
    bull_id: str
    text: str
    encounter_id: int | None = None
    moment_id: int | None = None


@dataclass(frozen=True, slots=True)
class ReviewItem:
    """A "what I'm unsure about" question for a clip.

    Raised when an auto-tagger is not confident (e.g. CLIP can't tell doggy from cowgirl,
    or a low-confidence call on an untrusted label). You answer it once in the review UI;
    the answer becomes a CONFIRMED tag and the item resolves.
    """

    id: int | None
    moment_id: int
    dimension: str # which tag axis the question is about (e.g. "act")
    question: str # human prompt: "Doggy or cowgirl here?"
    options: tuple[str, ...] = () # candidate values to pick from
    suggested: str | None = None # the tagger's best (low-confidence) guess
    status: str = "open" # open | resolved | dismissed


@dataclass(frozen=True, slots=True)
class MemoryItem:
    """The Guide's persistent learning about YOU. Weight = how much it matters."""

    id: int | None
    key: str
    value: str
    weight: float = 1.0


@dataclass(frozen=True, slots=True)
class LeagueRow:
    """One standings row. Computed; not persisted."""

    rank: int
    bull: Bull
    breeding_score: float
    per_axis: dict[Axis, float] = field(default_factory=dict)


