"""Build the website's data and media from real model output: python export_site.py"""

import csv
import html
import json
import re
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

import cv2
import imageio_ffmpeg

from wildlife.app import read_image, sample_video
from wildlife.config import Settings
from wildlife.labels import UNIDENTIFIED
from wildlife.model import WildlifeModel
from wildlife.rules import AlertGate

ROOT = Path(__file__).parent
SAMPLES = ROOT / "samples"
SITE = ROOT / "site"

# file, title. Photos showing people are deliberately left out.
PHOTOS = [
    ("leopard_night_02.jpg", "Leopard on a night camera"),
    ("tiger_02.jpg", "Tiger behind a fence"),
    ("elephant_03.jpg", "Elephants seen from above"),
    ("wild_boar_03.jpg", "Wild boar on a path"),
    ("bear_01.jpg", "Brown bear"),
    ("monkey_02.jpg", "Young macaque"),
    ("deer_01.jpg", "Deer on a forest road"),
    ("leopard_01.jpg", "Leopard on a rock"),
    ("night_01.jpg", "Small night visitor"),
    ("none_dog_01.jpg", "Pet dog"),
    ("none_cow_02.jpg", "Cattle grazing"),
    ("none_field_02.jpg", "Rice seedlings"),
]
VIDEOS = [
    ("boar_video_01.webm", "Wild boar near houses at dusk"),
    ("deer_video_01.webm", "Deer crossing a snowy road"),
    ("none_video_01.webm", "A cow in a pasture"),
]
BOX_STEP = 0.25  # seconds between boxes in the replay


def boxes(items) -> list[dict]:
    return [
        {"name": i.name, "box": [round(v, 4) for v in i.box], "score": round(i.score, 2)}
        for i in items
    ]


def shrink(frame, width: int):
    height, current = frame.shape[:2]
    if current <= width:
        return frame
    size = (width, round(height * width / current / 2) * 2)
    return cv2.resize(frame, size, interpolation=cv2.INTER_AREA)


def save_jpg(frame, path: Path, width: int) -> None:
    data = cv2.imencode(".jpg", shrink(frame, width), [cv2.IMWRITE_JPEG_QUALITY, 80])[1]
    path.write_bytes(data.tobytes())


def encode(source: Path, target: Path) -> None:
    """Re-encode a clip as a small MP4 that every browser can play."""
    subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", "-i", str(source),
         "-an", "-vf", "fps=25,scale=960:-2", "-c:v", "libx264", "-crf", "30",
         "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target)],
        check=True,
    )


def photo(model, name: str, title: str) -> dict:
    frame = read_image(SAMPLES / name)
    items = model.analyze(frame)
    names = {i.name for i in items}
    stem = Path(name).stem
    save_jpg(frame, SITE / "media" / f"{stem}.jpg", 1400)
    save_jpg(frame, SITE / "media" / f"{stem}_thumb.jpg", 320)
    height, width = frame.shape[:2]
    return {
        "id": stem,
        "file": name,
        "type": "photo",
        "title": title,
        "src": f"media/{stem}.jpg",
        "thumb": f"media/{stem}_thumb.jpg",
        "ratio": round(width / height, 4),
        "boxes": boxes(items),
        "alerts": [{"t": 0, "name": n} for n in sorted(names - {UNIDENTIFIED} or names)],
    }


def video(model, name: str, title: str) -> dict:
    stem = Path(name).stem
    frames = list(sample_video(cv2.VideoCapture(str(SAMPLES / name)), 1 / 25))
    first = shrink(frames[0][1], 960)
    size = (first.shape[1], first.shape[0])
    encode(SAMPLES / name, SITE / "media" / f"{stem}.mp4")

    settings = Settings()
    gate = AlertGate(settings)
    timeline, alerts, next_box, next_check = [], [], 0.0, 0.0
    for t, frame in frames:
        if t + 1e-6 < next_box:
            continue
        next_box += BOX_STEP
        items = model.analyze(frame)
        timeline.append({"t": round(t, 2), "boxes": boxes(items)})
        # Alerts follow the program: one check a second, confirmed over three.
        if t + 1e-6 >= next_check:
            next_check += settings.sample_seconds
            for alert in gate.update({i.name for i in items}, t):
                alerts.append({"t": round(t, 2), "name": alert})
    poster = frames[len(frames) // 3][1]
    save_jpg(poster, SITE / "media" / f"{stem}_poster.jpg", 960)
    save_jpg(poster, SITE / "media" / f"{stem}_thumb.jpg", 320)
    return {
        "id": stem,
        "file": name,
        "type": "video",
        "title": title,
        "src": f"media/{stem}.mp4",
        "poster": f"media/{stem}_poster.jpg",
        "thumb": f"media/{stem}_thumb.jpg",
        "ratio": round(size[0] / size[1], 4),
        "timeline": timeline,
        "alerts": alerts,
    }


def sources() -> dict[str, tuple[str, str]]:
    """file -> (source page, licence), from samples/SOURCES.md."""
    found = {}
    for line in (SAMPLES / "SOURCES.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) == 3 and cells[1].startswith("http"):
            found[cells[0]] = (cells[1], cells[2])
    return found


def authors(pages: list[str]) -> dict[str, str]:
    """Ask Wikimedia Commons who made each file."""
    titles = [urllib.parse.unquote(p.split("/wiki/")[1]) for p in pages]
    query = urllib.parse.urlencode(
        {"action": "query", "format": "json", "prop": "imageinfo",
         "iiprop": "extmetadata|url", "titles": "|".join(titles)}
    )
    request = urllib.request.Request(
        f"https://commons.wikimedia.org/w/api.php?{query}",
        headers={"User-Agent": "wildlife-course-project/1.0"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        reply = json.load(response)
    found = {}
    for page in reply["query"]["pages"].values():
        info = page["imageinfo"][0]
        artist = info["extmetadata"].get("Artist", {}).get("value", "")
        artist = html.unescape(re.sub(r"<[^>]+>", "", artist)).strip()
        found[page["title"].replace(" ", "_")] = " ".join(artist.split()) or "see source page"
    return {p: found.get(t.replace(" ", "_"), "see source page") for p, t in zip(pages, titles)}


def main() -> None:
    (SITE / "media").mkdir(parents=True, exist_ok=True)
    model = WildlifeModel(Settings())
    items = [video(model, *entry) for entry in VIDEOS]
    print("videos done", flush=True)
    items += [photo(model, *entry) for entry in PHOTOS]

    used = sources()
    names = authors([used[i["file"]][0] for i in items])
    for item in items:
        page, licence = used[item.pop("file")]
        item["credit"] = {"author": names[page], "licence": licence, "page": page}

    with (SAMPLES / "expected.csv").open(encoding="utf-8", newline="") as file:
        total = len(list(csv.DictReader(file)))
    data = {"items": items, "tested": total}
    (SITE / "data.js").write_text(
        "window.DATA = " + json.dumps(data, ensure_ascii=False) + ";\n", encoding="utf-8"
    )
    for item in items:
        print(item["id"], [a["name"] for a in item["alerts"]], item["credit"]["author"].encode("ascii", "replace").decode()[:40])


if __name__ == "__main__":
    main()
