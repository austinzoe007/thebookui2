"""ToyAutoDrive — drive the synced stroker for an active `drive_*` task (the G10 toy seam).

When a `drive_*` task is the active one, this engages the toy (milk / vibrate) per that task's
intent, through the existing ToyController port (`container.toy()`). Deviceless (NullToyController)
every op is a safe no-op — the task's honor-system instruction stands; nothing breaks deviceless.

NON-NEGOTIABLES: the BRAKE (`toy.stop()`) halts it instantly and is always available · NO overstim —
the wand/overstim tasks were deliberately cut, so vibrate intensities
stay moderate and 'milk' is the gentle 'machine finishes you' mode, never a punishing buzz · the
user ENGAGES it explicitly (no surprise device activation).

⚠ needs-hardware to exercise a real device; this is the software seam (the mapping + the calls),
tested against the Null/mock controller. The deeper edge-aware patterning waits on arousal sensing.
"""
from __future__ import annotations

import logging

log = logging.getLogger(__name__)

# Each drive_* task → how the stroker runs it: ("milk"|"vibrate", intensity 0..1). 'milk' = the
# finish-him mode; 'vibrate' = the moderate driven/pattern modes. No entry → not a drive task.
_DRIVE: dict[str, tuple[str, float]] = {
    "drive_milk_on_grant": ("milk", 1.0), # earned — set it to milking and let it finish you
    "drive_overdrive_milk": ("milk", 1.0), # milking, won't slow — hold out
    "drive_cruel_denial": ("vibrate", 0.25), # eases off near the edge — sit in it
    "drive_hands_off": ("vibrate", 0.50), # let it drive you
    "drive_his_pace_screen": ("vibrate", 0.55), # paced to his hips
    "drive_ride_whatever": ("vibrate", 0.60), # whatever pattern it picks
    "drive_locked_pattern": ("vibrate", 0.60), # looped to his rhythm
}


class ToyAutoDrive:
    """Maps an active drive_* task to a toy action and runs it through the ToyController port."""

    def __init__(self, toy) -> None:
        self._toy = toy

    @staticmethod
    def is_drive_task(task_id: str) -> bool:
        return task_id in _DRIVE

    def plan(self, task_id: str) -> dict | None:
        """The (mode, intensity) the stroker runs for this task, or None if not a drive task."""
        spec = _DRIVE.get(task_id)
        if spec is None:
            return None
        return {"mode": spec[0], "intensity": spec[1]}

    def drive(self, task_id: str) -> dict:
        """Engage the stroker for the active drive task. No-op (driven False) when it's not a drive
        task or no device is wired — the honor-system instruction carries it then."""
        plan = self.plan(task_id)
        if plan is None:
            return {"driven": False, "reason": "not-a-drive-task", "mode": None,
                    "available": self._toy.available()}
        if not self._toy.available():
            return {"driven": False, "reason": "no-device", "mode": plan["mode"],
                    "intensity": plan["intensity"], "available": False}
        ok = (self._toy.milk(plan["intensity"]) if plan["mode"] == "milk"
              else self._toy.vibrate(plan["intensity"]))
        log.info("auto-drive task=%s mode=%s intensity=%.2f -> %s", task_id, plan["mode"],
                 plan["intensity"], ok)
        return {"driven": bool(ok), "reason": "engaged" if ok else "device-refused",
                "mode": plan["mode"], "intensity": plan["intensity"], "available": True}

    def stop(self) -> dict:
        """The brake — stop the stroker at once. Always safe to call."""
        ok = self._toy.stop()
        return {"stopped": bool(ok), "available": self._toy.available()}
