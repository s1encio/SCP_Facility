#!/usr/bin/env python3
"""Generates the HUD pictograms in assets/icons/.

White line-art symbols on transparent background with a worn, stencilled edge,
in the spirit of the blocky white HUD icons of old SCP horror games.
Drawn at 8x size and downsampled for clean anti-aliasing.

    python3 tools/gen_icons.py
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "icons")
SIZE = 64
K = 8                      # supersampling factor
S = SIZE * K               # drawing canvas size
W = 30                     # default stroke width on the big canvas
WHITE = 255


def canvas():
    img = Image.new("L", (S, S), 0)
    return img, ImageDraw.Draw(img)


def P(x, y):
    """Coordinates in 0..64 icon space -> big canvas."""
    return (x * K, y * K)


def line(d, pts, width=W):
    d.line([P(*p) for p in pts], fill=WHITE, width=width, joint="curve")
    for p in (pts[0], pts[-1]):
        r = width / 2
        x, y = P(*p)
        d.ellipse([x - r, y - r, x + r, y + r], fill=WHITE)


def rect(d, x0, y0, x1, y1, width=W, fill=False):
    if fill:
        d.rectangle([P(x0, y0), P(x1, y1)], fill=WHITE)
    else:
        d.rectangle([P(x0, y0), P(x1, y1)], outline=WHITE, width=width)


def poly(d, pts):
    d.polygon([P(*p) for p in pts], fill=WHITE)


def circle(d, cx, cy, r, width=W, fill=False):
    box = [P(cx - r, cy - r), P(cx + r, cy + r)]
    if fill:
        d.ellipse(box, fill=WHITE)
    else:
        d.ellipse(box, outline=WHITE, width=width)


def worn(img, seed):
    """Stencil wear: a few eaten-away specks and slightly rough edges."""
    a = np.asarray(img, dtype=np.float32) / 255.0
    rng = np.random.default_rng(seed)
    n = rng.random((S // 40, S // 40)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC), np.float32) / 255.0
    specks = rng.random((S, S)) > 0.99985
    holes = np.asarray(Image.fromarray((specks * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(15)),
                       np.float32) / 255.0
    a = a * np.clip(0.88 + n * 0.2, 0, 1) - holes * 0.9
    a = np.clip(a, 0, 1)
    return Image.fromarray((a * 255).astype(np.uint8))


def save(name, img, seed=0):
    img = worn(img, seed)
    small = img.resize((SIZE, SIZE), Image.LANCZOS)
    rgba = Image.new("RGBA", (SIZE, SIZE), (236, 233, 224, 0))
    rgba.putalpha(small)
    rgba.save(os.path.join(OUT, name + ".png"))
    print("wrote", name)


# ---------------------------------------------------------------- icons

def icon_inspect():
    img, d = canvas()
    # Eye: almond outline, iris, pupil
    pts_top = [(8 + i, 32 - 15 * math.sin(math.pi * i / 48)) for i in range(0, 49, 2)]
    pts_bot = [(8 + i, 32 + 15 * math.sin(math.pi * i / 48)) for i in range(0, 49, 2)]
    line(d, pts_top)
    line(d, pts_bot)
    circle(d, 32, 32, 9, width=W)
    circle(d, 32, 32, 4, fill=True)
    save("inspect", img, 1)


def icon_floor():
    img, d = canvas()
    for x0, y0 in ((10, 10), (34, 10), (10, 34), (34, 34)):
        rect(d, x0, y0, x0 + 20, y0 + 20, fill=True)
    save("floor", img, 2)


def icon_wall():
    img, d = canvas()
    rows = [(10, 22, 0), (24, 36, 8), (38, 50, 0)]
    for y0, y1, off in rows:
        x = 8 - off
        while x < 56:
            x0, x1 = max(x, 8), min(x + 15, 56)
            if x1 - x0 > 3:
                rect(d, x0, y0, x1, y1, fill=True)
            x += 17
    save("wall", img, 3)


def icon_door():
    img, d = canvas()
    # Frame and a sliding door half open
    line(d, [(12, 56), (12, 10), (52, 10), (52, 56)])
    rect(d, 18, 16, 36, 56, fill=True)
    line(d, [(40, 32), (48, 32)], width=20)
    poly(d, [(48, 26), (54, 32), (48, 38)])
    save("door", img, 4)


def icon_zones():
    img, d = canvas()
    # Dashed boundary with corner brackets and diagonal hatching
    for (x0, y0), (dx, dy) in (((8, 8), (1, 1)), ((56, 8), (-1, 1)), ((8, 56), (1, -1)), ((56, 56), (-1, -1))):
        line(d, [(x0 + dx * 12, y0), (x0, y0), (x0, y0 + dy * 12)])
    for k in range(-2, 3):
        line(d, [(22 + k * 8 - 6, 42), (22 + k * 8 + 14, 22)], width=18)
    save("zones", img, 5)


def icon_erase():
    img, d = canvas()
    # Sledgehammer over a cracked block
    rect(d, 10, 40, 54, 54, fill=True)
    line(d, [(30, 40), (34, 46), (30, 54)], width=10)
    line(d, [(18, 34), (44, 10)], width=24)
    poly(d, [(36, 4), (54, 20), (48, 26), (30, 10)])
    save("erase", img, 6)


def icon_lift():
    img, d = canvas()
    rect(d, 10, 6, 54, 58, width=W)
    poly(d, [(32, 12), (44, 26), (20, 26)])
    poly(d, [(32, 52), (44, 38), (20, 38)])
    save("lift", img, 7)


def icon_power():
    img, d = canvas()
    poly(d, [(36, 4), (14, 36), (30, 36), (24, 60), (50, 24), (34, 24), (42, 4)])
    save("power", img, 8)


def icon_map_build():
    img, d = canvas()
    # Floor plan: two rooms with a door gap
    line(d, [(8, 10), (56, 10), (56, 54), (8, 54), (8, 10)])
    line(d, [(32, 10), (32, 24)])
    line(d, [(32, 38), (32, 54)])
    line(d, [(8, 32), (20, 32)])
    save("map_build", img, 9)


def icon_map_zones():
    img, d = canvas()
    rect(d, 8, 8, 30, 30, fill=True)
    rect(d, 34, 8, 56, 30, width=W)
    rect(d, 8, 34, 30, 56, width=W)
    for k in range(3):
        line(d, [(34 + k * 8, 56), (56, 34 + k * 8)], width=14)
    save("map_zones", img, 10)


def icon_map_power():
    img, d = canvas()
    circle(d, 32, 32, 24, width=W)
    poly(d, [(35, 12), (20, 34), (31, 34), (27, 52), (44, 28), (33, 28), (38, 12)])
    save("map_power", img, 11)


def icon_level_surface():
    img, d = canvas()
    # Building on the ground line under open sky
    line(d, [(4, 50), (60, 50)])
    rect(d, 18, 26, 46, 50, fill=True)
    poly(d, [(14, 28), (32, 12), (50, 28)])
    save("level_surface", img, 12)


def icon_level_down():
    img, d = canvas()
    # Ground line, strata below, arrow going down
    line(d, [(4, 12), (60, 12)])
    for y in (30, 44, 58):
        line(d, [(6, y), (20, y)], width=14)
        line(d, [(44, y), (58, y)], width=14)
    line(d, [(32, 18), (32, 44)], width=W)
    poly(d, [(20, 40), (44, 40), (32, 58)])
    save("level_down", img, 13)


def icon_furniture():
    img, d = canvas()
    # Chair in profile beside a desk
    line(d, [(10, 8), (10, 52)])            # chair back + rear leg
    line(d, [(10, 34), (26, 34)])           # seat
    line(d, [(26, 34), (26, 52)])           # front leg
    line(d, [(32, 26), (60, 26)])           # desk top
    line(d, [(36, 26), (36, 56)])
    line(d, [(56, 26), (56, 56)])
    rect(d, 40, 10, 54, 20, width=10)       # monitor
    line(d, [(47, 20), (47, 26)], width=10)
    save("furniture", img, 14)


def icon_module():
    img, d = canvas()
    # A ready-made room: outline with a door gap, a cot inside, and a plus badge
    line(d, [(26, 54), (6, 54), (6, 10), (50, 10), (50, 30)])
    line(d, [(38, 54), (42, 54)])
    rect(d, 12, 16, 22, 34, width=8)
    line(d, [(51, 38), (51, 62)])
    line(d, [(39, 50), (63, 50)])
    save("module", img, 15)


def icon_foundation():
    img, d = canvas()
    # A building footprint: a thick wall outline with a filled floor inside
    rect(d, 8, 12, 56, 52, width=8)
    for x0, y0 in ((18, 22), (33, 22), (18, 35), (33, 35)):
        rect(d, x0, y0, x0 + 12, y0 + 10, fill=True)
    save("foundation", img, 16)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fn in [icon_inspect, icon_floor, icon_wall, icon_door, icon_zones, icon_erase, icon_lift,
               icon_power, icon_map_build, icon_map_zones, icon_map_power, icon_level_surface, icon_level_down, icon_furniture, icon_module, icon_foundation]:
        fn()
