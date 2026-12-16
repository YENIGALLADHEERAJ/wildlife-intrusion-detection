"""Analyse one uploaded photo or short video for the website."""

from pathlib import Path

import cv2

from wildlife.app import IMAGE_TYPES, read_image, sample_video
from wildlife.config import Settings
from wildlife.labels import UNIDENTIFIED
from wildlife.rules import AlertGate

VIDEO_TYPES = {".mp4", ".webm", ".mov", ".avi"}
MAX_SECONDS = 30
BOX_STEP = 0.5  # seconds between checked video frames


def analyze_file(path: str | Path, model, settings: Settings) -> dict:
    """Return boxes and warnings, raising ValueError with a message for the visitor."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in IMAGE_TYPES:
        return _photo(path, model)
    if suffix in VIDEO_TYPES:
        return _video(path, model, settings)
    raise ValueError("Cannot open this file. Use a JPG, PNG or WebP photo, or an MP4 or WebM video.")


def _boxes(items) -> list[dict]:
    return [
        {"name": i.name, "box": [round(v, 4) for v in i.box], "score": round(i.score, 2)}
        for i in items
    ]


def _photo(path: Path, model) -> dict:
    frame = read_image(path)
    if frame is None:
        raise ValueError("Cannot open this photo. Is the file damaged?")
    items = model.analyze(frame)
    names = {i.name for i in items}
    return {
        "type": "photo",
        "width": frame.shape[1],
        "height": frame.shape[0],
        "boxes": _boxes(items),
        "alerts": [{"t": 0, "name": n} for n in sorted(names - {UNIDENTIFIED} or names)],
    }


def _video(path: Path, model, settings: Settings) -> dict:
    capture = cv2.VideoCapture(str(path))
    gate = AlertGate(settings)
    timeline, alerts, next_check, size = [], [], 0.0, None
    try:
        for t, frame in sample_video(capture, BOX_STEP):
            if t > MAX_SECONDS:
                raise ValueError(f"Videos can be at most {MAX_SECONDS} seconds long.")
            size = (frame.shape[1], frame.shape[0])
            items = model.analyze(frame)
            timeline.append({"t": t, "boxes": _boxes(items)})
            # Warnings follow the program: one check a second, confirmed over three.
            if t + 1e-6 >= next_check:
                next_check += settings.sample_seconds
                alerts += [{"t": t, "name": n} for n in gate.update({i.name for i in items}, t)]
    finally:
        capture.release()
    if size is None:
        raise ValueError("Cannot open this video. Try an MP4 file.")
    return {
        "type": "video",
        "width": size[0],
        "height": size[1],
        "timeline": timeline,
        "alerts": alerts,
    }
