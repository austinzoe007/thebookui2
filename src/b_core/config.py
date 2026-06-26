"""App configuration.

A frozen dataclass of defaults, optionally overlaid by a JSON file at
<app_data_root>/config.json. Fail-closed on a malformed override (a typo in config
should surface, not silently fall back) — but a *missing* file is fine (use defaults).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path

from src.b_core import paths


@dataclass(frozen=True, slots=True)
class AppConfig:
    # --- LLM / VLM (Ollama, local) — for the talking companion / voice, optional ---
    ollama_host: str = "http://127.0.0.1:11434"
    llm_model: str = "dolphin3:8b"

    # --- VRAM orchestration ---
    vram_utilization_fraction: float = 0.90 # soft ceiling = total × this
    model_keep_alive_seconds: float = 300.0 # idle reaper / keep-warm window
    model_load_timeout_seconds: float = 300.0

    # --- League / standings scoring weights, tunable ---
    weight_size: float = 0.25
    weight_stamina: float = 0.20
    weight_enjoyment: float = 0.30
    weight_overall: float = 0.20
    weight_other: float = 0.05

    # --- Web UI ---
    web_host: str = "127.0.0.1"
    web_port: int = 5000


class ConfigManager:
    """Loads AppConfig from defaults + optional <app_data_root>/config.json overlay."""

    def __init__(self, config_path: Path | None = None) -> None:
        self._path = config_path or (paths.app_data_root() / "config.json")
        self._config = self._load()

    @property
    def config(self) -> AppConfig:
        return self._config

    def _load(self) -> AppConfig:
        if not self._path.exists():
            return AppConfig()
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as e:
            raise ValueError(f"malformed config at {self._path}: {e}") from e
        known = set(asdict(AppConfig()))
        unknown = set(raw) - known
        if unknown:
            raise ValueError(f"unknown config keys in {self._path}: {sorted(unknown)}")
        return replace(AppConfig(), **raw)
