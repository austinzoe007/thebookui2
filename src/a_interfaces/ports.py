"""Port Protocols — the local↔cloud seams.

Each port is a @runtime_checkable Protocol with a Local* impl now and a Remote* impl later.
Higher layers depend on these shapes, never on concrete classes.

This surface is deliberately MINIMAL: a generic synthetic-voice seam, a music beat analyzer (for
the rhythm games), and the user's own optional sex-toy controller.
"""
from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from src.a_interfaces.data_classes import MusicAnalysis


@runtime_checkable
class TtsClient(Protocol):
    """GENERIC synthetic-voice seam — the spoken guide / confession text, in an invented voice.

    ``voice_id`` selects a synthetic voice preset.
    Optional and absent by default in the clean repo (text-only until a generic TTS is wired);
    never raises.
    """

    def synthesize(self, *, text: str, voice_id: str, out_path: str) -> bool: ...


@runtime_checkable
class BeatAnalyzer(Protocol):
    """Tempo/onset/structure for the rhythm games (local librosa impl).

    ``beats`` is the bare meter grid; ``analyze`` is the full structural read (downbeats,
    energy-scored sections) the cut planner needs to hold scenes across phrases.
    """

    def beats(self, audio_path: str) -> Sequence[float]: ...

    def analyze(self, audio_path: str) -> MusicAnalysis: ...


@runtime_checkable
class ToyController(Protocol):
    """The USER'S OWN local sex-toy control via Buttplug/Intiface. A quick-milking mode + a steady
    vibe mode. Dormant + every op a safe no-op when no Intiface server / device is present."""

    def available(self) -> bool: ...

    def connect(self) -> bool: ...

    def milk(self, intensity: float = 1.0) -> bool: ... # drive the stroker/vibe

    def vibrate(self, intensity: float) -> bool: ... # 0..1 steady

    def stop(self) -> bool: ...

    def disconnect(self) -> None: ...

    def status(self) -> dict: ...
