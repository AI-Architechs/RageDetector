from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, field_validator


APP_SUPPORT_DIR = Path.home() / "Library" / "Application Support" / "RageQuitDetector"
CONFIG_PATH = APP_SUPPORT_DIR / "config.json"
LOGGER = logging.getLogger(__name__)

Sensitivity = Literal["low", "med", "high"]
LockMode = Literal["off", "on"]  # on = lock screen for both test trigger and rage


def _is_safe_sound_filename(value: str) -> bool:
    """Only allow a single path component (no path traversal)."""
    return "/" not in value and "\\" not in value and ".." not in value and len(value) > 0


class AppConfig(BaseModel):
    enabled: bool = True
    sensitivity: Sensitivity = "med"
    lock_mode: LockMode = "off"
    play_sound_on_rage: bool = False
    sound_file: str = "calm_music.mp3"

    @field_validator("sound_file")
    @classmethod
    def sound_file_safe(cls, v: str) -> str:
        if not _is_safe_sound_filename(v):
            return "calm_music.mp3"
        return v


class ConfigManager:
    def __init__(self, path: Path = CONFIG_PATH) -> None:
        self.path = path

    def load(self) -> AppConfig:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            config = AppConfig()
            self.save(config)
            return config

        try:
            data = json.loads(self.path.read_text())
            return AppConfig(**data)
        except Exception as exc:
            LOGGER.warning("config_load_failed path=%s error=%s", self.path, exc)
            config = AppConfig()
            self.save(config)
            return config

    def save(self, config: AppConfig) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(config.model_dump(), indent=2))
