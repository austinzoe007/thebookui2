"""Toy control via Buttplug/Intiface — the hardware SEAM.

Two controllers behind the `ToyController` port:
  * **NullToyController** — the dormant default: `available()` is False, every op a safe no-op. The
    whole app runs deviceless through this; nothing breaks when no toy is wired.
  * **IntifaceToyController** — talks to a local **Intiface** server via `buttplug-py`. USE: a quick
    **milking** mode (drive the stroker/vibe to climax — speed is fine, no edge-control needed) + a
    USB mode. **NOT fine edging** (the app can't tell he's close without arousal sensing — deferred).

⚠ The device path is UNTESTED against real hardware: it self-reports `available() is False` whenever
`buttplug` isn't importable or a server isn't reachable, and EVERY method is wrapped so a missing
lib / server / device can only return False — never crash. Wire a real device + Intiface to exercise
it; the seam + the deviceless no-op path are what the tests cover.
"""
from __future__ import annotations

import logging

log = logging.getLogger(__name__)

_DEFAULT_HOST = "ws://127.0.0.1:12345" # the local Intiface Central websocket


class NullToyController:
    """No device wired — the safe default. Reports unavailable; all ops no-op."""

    def available(self) -> bool:
        return False

    def connect(self) -> bool:
        return False

    def milk(self, intensity: float = 1.0) -> bool:
        return False

    def vibrate(self, intensity: float) -> bool:
        return False

    def stop(self) -> bool:
        return False

    def disconnect(self) -> None:
        return None

    def status(self) -> dict:
        return {"available": False, "connected": False, "device": None, "backend": "none"}


class IntifaceToyController:
    """Buttplug/Intiface controller. Dormant (every op returns False) unless `buttplug` is installed
    AND a local Intiface server + device are connected. Real-hardware path is UNTESTED."""

    def __init__(self, host: str = _DEFAULT_HOST) -> None:
        self._host = host
        self._client = None
        self._device = None

    @staticmethod
    def _buttplug():
        try:
            import buttplug # noqa: F401 (only present once the user installs it for real hardware)
            return buttplug
        except ImportError:
            return None

    def available(self) -> bool:
        return self._buttplug() is not None

    def connect(self) -> bool:
        """Best-effort connect to a local Intiface server + scan for a device. Guarded: any failure
        (no lib / no server / no device) returns False without raising — the app stays deviceless."""
        if not self.available():
            log.debug("toy: buttplug not installed — controller dormant")
            return False
        try: # untested path — needs real Intiface + device
            import asyncio

            from buttplug import Client, WebsocketConnector

            async def _go() -> bool:
                client = Client("Stud Book")
                await client.connect(WebsocketConnector(self._host))
                await client.start_scanning()
                await asyncio.sleep(2)
                await client.stop_scanning()
                if not client.devices:
                    return False
                self._client = client
                self._device = next(iter(client.devices.values()))
                return True

            return asyncio.run(_go())
        except Exception: # noqa: BLE001 — a missing server/device must never crash the app
            log.warning("toy: connect failed (no Intiface server/device?) — staying dormant",
                        exc_info=True)
            return False

    def milk(self, intensity: float = 1.0) -> bool:
        """Quick-milking: drive the device to climax. Speed is fine here (no edge control)."""
        return self._drive(max(0.0, min(1.0, intensity)))

    def vibrate(self, intensity: float) -> bool:
        return self._drive(max(0.0, min(1.0, intensity)))

    def _drive(self, level: float) -> bool:
        if self._device is None:
            return False
        try: # untested path
            import asyncio
            actuators = list(getattr(self._device, "actuators", []))
            if not actuators:
                return False
            asyncio.run(actuators[0].command(level))
            return True
        except Exception: # noqa: BLE001
            log.warning("toy: drive failed", exc_info=True)
            return False

    def stop(self) -> bool:
        return self._drive(0.0)

    def disconnect(self) -> None:
        self._client = self._device = None

    def status(self) -> dict:
        return {"available": self.available(), "connected": self._device is not None,
                "device": getattr(self._device, "name", None), "backend": "intiface"}
