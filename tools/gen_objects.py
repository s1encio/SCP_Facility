#!/usr/bin/env python3
"""Generates the furniture sprites in assets/furniture/ in a colony-sim style.

    python3 tools/gen_objects.py

Every item is a little 3D model made of boxes, cylinders and balls (footprint in
tiles, height in tiles). It is drawn in an oblique "slightly from the front"
view like Prison Architect: you see the top of everything and its front (south)
face, with flat colours and dark outlines. The model is rotated in 3D, so each
of the four rotations gets its own correct sprite: <sprite>_r<0-3>.png.

Sprites are (footprint width) x (footprint height + TOP) tiles; the extra TOP
tiles above the footprint hold whatever sticks up.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "furniture")
TILE = 128
K = 3
T = TILE * K
TOP = 1.5            # tiles of headroom above the footprint
LIFT = 0.75          # how far up (in tiles) one tile of height is drawn
INK = (24, 20, 20)


# ---------------------------------------------------------------- model parts

def B(x0, y0, x1, y1, z0, z1, col, line=True):
    return {"k": "box", "x0": x0, "y0": y0, "x1": x1, "y1": y1, "z0": z0, "z1": z1, "c": col, "line": line}


def C(cx, cy, r, z0, z1, col, line=True):
    return {"k": "cyl", "cx": cx, "cy": cy, "r": r, "z0": z0, "z1": z1, "c": col, "line": line}


def Ball(cx, cy, r, z, col, line=True):
    return {"k": "ball", "cx": cx, "cy": cy, "r": r, "z": z, "c": col, "line": line}


def rotate(parts, w, h, rot):
    """Quarter turns clockwise of the whole model inside its w x h footprint."""
    out = [dict(p) for p in parts]
    cw, ch = w, h
    for _ in range(rot):
        for q in out:
            if q["k"] == "box":
                xs = [ch - q["y0"], ch - q["y1"]]
                ys = [q["x0"], q["x1"]]
                q["x0"], q["x1"] = min(xs), max(xs)
                q["y0"], q["y1"] = min(ys), max(ys)
            else:
                q["cx"], q["cy"] = ch - q["cy"], q["cx"]
        cw, ch = ch, cw
    return out


# ---------------------------------------------------------------- rendering

def shade(c, f):
    return tuple(int(max(0, min(255, v * 255 * f))) for v in c)


def render(parts, w, h, name):
    W, H = int(w * T), int((h + TOP) * T)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    lw = max(2, int(0.018 * T))

    def P(x, y, z):
        return (x * T, (y + TOP - z * LIFT) * T)

    def key(p):
        if p["k"] == "box":
            return (p["z0"], p["y1"], p["x0"])
        if p["k"] == "cyl":
            return (p["z0"], p["cy"] + p["r"], p["cx"])
        return (p["z"] - p["r"], p["cy"] + p["r"], p["cx"])

    for p in sorted(parts, key=key):
        ink = INK if p["line"] else None
        width = lw if p["line"] else 0
        c = p["c"]
        if p["k"] == "box":
            x0, y0, x1, y1, z0, z1 = p["x0"], p["y0"], p["x1"], p["y1"], p["z0"], p["z1"]
            front = [P(x0, y1, z1), P(x1, y1, z1), P(x1, y1, z0), P(x0, y1, z0)]
            top = [P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)]
            if z1 > z0:
                d.polygon(front, fill=shade(c, 0.72), outline=ink, width=width)
            d.polygon(top, fill=shade(c, 1.0), outline=ink, width=width)
            if p["line"] and z1 > z0 and (x1 - x0) > 0.06:
                # Light catching the front edge of the top
                a, b = P(x0 + 0.02, y1, z1), P(x1 - 0.02, y1, z1)
                d.line([(a[0], a[1] - lw * 1.2), (b[0], b[1] - lw * 1.2)], fill=shade(c, 1.22), width=max(1, lw // 2))
        elif p["k"] == "cyl":
            cx, cy, r, z0, z1 = p["cx"], p["cy"], p["r"], p["z0"], p["z1"]
            bx0, by0 = P(cx - r, cy - r, z0)
            bx1, by1 = P(cx + r, cy + r, z0)
            tx0, ty0 = P(cx - r, cy - r, z1)
            tx1, ty1 = P(cx + r, cy + r, z1)
            body = Image.new("L", (W, H), 0)
            bd = ImageDraw.Draw(body)
            bd.ellipse([bx0, by0, bx1, by1], fill=255)
            bd.rectangle([tx0, (ty0 + ty1) / 2, tx1, (by0 + by1) / 2], fill=255)
            if p["line"]:
                grown = body.filter(ImageFilter.MaxFilter(lw * 2 + 1))
                img.paste(Image.new("RGBA", (W, H), INK + (255,)), (0, 0), grown)
            img.paste(Image.new("RGBA", (W, H), shade(c, 0.72) + (255,)), (0, 0), body)
            d.ellipse([tx0, ty0, tx1, ty1], fill=shade(c, 1.0), outline=ink, width=width)
        else:
            cx, cy, r, z = p["cx"], p["cy"], p["r"], p["z"]
            x0, y0 = P(cx - r, cy - r, z)
            x1, y1 = P(cx + r, cy + r, z)
            d.ellipse([x0, y0, x1, y1], fill=shade(c, 0.9), outline=ink, width=width)
            hx0, hy0 = x0 + (x1 - x0) * 0.2, y0 + (y1 - y0) * 0.15
            d.ellipse([hx0, hy0, hx0 + (x1 - x0) * 0.4, hy0 + (y1 - y0) * 0.35], fill=shade(c, 1.12))
    img = img.resize((int(w * TILE), int((h + TOP) * TILE)), Image.LANCZOS)
    os.makedirs(OUT, exist_ok=True)
    img.save(os.path.join(OUT, name + ".png"))


def build(name, w, h, parts_fn, on_variant=False):
    for on in ([False, True] if on_variant else [False]):
        parts = parts_fn(on) if on_variant else parts_fn()
        for rot in range(4):
            rw, rh = (h, w) if rot % 2 else (w, h)
            render(rotate(parts, w, h, rot), rw, rh, "%s%s_r%d" % (name, "_on" if on else "", rot))
    print("wrote", name)


# ---------------------------------------------------------------- palette

WOOD = (0.62, 0.44, 0.28)
WOOD_D = (0.46, 0.31, 0.19)
STEEL = (0.62, 0.64, 0.66)
STEEL_D = (0.38, 0.4, 0.42)
BLACK = (0.14, 0.14, 0.15)
WHITE = (0.93, 0.93, 0.9)
PAPER = (0.96, 0.95, 0.9)
BEIGE = (0.84, 0.8, 0.68)


def papers(x, y, z):
    return [B(x, y, x + 0.22, y + 0.28, z, z + 0.01, PAPER), B(x + 0.05, y + 0.04, x + 0.27, y + 0.32, z + 0.01, z + 0.02, PAPER)]


def mug(x, y, z, col=WHITE):
    return [C(x, y, 0.06, z, z + 0.1, col), C(x, y, 0.045, z + 0.1, z + 0.101, (0.3, 0.17, 0.08), line=False)]


# ---------------------------------------------------------------- items
# Footprints at rotation 0; the front (south, +y) faces the viewer.

def desk():
    top = 0.38
    p = [B(0.06, 0.18, 0.55, 0.88, 0, top, WOOD_D), B(1.86, 0.2, 1.94, 0.88, 0, top, WOOD_D),
         B(0.04, 0.14, 1.96, 0.9, top, top + 0.05, WOOD)]
    for z in (0.08, 0.2):
        p.append(B(0.25, 0.88, 0.36, 0.9, z + 0.04, z + 0.07, STEEL_D))
    p += papers(0.75, 0.35, top + 0.05) + mug(1.55, 0.7, top + 0.05)
    p += [B(1.2, 0.25, 1.65, 0.5, top + 0.05, top + 0.08, (0.85, 0.72, 0.42))]          # folder
    p += [C(0.3, 0.3, 0.07, top + 0.05, top + 0.08, BLACK), B(0.28, 0.28, 0.32, 0.32, top + 0.08, top + 0.35, BLACK),
          B(0.25, 0.3, 0.42, 0.42, top + 0.32, top + 0.4, (0.2, 0.45, 0.3))]           # desk lamp
    return p


def chair():
    seat = (0.2, 0.22, 0.27)
    return [C(0.5, 0.55, 0.05, 0.0, 0.3, BLACK),
            B(0.2, 0.32, 0.8, 0.82, 0.3, 0.38, seat),
            B(0.24, 0.18, 0.76, 0.3, 0.38, 0.88, seat),
            B(0.14, 0.4, 0.22, 0.76, 0.38, 0.52, BLACK), B(0.78, 0.4, 0.86, 0.76, 0.38, 0.52, BLACK)]


def table():
    top = 0.4
    p = [B(x, y, x + 0.1, y + 0.1, 0, top, STEEL_D) for x, y in [(0.2, 0.2), (1.7, 0.2), (0.2, 1.7), (1.7, 1.7)]]
    p.append(B(0.1, 0.1, 1.9, 1.9, top, top + 0.05, (0.75, 0.76, 0.74)))
    p += mug(0.8, 0.9, top + 0.05) + mug(1.15, 0.95, top + 0.05, (0.8, 0.25, 0.2))
    p += papers(1.3, 0.35, top + 0.05)
    return p


def computer(on):
    top = 0.38
    screen = (0.3, 1.0, 0.45) if on else (0.08, 0.1, 0.09)
    p = [B(0.08, 0.15, 0.16, 0.9, 0, top, STEEL_D), B(0.84, 0.15, 0.92, 0.9, 0, top, STEEL_D),
         B(0.04, 0.1, 0.96, 0.92, top, top + 0.05, (0.6, 0.6, 0.58))]
    z = top + 0.05
    p += [B(0.24, 0.16, 0.76, 0.56, z, z + 0.42, BEIGE),                       # CRT
          B(0.3, 0.56, 0.7, 0.58, z + 0.08, z + 0.37, screen),
          B(0.2, 0.66, 0.8, 0.86, z, z + 0.03, BEIGE)]                         # keyboard
    p += [B(0.84, 0.7, 0.92, 0.82, z, z + 0.03, BEIGE)]
    return p


def cabinet():
    p = [B(0.15, 0.25, 0.85, 0.85, 0, 1.0, STEEL)]
    for z in (0.08, 0.32, 0.56, 0.8):
        p.append(B(0.2, 0.85, 0.8, 0.86, z, z + 0.18, (0.68, 0.7, 0.72)))
        p.append(B(0.42, 0.86, 0.58, 0.88, z + 0.12, z + 0.15, STEEL_D))
    p += papers(0.3, 0.32, 1.0)
    return p


def bed():
    frame = (0.38, 0.4, 0.42)
    return [B(0.08, 0.06, 0.92, 0.14, 0, 0.75, frame), B(0.08, 1.86, 0.92, 1.94, 0, 0.5, frame),
            B(0.1, 0.12, 0.9, 1.88, 0.15, 0.25, frame),
            B(0.14, 0.14, 0.86, 1.86, 0.25, 0.38, (0.78, 0.77, 0.72)),           # mattress
            B(0.2, 0.18, 0.8, 0.46, 0.38, 0.5, (0.95, 0.95, 0.92)),               # pillow
            B(0.12, 0.62, 0.88, 1.88, 0.38, 0.44, (0.4, 0.44, 0.34)),             # blanket
            B(0.12, 0.62, 0.88, 0.72, 0.44, 0.46, (0.92, 0.92, 0.88))]            # folded sheet


def locker():
    col = (0.36, 0.45, 0.55)
    p = []
    for x0 in (0.06, 0.51):
        p.append(B(x0, 0.25, x0 + 0.43, 0.85, 0, 1.2, col))
        for z in (0.95, 1.0, 1.05):
            p.append(B(x0 + 0.1, 0.85, x0 + 0.33, 0.86, z, z + 0.02, (0.2, 0.24, 0.3), line=False))
        p.append(B(x0 + 0.32, 0.85, x0 + 0.37, 0.88, 0.55, 0.7, (0.75, 0.75, 0.72)))
    return p


def server(on):
    p = [B(0.12, 0.15, 0.88, 0.85, 0, 1.3, BLACK)]
    for z in (0.15, 0.4, 0.65, 0.9):
        p.append(B(0.16, 0.85, 0.84, 0.86, z, z + 0.2, (0.22, 0.22, 0.24)))
    rng = np.random.default_rng(3)
    for z in (0.22, 0.47, 0.72, 0.97):
        for i in range(5):
            col = (0.2, 1.0, 0.35) if on and rng.random() > 0.3 else ((1.0, 0.65, 0.1) if on else (0.1, 0.12, 0.1))
            x = 0.22 + i * 0.1
            p.append(B(x, 0.86, x + 0.05, 0.87, z, z + 0.05, col, line=False))
    return p


def plant():
    p = [C(0.5, 0.55, 0.22, 0.0, 0.35, (0.66, 0.36, 0.22)), C(0.5, 0.55, 0.18, 0.35, 0.36, (0.25, 0.17, 0.1))]
    for cx, cy, r, z in [(0.5, 0.5, 0.2, 0.62), (0.32, 0.55, 0.15, 0.52), (0.68, 0.56, 0.15, 0.52),
                         (0.42, 0.38, 0.14, 0.78), (0.6, 0.42, 0.13, 0.8), (0.5, 0.62, 0.13, 0.48)]:
        p.append(Ball(cx, cy, r, z, (0.25, 0.55, 0.22)))
    return p


def vending(on):
    red = (0.72, 0.13, 0.11)
    glass = (0.75, 0.88, 1.0) if on else (0.2, 0.24, 0.28)
    p = [B(0.08, 0.2, 0.92, 0.85, 0, 1.35, red),
         B(0.14, 0.85, 0.62, 0.86, 0.35, 1.25, glass)]
    for z in (0.55, 0.8, 1.05):
        for x in (0.18, 0.31, 0.44):
            p.append(B(x, 0.86, x + 0.1, 0.87, z, z + 0.12, [(0.9, 0.8, 0.2), (0.3, 0.6, 0.9), (0.9, 0.4, 0.3)][int(x * 10) % 3], line=False))
    p += [B(0.68, 0.85, 0.86, 0.86, 0.85, 1.2, (0.15, 0.15, 0.16)), B(0.18, 0.85, 0.6, 0.87, 0.08, 0.22, BLACK)]
    return p


def lab_bench():
    top = 0.42
    p = [B(0.05, 0.15, 1.95, 0.88, 0, top, (0.85, 0.86, 0.86))]
    for x in (0.1, 0.75, 1.4):
        p.append(B(x, 0.88, x + 0.5, 0.89, 0.05, top - 0.05, (0.78, 0.79, 0.8)))
        p.append(B(x + 0.2, 0.89, x + 0.3, 0.91, top - 0.12, top - 0.09, STEEL_D))
    p.append(B(0.03, 0.12, 1.97, 0.9, top, top + 0.05, (0.12, 0.12, 0.13)))
    z = top + 0.05
    p += [B(1.45, 0.25, 1.85, 0.7, z - 0.01, z, (0.55, 0.57, 0.6), line=False),           # sink
          B(1.62, 0.2, 1.68, 0.26, z, z + 0.3, STEEL), B(1.62, 0.2, 1.68, 0.42, z + 0.27, z + 0.3, STEEL)]
    p += [B(0.2, 0.3, 0.45, 0.6, z, z + 0.06, WHITE), B(0.3, 0.32, 0.36, 0.4, z + 0.06, z + 0.4, WHITE),
          C(0.33, 0.52, 0.05, z + 0.3, z + 0.45, BLACK)]                                    # microscope
    for cx, col in [(0.75, (0.3, 0.6, 0.95)), (0.95, (0.4, 0.85, 0.4)), (1.15, (0.95, 0.55, 0.2))]:
        p += [C(cx, 0.5, 0.07, z, z + 0.18, (0.82, 0.9, 0.95)), C(cx, 0.5, 0.055, z, z + 0.1, col, line=False)]
    return p


def crate():
    p = [B(0.12, 0.2, 0.88, 0.85, 0, 0.62, (0.72, 0.56, 0.34))]
    for z in (0.05, 0.27, 0.49):
        p.append(B(0.12, 0.85, 0.88, 0.86, z, z + 0.08, (0.55, 0.4, 0.22)))
    p += [B(0.12, 0.85, 0.2, 0.86, 0.0, 0.62, (0.55, 0.4, 0.22)), B(0.8, 0.85, 0.88, 0.86, 0.0, 0.62, (0.55, 0.4, 0.22))]
    p += [B(0.12, 0.2, 0.88, 0.3, 0.62, 0.63, (0.55, 0.4, 0.22)), B(0.12, 0.75, 0.88, 0.85, 0.62, 0.63, (0.55, 0.4, 0.22))]
    return p


def sofa():
    leather = (0.46, 0.27, 0.17)
    dark = (0.36, 0.2, 0.12)
    return [B(0.05, 0.12, 1.95, 0.9, 0, 0.28, dark),
            B(0.05, 0.1, 1.95, 0.35, 0.28, 0.75, dark),
            B(0.05, 0.3, 0.25, 0.9, 0.28, 0.52, dark), B(1.75, 0.3, 1.95, 0.9, 0.28, 0.52, dark),
            B(0.27, 0.35, 0.99, 0.88, 0.28, 0.4, leather), B(1.01, 0.35, 1.73, 0.88, 0.28, 0.4, leather)]


def toilet():
    st = (0.85, 0.87, 0.88)
    return [B(0.25, 0.12, 0.75, 0.32, 0, 0.75, st), B(0.42, 0.14, 0.58, 0.18, 0.75, 0.78, STEEL),
            C(0.5, 0.58, 0.2, 0.0, 0.38, st), C(0.5, 0.58, 0.14, 0.38, 0.39, (0.45, 0.6, 0.68), line=False)]


def shelf():
    p = []
    for x in (0.05, 0.97, 1.89):
        p.append(B(x, 0.25, x + 0.06, 0.85, 0, 1.4, STEEL_D))
    rng = np.random.default_rng(5)
    for z in (0.05, 0.5, 0.95):
        p.append(B(0.05, 0.25, 1.95, 0.85, z, z + 0.04, STEEL))
        x = 0.14
        while x < 1.8:
            wdt = rng.uniform(0.25, 0.4)
            hgt = rng.uniform(0.22, 0.38)
            col = [(0.72, 0.56, 0.36), (0.62, 0.48, 0.3), (0.82, 0.82, 0.78)][rng.integers(3)]
            p.append(B(x, 0.32, min(x + wdt, 1.85), 0.8, z + 0.04, z + 0.04 + hgt, col))
            x += wdt + 0.04
    return p


def med_bed():
    frame = (0.86, 0.87, 0.88)
    return [B(0.1, 0.06, 0.9, 0.14, 0, 0.8, frame), B(0.1, 1.86, 0.9, 1.94, 0, 0.55, frame),
            B(0.12, 0.12, 0.88, 1.88, 0.2, 0.32, frame),
            B(0.15, 0.14, 0.85, 1.86, 0.32, 0.44, (0.66, 0.78, 0.74)),
            B(0.22, 0.18, 0.78, 0.45, 0.44, 0.56, (0.96, 0.97, 0.97)),
            B(0.13, 0.62, 0.87, 1.88, 0.44, 0.49, (0.56, 0.72, 0.66)),
            B(0.06, 0.7, 0.1, 1.4, 0.32, 0.6, STEEL), B(0.9, 0.7, 0.94, 1.4, 0.32, 0.6, STEEL),
            C(0.92, 0.12, 0.03, 0.0, 1.5, STEEL), B(0.84, 0.08, 0.98, 0.14, 1.15, 1.42, (0.85, 0.92, 0.97))]


def console(on):
    body = (0.24, 0.25, 0.27)
    screen = (0.45, 0.65, 0.85) if on else (0.06, 0.07, 0.08)
    p = [B(0.04, 0.2, 1.96, 0.9, 0, 0.45, body), B(0.02, 0.15, 1.98, 0.92, 0.45, 0.5, (0.3, 0.31, 0.33))]
    for cx in (0.45, 1.0, 1.55):
        p += [B(cx - 0.24, 0.18, cx + 0.24, 0.38, 0.5, 0.95, BLACK), B(cx - 0.2, 0.38, cx + 0.2, 0.39, 0.55, 0.9, screen)]
    rng = np.random.default_rng(7)
    for i in range(10):
        col = [(0.85, 0.2, 0.15), (0.2, 0.75, 0.3), (0.9, 0.75, 0.2)][rng.integers(3)]
        x = 0.15 + i * 0.07
        p.append(B(x, 0.6, x + 0.05, 0.66, 0.5, 0.52, col if on else tuple(v * 0.5 for v in col)))
    p.append(B(0.95, 0.55, 1.45, 0.8, 0.5, 0.53, (0.2, 0.2, 0.21)))
    p.append(B(1.55, 0.55, 1.85, 0.8, 0.5, 0.56, BLACK))
    return p


def cooler():
    return [B(0.25, 0.3, 0.75, 0.8, 0, 0.72, WHITE), B(0.35, 0.8, 0.43, 0.84, 0.4, 0.48, (0.25, 0.4, 0.8)),
            B(0.57, 0.8, 0.65, 0.84, 0.4, 0.48, (0.8, 0.25, 0.2)),
            C(0.5, 0.55, 0.2, 0.72, 1.12, (0.5, 0.72, 0.92)), C(0.5, 0.55, 0.08, 1.12, 1.17, (0.4, 0.62, 0.85))]


def barrel():
    y = (0.85, 0.66, 0.12)
    return [C(0.5, 0.55, 0.34, 0.0, 0.85, y), C(0.5, 0.55, 0.345, 0.12, 0.2, BLACK, line=False),
            C(0.5, 0.55, 0.345, 0.6, 0.68, BLACK, line=False), C(0.5, 0.55, 0.34, 0.85, 0.86, y),
            C(0.62, 0.45, 0.05, 0.86, 0.9, STEEL_D)]


def box106():
    frame = (0.3, 0.32, 0.34)
    p = [B(0.05, 0.05, 1.95, 1.95, 0, 0.05, (0.75, 0.6, 0.12))]
    for x, y in [(0.08, 0.08), (1.82, 0.08), (0.08, 1.82), (1.82, 1.82)]:
        p.append(B(x, y, x + 0.1, y + 0.1, 0, 1.6, frame))
    p += [B(0.08, 0.08, 1.92, 0.18, 1.5, 1.6, frame), B(0.08, 1.82, 1.92, 1.92, 1.5, 1.6, frame)]
    p += [B(0.4, 0.4, 1.6, 1.6, 0.25, 1.25, (0.26, 0.27, 0.3)), B(0.48, 0.48, 1.52, 1.52, 1.25, 1.3, (0.4, 0.42, 0.45))]
    for z in (0.45, 0.75, 1.05):
        p.append(B(0.42, 1.6, 1.58, 1.61, z, z + 0.04, (0.16, 0.16, 0.18), line=False))
    for i, col in enumerate([(0.9, 0.15, 0.1), (0.2, 0.9, 0.3), (0.95, 0.7, 0.1)]):
        p.append(B(0.6 + i * 0.12, 1.61, 0.68 + i * 0.12, 1.62, 1.12, 1.18, col, line=False))
    p.append(B(0.85, 1.61, 1.15, 1.62, 0.3, 0.42, (0.88, 0.82, 0.7)))
    for x in (0.95, 1.05):
        p.append(B(x, 0.95, x + 0.02, 1.05, 1.3, 1.5, STEEL, line=False))
    return p


ITEMS = [("desk", 2, 1, desk, False), ("chair", 1, 1, chair, False), ("table", 2, 2, table, False),
         ("computer", 1, 1, computer, True), ("cabinet", 1, 1, cabinet, False), ("bed", 1, 2, bed, False),
         ("locker", 1, 1, locker, False), ("server", 1, 1, server, True), ("plant", 1, 1, plant, False),
         ("vending", 1, 1, vending, True), ("lab_bench", 2, 1, lab_bench, False), ("crate", 1, 1, crate, False),
         ("sofa", 2, 1, sofa, False), ("toilet", 1, 1, toilet, False), ("shelf", 2, 1, shelf, False),
         ("med_bed", 1, 2, med_bed, False), ("console", 2, 1, console, True), ("cooler", 1, 1, cooler, False),
         ("barrel", 1, 1, barrel, False), ("box106", 2, 2, box106, False)]

if __name__ == "__main__":
    import sys
    only = sys.argv[1:]
    for name, w, h, fn, on in ITEMS:
        if only and name not in only:
            continue
        build(name, w, h, fn, on)
