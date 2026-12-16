"""Decide when to alert: confirm across frames, then stay quiet for a while."""

from collections import deque

from wildlife.config import Settings
from wildlife.labels import UNIDENTIFIED


class AlertGate:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.frames: deque[set[str]] = deque(maxlen=settings.window)
        self.last_alert: dict[str, float] = {}

    def update(self, names: set[str], now: float) -> list[str]:
        """Record one checked frame and return the names to alert on now."""
        self.frames.append(set(names))
        named = set().union(*self.frames) - {UNIDENTIFIED}

        if named:
            # An unclear frame counts toward a named animal, so a flickering
            # species still confirms.
            confirmed = [
                name
                for name in sorted(named)
                if self._count({name, UNIDENTIFIED}) >= self.settings.needed
                and not self._recent(name, now)
            ]
        elif self._count({UNIDENTIFIED}) >= self.settings.needed and not any(
            self._recent(name, now) for name in self.last_alert
        ):
            confirmed = [UNIDENTIFIED]
        else:
            confirmed = []

        for name in confirmed:
            self.last_alert[name] = now
        return confirmed

    def _count(self, wanted: set[str]) -> int:
        return sum(1 for frame in self.frames if frame & wanted)

    def _recent(self, name: str, now: float) -> bool:
        last = self.last_alert.get(name)
        return last is not None and now - last < self.settings.cooldown_seconds
