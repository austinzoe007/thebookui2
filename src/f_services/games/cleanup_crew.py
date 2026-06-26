"""CleanupCrew — the aftermath ritual.

The post-scene service loop: the bull's finished in her, and his job is the cleanup — "the part no
one else wants." A graded, escalating SEQUENCE of the existing cleanup/CEI tasks (TaskService
already holds them: cleanup, eat_his_load, your_own_mess, the CEI ladder), readiness-gated and run
easy → hard, then a WARM landing.

The smallest game in the library: a thin sequence wrapper over TaskService — the route/UI steps
through ``sequence()`` one task at a time and ``complete()``s each (which credits the learner).
fake-cum-default, no-pain-play, and consent are all encoded in the underlying tasks; the warm
``landing()`` keeps the comedown tender. The Homecoming layers a confession beat +
the used/marked visualizers on top — deferred.
"""
from __future__ import annotations

from src.f_services.conditioning.tasks import Task, TaskService

_AFTERMATH_CATEGORIES = ("cleanup", "cei") # the post-scene service cluster
_LANDING = "You did so good. Come here — let me clean you up and hold you."


class CleanupCrew:
    def __init__(self, tasks: TaskService) -> None:
        self._tasks = tasks

    def sequence(self, *, be_her: bool = False, chastity_on: bool = False) -> list[Task]:
        """The escalating post-scene service sequence — the readiness-gated cleanup/CEI tasks, run
        easy → hard (the aftermath ritual). Empty when none have unlocked at his readiness."""
        avail = self._tasks.available(be_her=be_her, chastity_on=chastity_on)
        return sorted((t for t in avail if t.category in _AFTERMATH_CATEGORIES),
                      key=lambda t: t.difficulty)

    def complete(self, task_id: str) -> dict:
        """Honor-complete one step — TaskService credits the learner (notes the category) + returns
        the done_line taunt for that step."""
        return self._tasks.complete(task_id)

    def landing(self) -> str:
        """The warm aftercare landing after the ritual — the love-core comedown."""
        return _LANDING
