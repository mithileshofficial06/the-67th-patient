"""Makes the surgical drape: the folds that it was packed with, and the weave of its threads. Both can be repeated without a seam.

    python cloth.py <out folder>
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

out = Path(sys.argv[1])
rng = np.random.default_rng(67)
LIGHT = np.array([-0.55, -0.62, 0.56]) / np.linalg.norm([-0.55, -0.62, 0.56])      # from the top left, like the lamp in table.py


def shade(height, strength):
    """How bright a surface with these heights is under the lamp. 1 is flat cloth."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2 * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2 * strength
    bright = (-dx * LIGHT[0] - dy * LIGHT[1] + LIGHT[2]) / np.sqrt(dx**2 + dy**2 + 1)
    return bright / LIGHT[2]


def waves(size, count, longest, shortest):
    """Smooth random waves that repeat at the edges."""
    y, x = np.mgrid[0:size, 0:size] / size * 2 * np.pi
    total = np.zeros((size, size))
    for _ in range(count):
        a, b = rng.integers(-shortest, shortest + 1, 2)
        if max(abs(a), abs(b)) < longest:
            continue
        total += np.sin(a * x + b * y + rng.uniform(0, 7)) / np.hypot(a, b) ** 1.15
    return total


def folds(size=1600, columns=4, rows=3):
    y, x = np.mgrid[0:size, 0:size] / size
    bend = waves(size, 40, 1, 4) * 0.0012      # no crease is perfectly straight
    height = np.zeros((size, size))
    for along, across, count in ((x, y, columns), (y, x, rows)):
        for n in range(count):
            away = (along + bend - (n + 0.5) / count + 0.5) % 1 - 0.5
            side = 1 if n % 2 else -1
            press = 0.75 + 0.35 * np.sin(2 * np.pi * (across * 2 + rng.uniform()))      # deeper here, flatter there
            height += side * press * (np.exp(-np.abs(away) / 0.016) * 0.0052 + np.exp(-(away / 0.07) ** 2) * 0.006)
    height += waves(size, 90, 2, 9) * 0.0011
    soft = waves(size, 60, 3, 16)
    height += np.abs(soft) ** 1.4 * 0.00042      # a few soft wrinkles
    light = shade(height * size, 1.0)
    light = 1 + (light - 1) * 0.62
    base = np.array([22, 93, 84]) / 255          # washed surgical green
    colour = base * np.clip(light, 0.35, 1.7)[..., None]
    colour += (np.clip(light - 1.05, 0, 1) * 0.10)[..., None] * np.array([0.8, 1.0, 0.95])      # cotton scatters a little
    Image.fromarray((np.clip(colour, 0, 1) * 255).astype(np.uint8)).save(out / "folds.webp", quality=88, method=6)


def weave(threads=96, each=10):
    """A plain weave, one thread over, one under. Grey, to be laid over the folds."""
    size = threads * each
    y, x = np.mgrid[0:size, 0:size] / each
    col, row = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - col - 0.5, y - row - 0.5
    thick = lambda n: 1 + 0.10 * rng.normal(size=n)
    warp, weft = thick(threads)[col % threads], thick(threads)[row % threads]
    over = (col + row) % 2 == 0
    round_warp = np.sqrt(np.clip(1 - (u * 2.05 / warp) ** 2, 0, 1)) * (0.55 + 0.45 * np.cos(v * np.pi))
    round_weft = np.sqrt(np.clip(1 - (v * 2.05 / weft) ** 2, 0, 1)) * (0.55 + 0.45 * np.cos(u * np.pi))
    height = np.where(over, round_warp, round_weft)
    light = 1 + (shade(height, each * 0.16) - 1) * 0.45
    hollow = 0.84 + 0.16 * np.clip(height, 0, 1) ** 0.5                                    # little light gets between the threads
    tone = np.where(over, 1 + 0.035 * rng.normal(size=threads)[col % threads], 1 + 0.035 * rng.normal(size=threads)[row % threads])
    fluff = 1 + 0.035 * rng.normal(size=(size, size))
    grey = np.clip(0.5 * light * hollow * tone * fluff * 1.06, 0, 1)
    Image.fromarray((grey * 255).astype(np.uint8), "L").save(out / "weave.webp", quality=82, method=6)
    print("weave is", round(float(grey.mean()), 3), "grey on average")


folds()
weave()
print({p.name: f"{p.stat().st_size // 1024} KB" for p in out.glob("*.webp")})
