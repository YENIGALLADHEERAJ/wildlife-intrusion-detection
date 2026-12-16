"""Settings, with defaults that settings.json can override."""

import json
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_WATCH_LIST = [
    "elephant",
    "wild boar",
    "monkey",
    "deer",
    "bear",
    "leopard",
    "tiger",
]


@dataclass
class Settings:
    watch_list: list[str] = field(default_factory=lambda: list(DEFAULT_WATCH_LIST))
    sample_seconds: float = 1.0
    window: int = 3
    needed: int = 2
    cooldown_seconds: float = 60
    min_detection: float = 0.2
    min_unidentified: float = 0.5
    country: str = ""


def load_settings(path: str | Path = "settings.json") -> Settings:
    path = Path(path)
    if not path.exists():
        return Settings()
    return Settings(**json.loads(path.read_text(encoding="utf-8-sig")))
