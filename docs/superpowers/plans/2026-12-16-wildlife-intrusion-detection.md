# Wildlife Intrusion Detection Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Watch a video file, webcam or image and alert when a listed wild animal is present.

**Architecture:** Frames are sampled about once a second and given to pretrained SpeciesNet, which contains MegaDetector (boxes) and a species classifier. Plain Python rules turn its labels into watch-list names, confirm them across frames and raise alerts.

**Tech Stack:** Python 3.12 (conda env `wildlife`), `speciesnet` 5.0.6, `opencv-python`, `pytest`, `winsound`.

**Spec:** `docs/superpowers/specs/2026-12-16-wildlife-intrusion-detection-design.md`

## Global Constraints

- Pretrained models only; no training or fine-tuning.
- Windows, CPU only.
- Watch list: elephant, wild boar, monkey, deer, bear, leopard, tiger (editable in `settings.json`).
- People, pets and livestock never alert.
- The same alert is not repeated for 60 seconds.
- An animal whose species is unclear raises "unidentified animal".
- Every alert: on-screen warning, siren sound, saved snapshot, log entry.
- Report only measured results.
- Run all commands from the project root, inside `conda activate wildlife`.

**Change from the spec:** the separate `megadetector` package is not installed, because `speciesnet` includes the detector. SpeciesNet 5.0.6 declares Python `>=3.9,<3.15`; a 3.12 environment is used to avoid dependency trouble.

## Review Focus

1. Species flickers between "leopard" and unclear across frames: one alert, not two (Task 3).
2. Slow CPU on a webcam: the newest frame is processed, not a growing backlog (Task 5).
3. Missing file or busy webcam: a clear message and exit code 1, no traceback (Task 5).
4. Video reporting 0 frames per second: sampling still works (Task 5).
5. Folder path with spaces or non-English characters: snapshot is really written (Task 4).

## Files

| File | Responsibility |
|---|---|
| `wildlife/config.py`, `settings.json` | Settings |
| `wildlife/labels.py` | SpeciesNet label to watch-list name |
| `wildlife/rules.py` | Frame confirmation and cooldown |
| `wildlife/model.py` | Run SpeciesNet on one frame |
| `wildlife/alerts.py` | Draw, siren, snapshot, log |
| `wildlife/app.py` | Sources, main loop, command line |
| `evaluate.py`, `README.md` | Testing and demo |

---

### Task 1: Environment and model check

**Files:** Create `requirements.txt`, `.gitignore`, `wildlife/__init__.py`, `check_model.py`

**Interfaces:** Produces a working `wildlife` environment with downloaded model weights.

- [ ] **Step 1:** `conda create -n wildlife python=3.12 -y`, then `conda activate wildlife`.
- [ ] **Step 2:** Write `requirements.txt` with `speciesnet==5.0.6`, `opencv-python`, `pytest`; run `pip install -r requirements.txt`.
- [ ] **Step 3:** Write `check_model.py`: takes an image path, builds `SpeciesNet(DEFAULT_MODEL)` (both from `speciesnet`), calls `predict(filepaths=[path], run_mode="single_thread", progress_bars=False)`, prints the result as JSON and the seconds `predict` took.
- [ ] **Step 4:** Run it on one freely licensed animal photo saved in `samples/`. Expected: `predictions[0]["detections"]` holds an `animal` detection with `processed_classification`. Record the seconds. If the model download asks for a login, stop and ask the user.
- [ ] **Step 5:** `.gitignore`: `samples/`, `alerts/`, `__pycache__/`. Then `git init`, add the files by name and `docs/`, commit "set up environment and model check". No remote, no push.

### Task 2: Settings and label mapping

**Files:** Create `wildlife/config.py`, `wildlife/labels.py`, `settings.json`; Test `tests/test_labels.py`

**Interfaces:** Produces
- `Settings` dataclass: `watch_list: list[str]` (the seven names), `sample_seconds: float = 1.0`, `window: int = 3`, `needed: int = 2`, `cooldown_seconds: float = 60`, `min_detection: float = 0.2`, `min_unidentified: float = 0.5`, `country: str = ""`
- `load_settings(path: str | Path = "settings.json") -> Settings` (missing file gives defaults)
- `UNIDENTIFIED = "unidentified animal"`
- `watch_name(label: str, watch_list: list[str]) -> str | None`

A label is `uuid;class;order;family;genus;species;common name`; unknown ranks are empty.

- [ ] **Step 1: Write the failing test**

```python
import pytest
from wildlife.config import Settings
from wildlife.labels import watch_name, UNIDENTIFIED

@pytest.mark.parametrize("label,expected", [
    ("x;mammalia;proboscidea;elephantidae;elephas;maximus;asian elephant", "elephant"),
    ("x;mammalia;cetartiodactyla;suidae;sus;scrofa;wild boar", "wild boar"),
    ("x;mammalia;primates;cercopithecidae;macaca;mulatta;rhesus macaque", "monkey"),
    ("x;mammalia;cetartiodactyla;cervidae;;;deer family", "deer"),
    ("x;mammalia;carnivora;ursidae;;;bear family", "bear"),
    ("x;mammalia;carnivora;felidae;panthera;pardus;leopard", "leopard"),
    ("x;mammalia;carnivora;felidae;panthera;tigris;tiger", "tiger"),
    ("x;mammalia;carnivora;felidae;;;cat family", UNIDENTIFIED),
    ("x;mammalia;carnivora;felidae;panthera;;panthera species", UNIDENTIFIED),
    ("x;;;;;;animal", UNIDENTIFIED),
    ("x;mammalia;primates;hominidae;homo;sapiens;human", None),
    ("x;mammalia;carnivora;canidae;canis;familiaris;domestic dog", None),
    ("x;mammalia;cetartiodactyla;bovidae;bos;taurus;domestic cattle", None),
    ("x;mammalia;cetartiodactyla;suidae;sus;scrofa;domestic pig", None),
    ("x;aves;;;;;bird", None),
    ("x;;;;;;blank", None),
    ("x;;;;;;vehicle", None),
])
def test_watch_name(label, expected):
    assert watch_name(label, Settings().watch_list) == expected

def test_removed_animal_is_ignored():
    assert watch_name("x;mammalia;carnivora;felidae;panthera;tigris;tiger", ["elephant"]) is None
```

- [ ] **Step 2:** `pytest tests/test_labels.py -v`. Expected: FAIL, module not found.
- [ ] **Step 3:** Implement both modules and `settings.json` with the defaults. Order in `watch_name`: ignore human, vehicle, blank, names starting "domestic ", and non-mammal classes; then match taxonomy (elephantidae; sus scrofa; cercopithecidae and other non-hominid primates; cervidae; ursidae; panthera pardus; panthera tigris), returning the name only if listed; a matched but unlisted animal or any other identified species returns `None`; the rest return `UNIDENTIFIED`.
- [ ] **Step 4:** Run the test. Expected: PASS.
- [ ] **Step 5:** Commit the new files, "add settings and label mapping".

### Task 3: Confirmation and cooldown

**Files:** Create `wildlife/rules.py`; Test `tests/test_rules.py`

**Interfaces:** Consumes `Settings`, `UNIDENTIFIED`. Produces `AlertGate(settings)` with `update(names: set[str], now: float) -> list[str]` (names to alert now; `now` in seconds).

- [ ] **Step 1: Write the failing test**

```python
from wildlife.config import Settings
from wildlife.rules import AlertGate
from wildlife.labels import UNIDENTIFIED as U

def run(*frames):
    gate = AlertGate(Settings())
    return [gate.update(set(names), t) for t, names in frames]

def test_one_frame_is_not_enough():
    assert run((0, ["tiger"]), (1, []), (2, []), (3, ["tiger"])) == [[], [], [], []]

def test_two_of_three_alerts_once():
    assert run((0, ["tiger"]), (1, []), (2, ["tiger"]), (3, ["tiger"])) == [[], [], ["tiger"], []]

def test_repeats_after_cooldown():
    out = run((0, ["deer"]), (1, ["deer"]), (30, ["deer"]), (61, ["deer"]))
    assert out == [[], ["deer"], [], ["deer"]]

def test_flicker_gives_one_alert():
    out = run((0, [U]), (1, ["leopard"]), (2, [U]), (3, ["leopard"]), (4, [U]))
    assert sum(out, []) == ["leopard"]

def test_unclear_alone_alerts():
    assert run((0, [U]), (1, [U]))[-1] == [U]

def test_two_animals_both_alert():
    assert sorted(run((0, ["deer", "bear"]), (1, ["deer", "bear"]))[-1]) == ["bear", "deer"]
```

- [ ] **Step 2:** `pytest tests/test_rules.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement. A named animal confirms when it is in `needed` of the last `window` frames, counting unclear frames toward it. With no named animal in the window, `needed` unclear frames confirm `UNIDENTIFIED`, which is suppressed if any alert fired within the cooldown. Cooldown is per name.
- [ ] **Step 4:** Run the test. Expected: PASS.
- [ ] **Step 5:** Commit, "add alert rules".

### Task 4: Model wrapper and alerts

**Files:** Create `wildlife/model.py`, `wildlife/alerts.py`; Test `tests/test_model.py`, `tests/test_alerts.py`

**Interfaces:** Consumes `Settings`, `watch_name`. Produces
- `Finding` dataclass: `name: str`, `box: tuple[float, float, float, float]` (x, y, width, height as fractions), `score: float`
- `findings(prediction: dict, settings: Settings) -> list[Finding]`
- `WildlifeModel(settings)` with `analyze(frame: numpy.ndarray) -> list[Finding]` (BGR frame)
- `draw(frame, items: list[Finding]) -> numpy.ndarray` (returns a copy)
- `raise_alert(name: str, frame, out_dir: Path, sound: bool = True) -> Path` (returns snapshot path)

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_model.py
from wildlife.config import Settings
from wildlife.model import findings

TIGER = "x;mammalia;carnivora;felidae;panthera;tigris;tiger"

def det(label="animal", conf=0.9, cls=TIGER):
    d = {"label": label, "conf": conf, "bbox": [0.1, 0.1, 0.5, 0.5]}
    if cls:
        d["processed_classification"] = {"class": cls, "score": 0.8}
    return d

def names(*dets):
    return [f.name for f in findings({"detections": list(dets)}, Settings())]

def test_findings_filter():
    assert names(det()) == ["tiger"]
    assert names(det(label="human")) == []
    assert names(det(label="vehicle")) == []
    assert names(det(conf=0.1)) == []
    assert names(det(conf=0.6, cls=None)) == ["unidentified animal"]
    assert names(det(conf=0.3, cls=None)) == []
    assert findings({"failures": ["DETECTOR"]}, Settings()) == []
```

```python
# tests/test_alerts.py
import numpy as np
from wildlife.alerts import raise_alert

def test_snapshot_and_log(tmp_path):
    out = tmp_path / "खेत alerts (1)"
    frame = np.zeros((40, 60, 3), np.uint8)
    path = raise_alert("tiger", frame, out, sound=False)
    assert path.exists() and path.stat().st_size > 0
    raise_alert("deer", frame, out, sound=False)
    lines = (out / "alerts.csv").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "time,animal,snapshot" and len(lines) == 3
    assert len(list(out.glob("*.jpg"))) == 2
```

- [ ] **Step 2:** `pytest tests/test_model.py tests/test_alerts.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement `model.py`. `WildlifeModel` loads SpeciesNet once; `analyze` writes the frame to a temporary JPEG and calls `predict` as in Task 1, passing `country=settings.country or None`. Import `speciesnet` inside `WildlifeModel` so the tests stay fast.
- [ ] **Step 4:** Implement `alerts.py`. Write JPEGs with `cv2.imencode` plus `Path.write_bytes` (`cv2.imwrite` can fail silently on non-English paths). Filenames include microseconds and the animal. The siren alternates `winsound.Beep` 800 and 1200 Hz in a background thread. Also print the warning.
- [ ] **Step 5:** Run the tests. Expected: PASS.
- [ ] **Step 6:** Commit, "add model wrapper and alerts".

### Task 5: Sources and main program

**Files:** Create `wildlife/app.py`; Test `tests/test_app.py`

**Interfaces:** Consumes everything above. Produces
- `sample_video(capture, sample_seconds: float) -> Iterator[tuple[float, numpy.ndarray]]` (video time, frame)
- `LatestFrame(capture)` with `read() -> numpy.ndarray | None` and `stop()`; a thread keeps only the newest frame; property `ended: bool` turns true when the source stops, and the main loop then exits
- `main(argv: list[str] | None = None) -> int`
- Command: `python -m wildlife.app SOURCE [--out alerts] [--no-window] [--no-sound]`; `SOURCE` is `0` for the webcam, or a video or image path

- [ ] **Step 1: Write the failing test**

```python
import time
from wildlife.app import sample_video, LatestFrame, main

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

def test_samples_once_a_second():
    assert [t for t, _ in sample_video(FakeCapture(100, 25), 1.0)] == [0, 1, 2, 3]

def test_zero_fps_assumes_25():
    assert len(list(sample_video(FakeCapture(100, 0), 1.0))) == 4

def test_latest_frame_drops_backlog():
    live = LatestFrame(FakeCapture(1000, 30))
    time.sleep(0.2)
    assert live.read() == 1000
    live.stop()

def test_missing_file(capsys):
    assert main(["no_such_file.mp4", "--no-window"]) == 1
    assert "Cannot open" in capsys.readouterr().out
```

- [ ] **Step 2:** `pytest tests/test_app.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement. Open and check the source before loading the model. Loop: `analyze`, `AlertGate.update`, `draw`, `raise_alert` for each name returned, show the window with a red "WARNING" banner (q quits). Video uses video time; webcam uses `time.monotonic()`. A single image skips confirmation and alerts at once.
- [ ] **Step 4:** Run `pytest -v`. Expected: all PASS.
- [ ] **Step 5:** Run on the Task 1 photo, one video and the webcam (`0`). Expected: boxes and names shown; a listed animal creates a snapshot and a row in `alerts/alerts.csv`. Note the seconds per frame.
- [ ] **Step 6:** Commit, "add main program".

### Task 6: Evaluation and README

**Files:** Create `evaluate.py`, `samples/expected.csv`, `README.md`; Test `tests/test_evaluate.py`

**Interfaces:** Consumes `main` behaviour and `alerts.csv`. Produces `score(rows: list[tuple[str, set[str]]]) -> dict[str, int]`, each row `(expected name or "", alerted names)`, keys `correct`, `missed`, `false_alarm`, `quiet_ok`.

- [ ] **Step 1: Write the failing test**

```python
from evaluate import score

def test_score():
    rows = [("tiger", {"tiger"}), ("deer", set()), ("", set()),
            ("", {"bear"}), ("leopard", {"tiger"})]
    assert score(rows) == {"correct": 1, "missed": 2, "false_alarm": 2, "quiet_ok": 1}
```

- [ ] **Step 2:** `pytest tests/test_evaluate.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement `score` and a runner that reads `samples/expected.csv` (`file,expected`), runs `main` on each file with `--no-window --no-sound` and a fresh output folder, and prints a per-file table and the totals.
- [ ] **Step 4:** Run the test. Expected: PASS.
- [ ] **Step 5:** Collect about 30 freely licensed photos and clips: each watch-list animal, night shots, and at least 8 with no listed animal (people, dogs, cows, empty fields). Keep a source list in `samples/SOURCES.md`.
- [ ] **Step 6:** Run `python evaluate.py`. Put the counts as measured into `README.md`, with setup, demo commands, settings and limits (CPU speed, footage unlike wildlife cameras).
- [ ] **Step 7:** Commit the code, README and source list, "add evaluation and README".
