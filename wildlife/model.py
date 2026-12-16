"""Run SpeciesNet on a frame and keep the animals worth alerting on."""

import tempfile
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from wildlife.config import Settings
from wildlife.labels import UNIDENTIFIED, watch_name


@dataclass
class Finding:
    name: str
    box: tuple[float, float, float, float]  # x, y, width, height as fractions
    score: float


def findings(prediction: dict, settings: Settings) -> list[Finding]:
    found = []
    for detection in prediction.get("detections") or []:
        confidence = detection["conf"]
        if detection["label"] != "animal" or confidence < settings.min_detection:
            continue

        species = detection.get("processed_classification")
        if species:
            name = watch_name(species["class"], settings.watch_list)
            score = species["score"]
        else:
            name, score = UNIDENTIFIED, confidence

        if name is None:
            continue
        if name == UNIDENTIFIED and confidence < settings.min_unidentified:
            continue
        found.append(Finding(name, tuple(detection["bbox"]), score))
    return found


class WildlifeModel:
    def __init__(self, settings: Settings):
        # Imported here because loading the model libraries takes a while.
        from speciesnet import DEFAULT_MODEL, SpeciesNet

        self.settings = settings
        self.model = SpeciesNet(DEFAULT_MODEL)

    def analyze(self, frame: np.ndarray) -> list[Finding]:
        """Find listed animals in a BGR frame."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "frame.jpg"
            path.write_bytes(cv2.imencode(".jpg", frame)[1].tobytes())
            result = self.model.predict(
                filepaths=[str(path)],
                country=self.settings.country or None,
                run_mode="single_thread",
                progress_bars=False,
            )
        return findings(result["predictions"][0], self.settings)
