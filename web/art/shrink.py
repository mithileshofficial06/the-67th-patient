"""Turns the renders from table.py into the small pictures that the page uses.

    python web/art/shrink.py <folder with the renders> web/public/art
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

RENDERS, OUT = Path(sys.argv[1]), Path(sys.argv[2])
WIDE = {"band-white": 2400, "band-pink": 2400, "needle": 640, "stud-open": 160, "stud-shut": 160, "dish": 1300}


def hot(picture):
    """Blender's film look washes out strong colours. This brings the pink back, and leaves white and steel alone."""
    pixels = np.asarray(picture).astype(float) / 255
    colour, alpha = pixels[..., :3], pixels[..., 3:]
    strong = np.clip(np.ptp(colour, axis=-1) / np.maximum(colour.max(-1), 1e-3) / 0.40, 0, 1)[..., None]
    colour = colour * (1 - strong * (1 - np.array([1.0, 0.40, 0.80])))
    return Image.fromarray((np.concatenate([colour, alpha], -1) * 255).round().astype(np.uint8), "RGBA")


def tight(picture, faint=70):
    """Cuts off the wide, faint end of the shadow. What is left of the shadow fades out to nothing."""
    picture.putalpha(picture.getchannel("A").point(lambda a: max(0, round((a - faint) * 255 / (255 - faint)))))
    return picture.crop(picture.getbbox())


def save(picture, name, wide):
    picture.resize((wide, round(picture.height * wide / picture.width)), Image.LANCZOS).save(OUT / f"{name}.webp", quality=88, method=6)


for name, wide in WIDE.items():
    picture = Image.open(RENDERS / f"{name}.png")
    if name in ("band-pink", "stud-shut"):
        picture = hot(picture)
    if name == "dish":
        picture = tight(picture)
    save(picture, name, wide)
    if name.startswith("band"):
        save(picture, f"{name}-small", 420)
