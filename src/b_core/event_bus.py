"""A minimal thread-safe synchronous event bus.

Decouples producers (camera edge events, nut button) from consumers (session engine,
Climax Swap, reveal scheduler). Per-profile: swapped on profile switch.
Deliberately tiny; we add async/queued delivery only if a real need appears.
"""
from __future__ import annotations

import logging
import threading
from collections import defaultdict
from collections.abc import Callable
from typing import Any

log = logging.getLogger(__name__)

Handler = Callable[[Any], None]


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[Handler]] = defaultdict(list)
        self._lock = threading.RLock()

    def subscribe(self, topic: str, handler: Handler) -> Callable[[], None]:
        """Register a handler; returns an unsubscribe callable."""
        with self._lock:
            self._subscribers[topic].append(handler)

        def _unsub() -> None:
            with self._lock:
                handlers = self._subscribers.get(topic)
                if handlers and handler in handlers:
                    handlers.remove(handler)

        return _unsub

    def publish(self, topic: str, payload: Any = None) -> None:
        """Synchronously deliver to every subscriber. One bad handler can't sink the rest."""
        with self._lock:
            handlers = list(self._subscribers.get(topic, ()))
        for handler in handlers:
            try:
                handler(payload)
            except Exception: # noqa: BLE001 — a subscriber must not break the bus
                log.exception("event handler failed for %r", topic)
