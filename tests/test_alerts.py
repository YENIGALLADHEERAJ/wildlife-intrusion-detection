import numpy as np

from wildlife.alerts import draw, raise_alert
from wildlife.model import Finding


def blank():
    return np.zeros((40, 60, 3), np.uint8)


def test_snapshot_and_log(tmp_path):
    out = tmp_path / "खेत alerts (1)"
    path = raise_alert("tiger", blank(), out, sound=False)
    assert path.exists() and path.stat().st_size > 0
    raise_alert("deer", blank(), out, sound=False)
    lines = (out / "alerts.csv").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "time,animal,snapshot" and len(lines) == 3
    assert len(list(out.glob("*.jpg"))) == 2


def test_draw_marks_a_copy():
    frame = blank()
    marked = draw(frame, [Finding("tiger", (0.1, 0.1, 0.5, 0.5), 0.8)])
    assert marked.any() and not frame.any()
