"""Cut animals out of the sample photos for the website: python export_cutouts.py

Needs: pip install "rembg[cpu]"
"""

import json

import cv2
import numpy as np
from rembg import new_session, remove

from export_site import SAMPLES, SITE, authors, sources
from wildlife.app import read_image

TIGER_CUB = (
    "https://commons.wikimedia.org/wiki/File:08-2011_-_Panthera_tigris_tigris._Lanzarote_-_Spain_-_TP08.jpg",
    "CC BY-SA 3.0",
)
# photo, scientific name
ANIMALS = [
    ("bear_01", "Ursus arctos"),
    ("bear_03", "Ursus arctos"),
    ("elephant_01", "Elephas maximus"),
    ("wild_boar_01", "Sus scrofa"),
    ("wild_boar_03", "Sus scrofa"),
    ("monkey_02", "Macaca"),
    ("monkey_03", "Macaca"),
    ("deer_01", "Axis axis"),
    ("deer_03", "Axis axis"),
    ("leopard_01", "Panthera pardus"),
    ("leopard_night_02", "Panthera pardus"),
    ("tiger_cub", "Panthera tigris"),
    ("none_dog_02", "Canis familiaris"),
    # decoration only: these are not on the watch list
    ("decor_buffalo_1", "Syncerus caffer"),
    ("decor_giraffe_3", "Giraffa camelopardalis"),
    ("decor_kingfisher_1", "Alcedo atthis"),
    ("decor_lemur_2", "Lemur catta"),
    ("decor_rhino_2", "Ceratotherium simum"),
    ("decor_turtle_1", "Chelonia mydas"),
    ("decor_crocodile_2", "Crocodylus niloticus"),
]
ONE_ANIMAL = {"elephant_01"}  # keep only the largest shape


def cut(session, name: str) -> np.ndarray:
    photo = read_image(SAMPLES / f"{name}.jpg")
    result = remove(cv2.cvtColor(photo, cv2.COLOR_BGR2RGB), session=session, post_process_mask=True)
    alpha = result[:, :, 3]
    count, labels, stats, _ = cv2.connectedComponentsWithStats((alpha > 100).astype(np.uint8))
    areas = stats[1:, cv2.CC_STAT_AREA]
    floor = areas.max() if name in ONE_ANIMAL else 0.12 * areas.max()
    keep = [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] >= floor]
    alpha = np.where(np.isin(labels, keep), alpha, 0).astype(np.uint8)

    ys, xs = np.where(alpha > 100)
    out = cv2.cvtColor(photo, cv2.COLOR_BGR2BGRA)
    out[:, :, 3] = alpha
    out = out[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    scale = min(1, 640 / max(out.shape[:2]))
    return cv2.resize(out, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)


def main() -> None:
    (SITE / "cutouts").mkdir(parents=True, exist_ok=True)
    session = new_session("isnet-general-use")
    used = sources() | {"tiger_cub.jpg": TIGER_CUB}
    names = authors([used[f"{name}.jpg"][0] for name, _ in ANIMALS])
    animals = {}
    for name, species in ANIMALS:
        image = cut(session, name)
        data = cv2.imencode(".webp", image, [cv2.IMWRITE_WEBP_QUALITY, 82])[1]
        (SITE / "cutouts" / f"{name}.webp").write_bytes(data.tobytes())
        page, licence = used[f"{name}.jpg"]
        animals[name] = {
            "src": f"cutouts/{name}.webp",
            "width": image.shape[1],
            "height": image.shape[0],
            "species": species,
            "credit": {"author": names[page], "licence": licence, "page": page},
        }
        print(name, image.shape[1], image.shape[0])
    (SITE / "cutouts.js").write_text(
        "window.CUTOUTS = " + json.dumps(animals, ensure_ascii=False) + ";\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
