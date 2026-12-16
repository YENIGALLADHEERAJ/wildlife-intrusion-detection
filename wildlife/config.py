"""Settings, with defaults that settings.json can override."""

import json
import re
from dataclasses import dataclass, field, fields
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
    """Read settings, raising ValueError with a plain message if they are wrong."""
    path = Path(path)
    if not path.exists():
        return Settings()
    try:
        values = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        raise ValueError(f"{path.name} is not valid JSON: {error}") from error
    if not isinstance(values, dict):
        raise ValueError(f"{path.name} must contain an object of settings")

    unknown = set(values) - {item.name for item in fields(Settings)}
    if unknown:
        raise ValueError(f"Unknown setting: {', '.join(sorted(unknown))}")

    settings = Settings(**values)
    _check(settings)
    return settings


def _check(settings: Settings) -> None:
    for name in ("sample_seconds", "cooldown_seconds", "min_detection", "min_unidentified"):
        value = getattr(settings, name)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} must be a number")
    for name in ("window", "needed"):
        if type(getattr(settings, name)) is not int:
            raise ValueError(f"{name} must be a whole number")

    if not settings.sample_seconds > 0:
        raise ValueError("sample_seconds must be more than 0")
    if not settings.cooldown_seconds >= 0:
        raise ValueError("cooldown_seconds cannot be negative")
    if not 1 <= settings.needed <= settings.window:
        raise ValueError("needed must be at least 1 and no more than window")
    for name in ("min_detection", "min_unidentified"):
        if not 0 <= getattr(settings, name) <= 1:
            raise ValueError(f"{name} must be between 0 and 1")

    names = settings.watch_list
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        raise ValueError("watch_list must be a list of animal names")
    settings.watch_list = [name.strip().lower() for name in names]
    unsupported = set(settings.watch_list) - set(DEFAULT_WATCH_LIST)
    if unsupported:
        raise ValueError(f"watch_list has unsupported names: {', '.join(sorted(unsupported))}")

    if not isinstance(settings.country, str) or not re.fullmatch(
        r"([A-Za-z]{3})?", settings.country
    ):
        raise ValueError("country must be a three-letter code such as IND, or empty")
    settings.country = settings.country.upper()
