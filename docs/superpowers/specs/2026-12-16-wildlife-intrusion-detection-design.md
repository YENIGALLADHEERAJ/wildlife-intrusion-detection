# Wildlife Intrusion Detection: Design

Date: 2026-12-16. Status: approved.

## Intent
Watch for wild animals near farms or homes and raise an alert, using pretrained
models only. Confirmed: a course project needing a working, explainable demo on CPU.

## Goals
- Read a video file or a webcam (single images too, for testing).
- Alert when a listed wild animal is present, naming it when possible.
- Keep a saved snapshot and a log entry for every alert.
- Run on a Windows PC without an NVIDIA GPU.

## Non-goals
- Training or fine-tuning any model.
- Phone or SMS messages (may come later).
- Several cameras at once, or unattended 24/7 running.

## Anti-goals
- Alerting on people, pets or livestock.
- A stream of repeated alerts for one animal.
- Showing results that were not measured.

## Constraints
- CPU only. PyTorch is installed; Python is 3.13.9.
- Whether SpeciesNet installs on Python 3.13 is unconfirmed; check first.

## Approaches
| Option | Trade-off |
|---|---|
| COCO YOLO | Fast and simple; of wild animals mainly knows elephant, bear, zebra, giraffe |
| **MegaDetector + SpeciesNet (chosen)** | Made for wildlife cameras, about 2,000 species; slower on CPU, may be weaker on other footage |
| YOLO-World (text prompts) | Flexible and fairly light; likely weaker at telling similar animals apart |

Chosen because the animals that matter are missing from COCO.

## Design
1. **Input:** video file or webcam.
2. **Detect:** check about one frame per second for animal, person or vehicle.
3. **Identify:** run species naming only when an animal is found.
4. **Decide:** watch list is elephant, wild boar, monkey, deer, bear, leopard,
   tiger. Editable in a settings file. People, pets and livestock are ignored.
5. **Confirm:** require the animal in several checked frames; do not repeat the
   same alert for 60 seconds. An animal whose species is unclear raises an
   "unidentified animal" alert.
6. **Alert:** on-screen warning, siren sound, saved snapshot, log entry.

## Testing
About 30 photos and clips, including night shots and scenes with no wild animal.
Report correct alerts, misses and false alarms as counted.

## Left to the builder
File layout, confirmation thresholds, settings format, window appearance, and how
species labels map to watch-list names.

## Open point
The watch list was proposed, not confirmed for a particular area.
