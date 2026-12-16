"""Run every file in samples/expected.csv and count the results."""

import contextlib
import csv
import io
import tempfile
from pathlib import Path

from wildlife import app
from wildlife.config import load_settings
from wildlife.labels import UNIDENTIFIED

SAMPLES = Path(__file__).parent / "samples"


def score(rows: list[tuple[str, set[str]]]) -> dict[str, int]:
    """Count results for (expected name or "", names alerted) rows."""
    totals = dict.fromkeys(("correct", "unnamed", "missed", "false_alarm", "quiet_ok"), 0)
    for expected, alerted in rows:
        if not expected:
            totals["false_alarm" if alerted else "quiet_ok"] += 1
            continue
        if expected in alerted:
            totals["correct"] += 1
        elif UNIDENTIFIED in alerted:
            totals["unnamed"] += 1
        else:
            totals["missed"] += 1
        if alerted - {expected, UNIDENTIFIED}:
            totals["false_alarm"] += 1
    return totals


def alerted_names(path: Path, out: Path) -> set[str]:
    with contextlib.redirect_stdout(io.StringIO()):
        code = app.main([str(path), "--out", str(out), "--no-window", "--no-sound"])
    if code:
        raise SystemExit(f"Could not open {path}")
    log = out / "alerts.csv"
    if not log.exists():
        return set()
    with log.open(encoding="utf-8", newline="") as file:
        return {row["animal"] for row in csv.DictReader(file)}


def main() -> None:
    with (SAMPLES / "expected.csv").open(encoding="utf-8", newline="") as file:
        cases = list(csv.DictReader(file))

    # Load the model once and share it between files.
    model = app.WildlifeModel(load_settings())
    app.WildlifeModel = lambda settings: model

    rows = []
    print(f"{'file':<24}{'expected':<12}alerted")
    with tempfile.TemporaryDirectory() as folder:
        for case in cases:
            alerted = alerted_names(SAMPLES / case["file"], Path(folder) / case["file"])
            rows.append((case["expected"], alerted))
            shown = ", ".join(sorted(alerted)) or "-"
            print(f"{case['file']:<24}{case['expected'] or '-':<12}{shown}", flush=True)

    print()
    for name, count in score(rows).items():
        print(f"{name}: {count}")
    print(f"files: {len(rows)}")


if __name__ == "__main__":
    main()
