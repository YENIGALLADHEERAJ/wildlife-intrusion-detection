import cv2
import numpy as np
import pytest

from wildlife.config import Settings
from wildlife.model import Finding
from wildlife.web import analyze_file


class TigerModel:
    def analyze(self, frame):
        return [Finding("tiger", (0.1, 0.1, 0.5, 0.5), 0.9)]


def photo(tmp_path, name="a.jpg"):
    path = tmp_path / name
    path.write_bytes(cv2.imencode(".jpg", np.zeros((40, 60, 3), np.uint8))[1].tobytes())
    return path


def video(tmp_path, seconds):
    path = tmp_path / "clip.avi"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 10, (60, 40))
    for _ in range(int(seconds * 10)):
        writer.write(np.zeros((40, 60, 3), np.uint8))
    writer.release()
    return path


def test_photo_alerts_at_once(tmp_path):
    result = analyze_file(photo(tmp_path), TigerModel(), Settings())
    assert result["type"] == "photo" and (result["width"], result["height"]) == (60, 40)
    assert result["boxes"] == [{"name": "tiger", "box": [0.1, 0.1, 0.5, 0.5], "score": 0.9}]
    assert result["alerts"] == [{"t": 0, "name": "tiger"}]


def test_video_needs_two_checks_and_alerts_once(tmp_path):
    result = analyze_file(video(tmp_path, 4), TigerModel(), Settings())
    assert result["type"] == "video"
    assert [f["t"] for f in result["timeline"]] == [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5]
    assert result["alerts"] == [{"t": 1.0, "name": "tiger"}]


def test_long_video_is_refused(tmp_path):
    with pytest.raises(ValueError, match="30 seconds"):
        analyze_file(video(tmp_path, 32), TigerModel(), Settings())


@pytest.mark.parametrize("name", ["broken.jpg", "broken.mp4", "notes.txt"])
def test_unreadable_file_gives_a_clear_error(tmp_path, name):
    path = tmp_path / name
    path.write_text("not a picture")
    with pytest.raises(ValueError, match="open"):
        analyze_file(path, TigerModel(), Settings())
