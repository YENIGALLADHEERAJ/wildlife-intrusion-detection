import time

import cv2
import numpy as np
import pytest

from wildlife import app
from wildlife.app import LatestFrame, main, sample_video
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
