#!/usr/bin/env python3
"""Renders the menu and loading-screen art in assets/ui/ from the anomaly models.

    python3 tools/gen_menu_art.py

  portrait_<id>.png   dark, grainy close-up of an anomaly (menu backdrop, loading screens)
  button.png          grey worn-metal menu button (nine-patch)
  button_hover.png    the same, lit
  bar_block.png       one segment of the loading bar
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
import gen_anomalies as ga  # noqa: E402
from sdf import render, fbm, V  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "ui")
os.makedirs(OUT, exist_ok=True)

# id: (model, world width, feet, tilt): the whole figure, standing in a pool of light
PORTRAITS = {
    "173": (ga.scp173, 1.25, 0.86, 14),
    "106": (ga.scp106, 1.35, 0.86, 14),
    "096": (ga.scp096, 1.9, 0.9, 12),
    "049": (ga.scp049, 1.35, 0.86, 14),
    "914": (ga.scp914, 6.2, 0.74, 20),
    "682": (ga.scp682, 2.1, 0.8, 16),
}


def spotlight_floor(radius):
    """Concrete floor lit by one lamp straight above: bright pool, falling off to black."""
    def ground(pg):
        d = np.sqrt(pg[:, 0] ** 2 + (pg[:, 2] * 1.1) ** 2) / radius
        g = fbm(pg * V(6, 6, 6), 4, 300)
        stain = fbm(pg * V(1.5, 1.5, 1.5), 3, 301)
        col = np.stack([0.42 + 0.12 * g, 0.41 + 0.12 * g, 0.39 + 0.11 * g], -1) * (0.75 + 0.35 * stain)[:, None]
        light = np.clip(1.0 - d, 0, 1) ** 1.6
        col = col * light[:, None]
        return col, np.ones(len(pg), np.float32), light * 0.15
    return ground


def grade(im, seed):
    """Black backdrop, vignette, crushed colour, film grain."""
    a = np.asarray(im, np.float32) / 255.0
    rgb, al = a[..., :3], a[..., 3:4]
    h, w = al.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - w * 0.5) / w) ** 2 + ((yy - h * 0.42) / h) ** 2)
    vign = np.clip(1.15 - r * 1.6, 0, 1)[..., None]
    out = rgb * al
    lum = out.mean(axis=-1, keepdims=True)
    out = out * 0.55 + lum * 0.45                    # desaturate
    out = np.power(np.clip(out, 0, 1), 1.45) * vign  # crushed blacks, darker mids
    out = np.asarray(Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(0.7)), np.float32) / 255.0
    rng = np.random.default_rng(seed)
    out += (rng.random((h, w, 1)).astype(np.float32) - 0.5) * 0.11
    # Fade fully to black at the borders so the picture melts into a black screen
    ex = np.minimum(xx, w - 1 - xx) / (w * 0.18)
    ey = np.minimum(yy, h - 1 - yy) / (h * 0.18)
    out = out * (np.clip(np.minimum(ex, ey), 0, 1) ** 1.5)[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGB")


def portraits(only=None):
    for i, (k, (fn, width, feet, tilt)) in enumerate(PORTRAITS.items()):
        if only and k not in only:
            continue
        tmp = os.path.join("/tmp", "portrait_%s.png" % k)
        model = fn()
        model.ground = spotlight_floor(width * 0.45)
        render(model, tmp, width=width, size=448, ss=2, tilt=tilt, feet=feet, outline=0.0, shadow_alpha=0.6,
               floor_reach=width)
        img = grade(Image.open(tmp), i)
        if k == "096":
            img = Image.eval(img, lambda v: int(v * 0.8))       # it reads too bright against the dark
        img.save(os.path.join(OUT, "portrait_%s.png" % k))
        print("portrait", k)


def button(lit):
    """256x64 worn grey plate with a dark bevelled frame, like old engine menu buttons."""
    w, h = 256, 64
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    p = np.stack([xx / 40.0, yy / 40.0, np.zeros_like(xx)], -1).reshape(-1, 3)
    g = fbm(p * V(3, 3, 1), 4, 11).reshape(h, w)
    scr = fbm(p * V(14, 1.2, 1), 3, 12).reshape(h, w)
    base = (0.36 if not lit else 0.5) + 0.12 * (g - 0.5) + 0.08 * np.clip((scr - 0.6) * 4, 0, 1)
    img = np.repeat(base[..., None], 3, -1) * np.array([1.0, 0.99, 0.96])
    # Bevel: dark outer frame, light top-left edge, dark bottom-right edge
    border = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    img[border < 3] = 0.06
    edge_tl = (border >= 3) & (border < 5) & ((xx < 5) | (yy < 5))
    edge_br = (border >= 3) & (border < 5) & ~((xx < 5) | (yy < 5))
    img[edge_tl] = np.clip(img[edge_tl] * 1.5, 0, 1)
    img[edge_br] = img[edge_br] * 0.45
    a = np.ones((h, w, 1), np.float32)
    out = np.concatenate([np.clip(img, 0, 1), a], -1)
    Image.fromarray((out * 255).astype(np.uint8), "RGBA").save(
        os.path.join(OUT, "button_hover.png" if lit else "button.png"))


def bar_block():
    img = np.zeros((20, 12, 4), np.uint8)
    img[2:18, 2:10] = (225, 225, 220, 255)
    Image.fromarray(img, "RGBA").save(os.path.join(OUT, "bar_block.png"))


if __name__ == "__main__":
    button(False)
    button(True)
    bar_block()
    portraits(sys.argv[1:] or None)
