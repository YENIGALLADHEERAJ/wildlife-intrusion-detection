# Wildlife Intrusion Detection

Watches a webcam, video or image and raises an alert when a listed wild animal
appears near a farm or home. It uses the pretrained SpeciesNet model (which
includes MegaDetector). No model is trained here.

Website: https://yenigalladheeraj.github.io/wildlife-intrusion-detection/
(replays real model output). It is served from the `gh-pages` branch. To update
it, run `python export_site.py` and `python export_cutouts.py`, then commit in the `site` folder and push it to
that branch.

The website (Wildfence) also takes an uploaded photo or a video of up to 30
seconds. It sends the file to a Hugging Face app,
https://huggingface.co/spaces/YDHEERAJ/wildfence, whose code is in `hf_space/`
and which runs with a copy of the `wildlife` package. Free use is limited each day.

## Setup (Windows, CPU is enough)

```
conda create -n wildlife python=3.12 -y
conda activate wildlife
pip install -r requirements.txt
```

The model downloads automatically on the first run. Run all commands from this
folder.

## Demo

```
python -m wildlife.app samples\bear_01.jpg
python -m wildlife.app samples\boar_video_01.webm
python -m wildlife.app 0
```

The last line uses the webcam; press q to quit.

The `samples` photos and clips are not stored in Git. `samples/SOURCES.md` says
where each one comes from.

An alert shows a red warning, sounds a siren, saves a snapshot in `alerts\` and
adds a row to `alerts\alerts.csv`. Add `--no-sound` or `--no-window` to turn
those off.

## How it works

1. About one frame per second is checked.
2. MegaDetector boxes animals; SpeciesNet names the species.
3. Names on the watch list raise an alert. People do not, and neither do pets and
   livestock that the model recognises as such.
4. In video, the animal must appear in 2 of the last 3 checked frames. The same
   alert is not repeated for 60 seconds. A single image alerts at once.
5. If an animal is found but its species is unclear, the alert says
   "unidentified animal".

## Settings

Edit `settings.json`. A wrong value stops the program with a message.

| Name | Meaning | Default |
|---|---|---|
| `watch_list` | Animals to alert on, from the seven supported names | all seven |
| `sample_seconds` | Time between checked frames | 1.0 |
| `window`, `needed` | Confirmation: `needed` of the last `window` frames | 3, 2 |
| `cooldown_seconds` | Quiet time before the same alert repeats | 60 |
| `min_detection` | Lowest detector confidence for a named animal | 0.2 |
| `min_unidentified` | Lowest detector confidence for "unidentified animal" | 0.5 |
| `country` | Three-letter code such as `IND` to filter unlikely species | empty |

Removing a name from `watch_list` works. Adding a new animal also needs a rule
in `wildlife/labels.py`.

## Results

Measured with `python evaluate.py` on 40 files from Wikimedia Commons (37 photos,
3 video clips), with default settings.

| Outcome | Count |
|---|---|
| Listed animal named correctly | 18 of 23 |
| Listed animal alerted only as "unidentified animal" | 3 of 23 |
| Listed animal missed | 2 of 23 |
| No listed animal, stayed quiet | 15 of 17 |
| No listed animal, false alarm | 2 of 17 |

- Missed: two daytime leopard photos (`leopard_01.jpg`, `leopard_03.jpg`; in the
  second the leopard is tiny and hidden among rocks).
- False alarms: one night photo of a small unlisted animal, and one rice field
  photo.

This is a small set chosen for a demo, not a benchmark. It does not show how the
system would perform on a particular farm.

## Limits

- About 1.8 seconds per checked frame on this CPU, so video runs slower than
  real time and a live camera is checked about every 2 seconds. A live alert
  needs two such checks.
- An animal that crosses the view in under about 2 seconds can be missed.
- Only two night photos of a listed animal (leopard) were tested.
- The webcam mode has not been tried on a real camera: none was available.
- Any animal the model cannot name well enough raises "unidentified animal". That
  includes unlisted wild animals, and sometimes a cat, dog, cow or goat,
  especially at night.
- An animal that is unclear at first can raise "unidentified animal" and then a
  second alert once it is named.

## Tests

```
python -m pytest
```
