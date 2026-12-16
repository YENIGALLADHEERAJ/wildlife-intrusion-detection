"""Watch a webcam, video or image: python -m wildlife.app SOURCE"""

import argparse
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import cv2
import numpy as np

from wildlife.alerts import draw, raise_alert
from wildlife.config import load_settings
from wildlife.labels import UNIDENTIFIED
from wildlife.model import WildlifeModel
from wildlife.rules import AlertGate

IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
BANNER_SECONDS = 5
STALE_SECONDS = 5  # a live camera silent this long has stopped
WINDOW = "Wildlife watch (press q to quit)"


def sample_video(capture, sample_seconds: float) -> Iterator[tuple[float, np.ndarray]]:
    """Yield (video time, frame) once every sample_seconds of video."""
    fps = capture.get(cv2.CAP_PROP_FPS)
    if not 1 <= fps <= 240:
        fps = 25
    now, next_at, last_ms = None, 0.0, 0.0
    while True:
        ok, frame = capture.read()
        if not ok:
            return
        # The reported frame rate can be wrong, so prefer the frame's own
        # timestamp and count frames only when it does not move forward.
        ms = capture.get(cv2.CAP_PROP_POS_MSEC)
        if now is None:
            now = 0.0
        elif ms > last_ms:
            now = ms / 1000
        else:
            now += 1 / fps
        last_ms = ms
        if now >= next_at - 1e-6:
            yield round(now, 3), frame
            while next_at <= now + 1e-6:
                next_at += sample_seconds


class LatestFrame:
    """Read a live camera in the background, keeping only the newest frame.

    The reading thread releases the camera itself, because releasing it while
    another thread is inside read() can crash.
    """

    def __init__(self, capture):
        self.capture = capture
        self.ended = False
        self.count = 0
        self.arrived = time.monotonic()
        self._frame = None
        self._stopping = False
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        try:
            while not self._stopping:
                ok, frame = self.capture.read()
                if not ok:
                    break
                self._frame = frame
                self.arrived = time.monotonic()
                self.count += 1
        finally:
            self.ended = True
            release = getattr(self.capture, "release", None)
            if release:
                release()

    def read(self) -> np.ndarray | None:
        return self._frame

    def stop(self, timeout: float = 2):
        self._stopping = True
        self._thread.join(timeout=timeout)


def sample_camera(
    capture, sample_seconds: float, stale_seconds: float = STALE_SECONDS
) -> Iterator[tuple[float, np.ndarray]]:
    live = LatestFrame(capture)
    seen = 0
    try:
        while True:
            started = time.monotonic()
            if live.count == seen:
                # Nothing new: never analyse the same frame twice.
                if live.ended or started - live.arrived > stale_seconds:
                    break
                time.sleep(0.02)
                continue
            seen = live.count
            yield started, live.read()
            time.sleep(max(0.0, sample_seconds - (time.monotonic() - started)))
        print("The camera stopped sending frames.")
    finally:
        live.stop()


def read_image(path: Path) -> np.ndarray | None:
    # cv2.imread fails on non-English paths, so read the bytes ourselves.
    if not path.is_file():
        return None
    data = np.frombuffer(path.read_bytes(), np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None


def banner(frame: np.ndarray, names: list[str]) -> np.ndarray:
    cv2.rectangle(frame, (0, 0), (frame.shape[1], 40), (0, 0, 255), -1)
    cv2.putText(
        frame,
        "WARNING: " + ", ".join(names),
        (10, 28),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (255, 255, 255),
        2,
    )
    return frame


def open_source(source: str, sample_seconds: float):
    """Return (frames, is_single_image, capture), or None if it cannot open."""
    path = Path(source)
    if path.suffix.lower() in IMAGE_TYPES:
        image = read_image(path)
        return None if image is None else ([(0.0, image)], True, None)

    live = source.isdigit()
    capture = cv2.VideoCapture(int(source) if live else source)
    # A busy webcam can open and still deliver nothing.
    if not capture.isOpened() or (live and not capture.read()[0]):
        capture.release()
        return None
    sampler = sample_camera if live else sample_video
    return sampler(capture, sample_seconds), False, capture


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="0 for the webcam, or a video or image path")
    parser.add_argument("--out", default="alerts", help="folder for snapshots and log")
    parser.add_argument("--no-window", action="store_true")
    parser.add_argument("--no-sound", action="store_true")
    args = parser.parse_args(argv)

    try:
        settings = load_settings()
    except (ValueError, OSError) as error:
        print(f"Problem with settings.json: {error}")
        return 1
    opened = open_source(args.source, settings.sample_seconds)
    if opened is None:
        print(f"Cannot open {args.source!r}. Check the path, or that the camera is free.")
        return 1
    frames, single_image, capture = opened

    print("Loading the model...")
    model = WildlifeModel(settings)
    gate = AlertGate(settings)
    recent: dict[str, float] = {}
    checked, busy = 0, 0.0
    try:
        for now, frame in frames:
            started = time.monotonic()
            items = model.analyze(frame)
            busy += time.monotonic() - started
            checked += 1

            marked = draw(frame, items)
            names = {item.name for item in items}
            # One image has no later frames to confirm it.
            if single_image:
                alerts = sorted(names - {UNIDENTIFIED} or names)
            else:
                alerts = gate.update(names, now)
            for name in alerts:
                raise_alert(name, marked, Path(args.out), sound=not args.no_sound)
                recent[name] = now

            if not args.no_window:
                active = [n for n, t in recent.items() if now - t < BANNER_SECONDS]
                cv2.imshow(WINDOW, banner(marked, active) if active else marked)
                if cv2.waitKey(0 if single_image else 1) & 0xFF == ord("q"):
                    break
    except KeyboardInterrupt:
        pass
    finally:
        if args.source.isdigit():
            frames.close()  # the camera's reading thread releases it
        elif capture is not None:
            capture.release()
        if not args.no_window:
            cv2.destroyAllWindows()

    if checked:
        print(f"Checked {checked} frame(s), {busy / checked:.1f} s each.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
