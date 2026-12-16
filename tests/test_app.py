import threading
import time

import cv2
import numpy as np
import pytest

from wildlife import app
from wildlife.app import LatestFrame, main, sample_camera, sample_video
from wildlife.model import Finding


class FakeCapture:
    def __init__(self, n, fps):
        self.i, self.n, self.fps = 0, n, fps

    def get(self, _):
        return self.fps

    def read(self):
        if self.i >= self.n:
            return False, None
        self.i += 1
        return True, self.i


class FakeModel:
    """Stands in for the slow real model: reports a tiger in every frame."""

    def __init__(self, settings):
        pass

    def analyze(self, frame):
        return [Finding("tiger", (0.1, 0.1, 0.5, 0.5), 0.9)]


def test_samples_once_a_second():
    assert [t for t, _ in sample_video(FakeCapture(100, 25), 1.0)] == [0, 1, 2, 3]


def test_zero_fps_assumes_25():
    assert len(list(sample_video(FakeCapture(100, 0), 1.0))) == 4


class WrongFpsCapture(FakeCapture):
    """Some webm files claim 1000 fps but carry correct frame timestamps."""

    def get(self, prop):
        if prop == cv2.CAP_PROP_POS_MSEC:
            return (self.i - 1) * 40.0
        return 1000


def test_wrong_fps_uses_frame_timestamps():
    samples = sample_video(WrongFpsCapture(100, 1000), 1.0)
    assert [t for t, _ in samples] == [0, 1, 2, 3]


def test_latest_frame_drops_backlog():
    live = LatestFrame(FakeCapture(1000, 30))
    time.sleep(0.2)
    assert live.read() == 1000
    assert live.ended
    live.stop()


@pytest.mark.parametrize("source", ["no_such_file.mp4", "no_such_file.jpg"])
def test_missing_file(source, capsys):
    assert main([source, "--no-window"]) == 1
    assert "Cannot open" in capsys.readouterr().out


def logged(out):
    return (out / "alerts.csv").read_text(encoding="utf-8").splitlines()[1:]


def test_single_image_alerts_at_once(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "WildlifeModel", FakeModel)
    image = tmp_path / "एक photo.jpg"
    image.write_bytes(cv2.imencode(".jpg", np.zeros((40, 60, 3), np.uint8))[1].tobytes())
    out = tmp_path / "out"
    assert main([str(image), "--out", str(out), "--no-window", "--no-sound"]) == 0
    assert len(logged(out)) == 1


def test_video_alerts_once_after_confirming(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "WildlifeModel", FakeModel)
    video = tmp_path / "clip.avi"
    writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 10, (60, 40))
    for _ in range(50):
        writer.write(np.zeros((40, 60, 3), np.uint8))
    writer.release()
    out = tmp_path / "out"
    assert main([str(video), "--out", str(out), "--no-window", "--no-sound"]) == 0
    assert len(logged(out)) == 1


class StallingCapture:
    """Delivers one frame, then blocks, like an unplugged USB camera."""

    def __init__(self):
        self.reads, self.reading, self.released_during_read = 0, False, False
        self.released = False
        self.unblock = threading.Event()

    def read(self):
        self.reads += 1
        if self.reads == 1:
            return True, 1
        self.reading = True
        self.unblock.wait(5)
        self.reading = False
        return False, None

    def release(self):
        self.released_during_read = self.reading
        self.released = True


def test_frozen_camera_gives_each_frame_once_then_stops(capsys):
    capture = StallingCapture()
    frames = [frame for _, frame in sample_camera(capture, 0.05, stale_seconds=0.3)]
    assert frames == [1]
    assert "stopped sending frames" in capsys.readouterr().out
    capture.unblock.set()


def test_camera_is_not_released_while_being_read():
    capture = StallingCapture()
    live = LatestFrame(capture)
    time.sleep(0.1)
    live.stop(timeout=0.1)
    assert not capture.released
    capture.unblock.set()
    time.sleep(0.2)
    assert capture.released and not capture.released_during_read


def test_bad_settings_exit_cleanly(tmp_path, monkeypatch, capsys):
    (tmp_path / "settings.json").write_text('{"sample_seconds": 0}', encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert main(["clip.mp4", "--no-window"]) == 1
    assert "sample_seconds" in capsys.readouterr().out


class TwoFindingModel(FakeModel):
    def analyze(self, frame):
        box = (0.1, 0.1, 0.5, 0.5)
        return [Finding("elephant", box, 0.9), Finding("unidentified animal", box, 0.6)]


def test_single_image_does_not_add_unidentified_to_a_named_alert(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "WildlifeModel", TwoFindingModel)
    image = tmp_path / "a.png"
    image.write_bytes(cv2.imencode(".png", np.zeros((40, 60, 3), np.uint8))[1].tobytes())
    out = tmp_path / "out"
    assert main([str(image), "--out", str(out), "--no-window", "--no-sound"]) == 0
    assert [line.split(",")[1] for line in logged(out)] == ["elephant"]
