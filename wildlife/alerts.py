"""What an alert does: boxes, siren, saved snapshot and log line."""

import csv
import threading
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from wildlife.model import Finding

try:
    import winsound
except ImportError:  # not Windows
    winsound = None

RED = (0, 0, 255)


def draw(frame: np.ndarray, items: list[Finding]) -> np.ndarray:
    """Return a copy of the frame with a labelled box around each animal."""
    marked = frame.copy()
    height, width = marked.shape[:2]
    for item in items:
        x, y, w, h = item.box
        start = (int(x * width), int(y * height))
        end = (int((x + w) * width), int((y + h) * height))
        cv2.rectangle(marked, start, end, RED, 2)
        cv2.putText(
            marked,
            f"{item.name} {item.score:.0%}",
            (start[0], max(start[1] - 6, 14)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            RED,
            2,
        )
    return marked


def siren() -> None:
    for _ in range(3):
        winsound.Beep(800, 300)
        winsound.Beep(1200, 300)


def raise_alert(name: str, frame: np.ndarray, out_dir: Path, sound: bool = True) -> Path:
    """Save a snapshot, log it, and warn. Return the snapshot path."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now()

    path = out_dir / f"{now:%Y%m%d_%H%M%S_%f}_{name.replace(' ', '_')}.jpg"
    # cv2.imwrite can fail silently on non-English paths, so encode then write.
    path.write_bytes(cv2.imencode(".jpg", frame)[1].tobytes())

    log = out_dir / "alerts.csv"
    new_log = not log.exists()
    try:
        with log.open("a", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            if new_log:
                writer.writerow(["time", "animal", "snapshot"])
            writer.writerow([now.isoformat(timespec="seconds"), name, path.name])
    except OSError as error:
        # Excel locks an open CSV. Keep watching rather than stop.
        print(f"Could not write to {log} (is it open in another program?): {error}")

    print(f"WARNING: {name} detected. Snapshot saved to {path}")
    if sound and winsound:
        threading.Thread(target=siren).start()
    return path
