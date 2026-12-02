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

def B(x0, y0, x1, y1, z0, z1, col, line=True, m=None):
    return {"k": "box", "x0": x0, "y0": y0, "x1": x1, "y1": y1, "z0": z0, "z1": z1, "c": col, "line": line, "m": m}


def C(cx, cy, r, z0, z1, col, line=True, m=None):
    return {"k": "cyl", "cx": cx, "cy": cy, "r": r, "z0": z0, "z1": z1, "c": col, "line": line, "m": m}


def Ball(cx, cy, r, z, col, line=True, m="leaf"):
    return {"k": "ball", "cx": cx, "cy": cy, "r": r, "z": z, "c": col, "line": line, "m": m}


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


import sys
sys.path.insert(0, os.path.dirname(__file__))
from gen_textures import noise  # noqa: E402

_NZ = {}


def _n(H, W, beta, seed, ax=1.0, ay=1.0):
    k = (H, W, beta, seed, ax, ay)
    if k not in _NZ:
        _NZ[k] = noise(H, W, beta, seed, ax, ay).astype(np.float32)
    return _NZ[k]


def material_of(p):
    """Explicit material, or a guess from the colour."""
    if p.get("m"):
        return p["m"]
    c = tuple(round(v, 2) for v in p["c"])
    if c in {WOOD, WOOD_D, (0.72, 0.56, 0.34), (0.55, 0.4, 0.22)}:
        return "wood"
    if c in {STEEL, STEEL_D, (0.38, 0.4, 0.42), (0.3, 0.32, 0.34), (0.85, 0.87, 0.88), (0.86, 0.87, 0.88)}:
        return "metal"
    if c == PAPER or c == (0.92, 0.92, 0.88):
        return "paper"
    return "paint"


def texture(mat, H, W, seed):
    """Brightness multiplier field (H, W) for a material, around 1.0."""
    if mat == "wood":
        grain = _n(H, W, 1.0, seed, 1.0, 40.0)
        rings = 0.5 + 0.5 * np.sin(np.mgrid[0:H, 0:W][0] / (T * 0.03) + _n(H, W, 3.0, seed + 1, 1.0, 5.0) * 8)
        return 0.82 + 0.26 * grain + 0.08 * rings ** 4
    if mat == "metal":
        streak = _n(H, W, 1.0, seed, 1.0, 50.0)
        scr = (_n(H, W, 0.3, seed + 2) > 0.985).astype(np.float32) * 0.15
        return 0.9 + 0.14 * streak + scr + 0.05 * (_n(H, W, 2.4, seed + 3) - 0.5)
    if mat == "fabric":
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        weave = np.sin(xx / 2.2) * np.sin(yy / 2.2)
        return 0.9 + 0.04 * weave + 0.12 * (_n(H, W, 2.6, seed) - 0.5) + 0.06 * (_n(H, W, 0.6, seed + 1) - 0.5)
    if mat == "leather":
        ridge = 1 - np.abs(2 * _n(H, W, 1.9, seed) - 1)
        return 0.95 + 0.1 * (_n(H, W, 2.6, seed + 1) - 0.5) - 0.22 * np.clip((ridge - 0.9) * 10, 0, 1)
    if mat == "card":
        return 0.9 + 0.12 * (_n(H, W, 1.2, seed, 1.0, 6.0) - 0.5) + 0.08 * (_n(H, W, 2.4, seed + 1) - 0.5)
    if mat == "leaf":
        return 0.75 + 0.45 * _n(H, W, 0.9, seed) + 0.1 * (_n(H, W, 2.2, seed + 1) - 0.5)
    if mat == "glass":
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        band = np.exp(-(((xx + yy * 0.8) % (T * 0.9)) - T * 0.25) ** 2 / (2 * (T * 0.05) ** 2))
        return 0.95 + 0.25 * band
    if mat == "paper":
        return 0.97 + 0.04 * (_n(H, W, 0.8, seed) - 0.5)
    # painted / plastic surfaces: faint orange peel and grime
    return 0.94 + 0.06 * (_n(H, W, 2.2, seed) - 0.5) + 0.04 * (_n(H, W, 0.7, seed + 1) - 0.5) \
        - 0.08 * np.clip((_n(H, W, 1.6, seed + 4) - 0.7) * 4, 0, 1)


def render(parts, w, h, name):
    W, H = int(w * T), int((h + TOP) * T)
    rgb = np.zeros((H, W, 3), np.float32)
    alpha = np.zeros((H, W), np.float32)
    lw = max(2, int(0.012 * T))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    tex_cache = {}

    def P(x, y, z):
        return (x * T, (y + TOP - z * LIFT) * T)

    def mask(fn):
        m = Image.new("L", (W, H), 0)
        fn(ImageDraw.Draw(m))
        return np.asarray(m, np.float32) / 255.0

    def tex(p, seed):
        key = (material_of(p), seed % 7)
        if key not in tex_cache:
            tex_cache[key] = texture(key[0], H, W, 100 + seed % 7 * 13 + hash(key[0]) % 50)
        return tex_cache[key]

    def paint(m, col, light):
        nonlocal rgb, alpha
        c = np.asarray(col, np.float32)[None, None, :] * light[..., None]
        rgb = rgb * (1 - m[..., None]) + np.clip(c, 0, 1) * m[..., None]
        alpha = np.maximum(alpha, m)

    def outline(m, strength=0.85):
        nonlocal rgb, alpha
        e = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(lw * 2 + 1)),
                       np.float32) / 255.0 - m
        e = np.clip(e, 0, 1) * strength
        rgb = rgb * (1 - e[..., None]) + np.asarray(INK, np.float32)[None, None, :] / 255.0 * e[..., None]
        alpha = np.maximum(alpha, e)

    def key(p):
        if p["k"] == "box":
            return (p["z0"], p["y1"], p["x0"])
        if p["k"] == "cyl":
            return (p["z0"], p["cy"] + p["r"], p["cx"])
        return (p["z"] - p["r"], p["cy"] + p["r"], p["cx"])

    for i, p in enumerate(sorted(parts, key=key)):
        c = p["c"]
        mat = material_of(p)
        t = tex(p, i)
        spec = 0.35 if mat in ("metal", "glass") else (0.12 if mat in ("paint", "leather") else 0.0)
        if p["k"] == "box":
            x0, y0, x1, y1, z0, z1 = p["x0"], p["y0"], p["x1"], p["y1"], p["z0"], p["z1"]
            fy0, fy1 = P(0, y1, z1)[1], P(0, y1, z0)[1]
            tpy0 = P(0, y0, z1)[1]
            whole = np.zeros((H, W), np.float32)
            if z1 > z0:
                fm = mask(lambda d: d.polygon([P(x0, y1, z1), P(x1, y1, z1), P(x1, y1, z0), P(x0, y1, z0)], fill=255))
                v = np.clip((yy - fy0) / max(1.0, fy1 - fy0), 0, 1)
                light = (0.78 - 0.16 * v) * t
                # Contact darkening at the very bottom of the face
                light *= 1 - 0.25 * np.clip((v - 0.85) / 0.15, 0, 1) * (z0 < 0.01)
                paint(fm, c, light)
                whole = np.maximum(whole, fm)
            tm = mask(lambda d: d.polygon([P(x0, y0, z1), P(x1, y0, z1), P(x1, y1, z1), P(x0, y1, z1)], fill=255))
            u = np.clip((xx - x0 * T) / max(1.0, (x1 - x0) * T), 0, 1)
            v = np.clip((yy - tpy0) / max(1.0, fy0 - tpy0), 0, 1)
            light = (1.04 - 0.08 * u - 0.04 * v) * t
            if spec:
                light = light + spec * np.exp(-((u - 0.3) ** 2 / 0.02 + (v - 0.35) ** 2 / 0.05))
            paint(tm, c, light)
            whole = np.maximum(whole, tm)
            if z1 > z0 and (x1 - x0) > 0.06:
                edge = mask(lambda d: d.line([P(x0 + 0.01, y1, z1), P(x1 - 0.01, y1, z1)], fill=255,
                                             width=max(1, lw)))
                paint(edge * 0.6, c, np.full((H, W), 1.25, np.float32))
            if p["line"]:
                outline(whole)
                # Inner line where top meets front
                if z1 > z0:
                    seam = mask(lambda d: d.line([P(x0, y1, z1), P(x1, y1, z1)], fill=255, width=max(1, lw // 2)))
                    paint(seam * 0.5, (0.08, 0.07, 0.07), np.ones((H, W), np.float32))
        elif p["k"] == "cyl":
            cx, cy, r, z0, z1 = p["cx"], p["cy"], p["r"], p["z0"], p["z1"]
            bx0, by0 = P(cx - r, cy - r, z0)
            bx1, by1 = P(cx + r, cy + r, z0)
            tx0, ty0 = P(cx - r, cy - r, z1)
            tx1, ty1 = P(cx + r, cy + r, z1)
            body = mask(lambda d: (d.ellipse([bx0, by0, bx1, by1], fill=255),
                                   d.rectangle([tx0, (ty0 + ty1) / 2, tx1, (by0 + by1) / 2], fill=255)))
            u = np.clip((xx - tx0) / max(1.0, tx1 - tx0), 0, 1)
            # Round shading across the body: lit left of centre, dark at the right edge
            light = (0.45 + 0.5 * np.sin(np.pi * np.clip(u * 0.9 + 0.05, 0, 1)) - 0.15 * u) * t
            if spec:
                light = light + spec * np.exp(-((u - 0.3) ** 2) / 0.004)
            paint(body, c, light)
            top = mask(lambda d: d.ellipse([tx0, ty0, tx1, ty1], fill=255))
            paint(top, c, (1.02 - 0.1 * u) * t)
            if p["line"]:
                outline(np.maximum(body, top))
                ring = mask(lambda d: d.ellipse([tx0, ty0, tx1, ty1], outline=255, width=max(1, lw // 2)))
                paint(ring * 0.5, (0.08, 0.07, 0.07), np.ones((H, W), np.float32))
        else:
            cx, cy, r, z = p["cx"], p["cy"], p["r"], p["z"]
            x0, y0 = P(cx - r, cy - r, z)
            x1, y1 = P(cx + r, cy + r, z)
            bm = mask(lambda d: d.ellipse([x0, y0, x1, y1], fill=255))
            ddx = (xx - (x0 + x1) / 2 + (x1 - x0) * 0.15) / max(1.0, (x1 - x0) / 2)
            ddy = (yy - (y0 + y1) / 2 + (y1 - y0) * 0.15) / max(1.0, (y1 - y0) / 2)
            dd = np.sqrt(ddx ** 2 + ddy ** 2)
            light = np.clip(1.15 - 0.55 * dd, 0.45, 1.2) * t
            paint(bm, c, light)
            if p["line"]:
                outline(bm, 0.7)
    out = np.dstack([np.clip(rgb, 0, 1) * 255, alpha * 255]).astype(np.uint8)
    img = Image.fromarray(out, "RGBA").resize((int(w * TILE), int((h + TOP) * TILE)), Image.LANCZOS)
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
            B(0.2, 0.32, 0.8, 0.82, 0.3, 0.38, seat, m="fabric"),
            B(0.24, 0.18, 0.76, 0.3, 0.38, 0.88, seat, m="fabric"),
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
          B(0.3, 0.56, 0.7, 0.58, z + 0.08, z + 0.37, screen, m="glass"),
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
            B(0.14, 0.14, 0.86, 1.86, 0.25, 0.38, (0.78, 0.77, 0.72), m="fabric"),           # mattress
            B(0.2, 0.18, 0.8, 0.46, 0.38, 0.5, (0.95, 0.95, 0.92), m="fabric"),               # pillow
            B(0.12, 0.62, 0.88, 1.88, 0.38, 0.44, (0.4, 0.44, 0.34), m="fabric"),             # blanket
            B(0.12, 0.62, 0.88, 0.72, 0.44, 0.46, (0.92, 0.92, 0.88), m="fabric")]            # folded sheet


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
    p = [C(0.5, 0.55, 0.22, 0.0, 0.35, (0.66, 0.36, 0.22), m="paint"), C(0.5, 0.55, 0.18, 0.35, 0.36, (0.25, 0.17, 0.1))]
    for cx, cy, r, z in [(0.5, 0.5, 0.2, 0.62), (0.32, 0.55, 0.15, 0.52), (0.68, 0.56, 0.15, 0.52),
                         (0.42, 0.38, 0.14, 0.78), (0.6, 0.42, 0.13, 0.8), (0.5, 0.62, 0.13, 0.48)]:
        p.append(Ball(cx, cy, r, z, (0.25, 0.55, 0.22)))
    return p


def vending(on):
    red = (0.72, 0.13, 0.11)
    glass = (0.75, 0.88, 1.0) if on else (0.2, 0.24, 0.28)
    p = [B(0.08, 0.2, 0.92, 0.85, 0, 1.35, red),
         B(0.14, 0.85, 0.62, 0.86, 0.35, 1.25, glass, m="glass")]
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
        p += [C(cx, 0.5, 0.07, z, z + 0.18, (0.82, 0.9, 0.95), m="glass"), C(cx, 0.5, 0.055, z, z + 0.1, col, line=False, m="glass")]
    return p


def crate():
    p = [B(0.12, 0.2, 0.88, 0.85, 0, 0.62, (0.72, 0.56, 0.34), m="wood")]
    for z in (0.05, 0.27, 0.49):
        p.append(B(0.12, 0.85, 0.88, 0.86, z, z + 0.08, (0.55, 0.4, 0.22)))
    p += [B(0.12, 0.85, 0.2, 0.86, 0.0, 0.62, (0.55, 0.4, 0.22)), B(0.8, 0.85, 0.88, 0.86, 0.0, 0.62, (0.55, 0.4, 0.22))]
    p += [B(0.12, 0.2, 0.88, 0.3, 0.62, 0.63, (0.55, 0.4, 0.22)), B(0.12, 0.75, 0.88, 0.85, 0.62, 0.63, (0.55, 0.4, 0.22))]
    return p


def sofa():
    leather = (0.46, 0.27, 0.17)
    dark = (0.36, 0.2, 0.12)
    return [B(0.05, 0.12, 1.95, 0.9, 0, 0.28, dark, m="leather"),
            B(0.05, 0.1, 1.95, 0.35, 0.28, 0.75, dark, m="leather"),
            B(0.05, 0.3, 0.25, 0.9, 0.28, 0.52, dark, m="leather"), B(1.75, 0.3, 1.95, 0.9, 0.28, 0.52, dark, m="leather"),
            B(0.27, 0.35, 0.99, 0.88, 0.28, 0.4, leather, m="leather"), B(1.01, 0.35, 1.73, 0.88, 0.28, 0.4, leather, m="leather")]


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
            p.append(B(x, 0.32, min(x + wdt, 1.85), 0.8, z + 0.04, z + 0.04 + hgt, col, m="card"))
            x += wdt + 0.04
    return p


def med_bed():
    frame = (0.86, 0.87, 0.88)
    return [B(0.1, 0.06, 0.9, 0.14, 0, 0.8, frame), B(0.1, 1.86, 0.9, 1.94, 0, 0.55, frame),
            B(0.12, 0.12, 0.88, 1.88, 0.2, 0.32, frame),
            B(0.15, 0.14, 0.85, 1.86, 0.32, 0.44, (0.66, 0.78, 0.74), m="fabric"),
            B(0.22, 0.18, 0.78, 0.45, 0.44, 0.56, (0.96, 0.97, 0.97), m="fabric"),
            B(0.13, 0.62, 0.87, 1.88, 0.44, 0.49, (0.56, 0.72, 0.66), m="fabric"),
            B(0.06, 0.7, 0.1, 1.4, 0.32, 0.6, STEEL), B(0.9, 0.7, 0.94, 1.4, 0.32, 0.6, STEEL),
            C(0.92, 0.12, 0.03, 0.0, 1.5, STEEL), B(0.84, 0.08, 0.98, 0.14, 1.15, 1.42, (0.85, 0.92, 0.97))]


def console(on):
    body = (0.24, 0.25, 0.27)
    screen = (0.45, 0.65, 0.85) if on else (0.06, 0.07, 0.08)
    p = [B(0.04, 0.2, 1.96, 0.9, 0, 0.45, body), B(0.02, 0.15, 1.98, 0.92, 0.45, 0.5, (0.3, 0.31, 0.33))]
    for cx in (0.45, 1.0, 1.55):
        p += [B(cx - 0.24, 0.18, cx + 0.24, 0.38, 0.5, 0.95, BLACK), B(cx - 0.2, 0.38, cx + 0.2, 0.39, 0.55, 0.9, screen, m="glass")]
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
            C(0.5, 0.55, 0.2, 0.72, 1.12, (0.5, 0.72, 0.92), m="glass"), C(0.5, 0.55, 0.08, 1.12, 1.17, (0.4, 0.62, 0.85))]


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


def med_cabinet():
    # White wall cabinet with a red cross, glass upper doors showing supplies
    body = (0.9, 0.91, 0.9)
    p = [B(0.12, 0.25, 0.88, 0.75, 0, 1.25, body),
         B(0.14, 0.75, 0.86, 0.77, 0.62, 1.2, (0.72, 0.82, 0.88), m="glass")]
    for z, cols in [(0.7, [(0.85, 0.3, 0.25), (0.95, 0.95, 0.9), (0.3, 0.55, 0.85)]), (0.95, [(0.95, 0.8, 0.3), (0.95, 0.95, 0.9), (0.6, 0.8, 0.5)])]:
        for k, col in enumerate(cols):
            x = 0.2 + k * 0.22
            p.append(B(x, 0.5, x + 0.16, 0.72, z, z + 0.16, col, line=False))
    p += [B(0.14, 0.75, 0.86, 0.76, 0.05, 0.58, body), B(0.48, 0.76, 0.52, 0.77, 0.2, 0.42, STEEL_D, line=False)]
    p += [B(0.44, 0.76, 0.56, 0.77, 0.95, 1.1, (0.85, 0.12, 0.1), line=False),
          B(0.38, 0.76, 0.62, 0.77, 0.99, 1.06, (0.85, 0.12, 0.1), line=False)]
    return p


def operating_table(on):
    # Steel table on a central column, green padding, a big surgical lamp on an arm
    pad = (0.38, 0.62, 0.55)
    lamp = (1.0, 0.96, 0.82) if on else (0.55, 0.56, 0.55)
    p = [C(0.5, 1.0, 0.16, 0, 0.45, STEEL_D), B(0.15, 0.25, 0.85, 1.8, 0.45, 0.55, STEEL),
         B(0.18, 0.28, 0.82, 1.77, 0.55, 0.64, pad, m="fabric"), B(0.3, 0.3, 0.7, 0.5, 0.64, 0.7, pad, m="fabric"),
         B(0.05, 1.0, 0.15, 1.1, 0.4, 0.6, STEEL), B(0.85, 1.0, 0.95, 1.1, 0.4, 0.6, STEEL)]
    # Instrument tray on a stand
    p += [C(0.92, 1.75, 0.03, 0, 0.75, STEEL), B(0.75, 1.62, 0.98, 1.9, 0.75, 0.78, STEEL)]
    for k in range(4):
        p.append(B(0.79 + k * 0.045, 1.67, 0.81 + k * 0.045, 1.85, 0.78, 0.8, (0.85, 0.87, 0.9), line=False))
    # Lamp arm and the round light head over the table
    p += [C(0.08, 0.12, 0.04, 0, 1.6, STEEL_D), B(0.06, 0.1, 0.55, 0.16, 1.55, 1.6, STEEL_D),
          C(0.5, 0.6, 0.24, 1.25, 1.4, (0.82, 0.84, 0.85)), C(0.5, 0.6, 0.18, 1.24, 1.25, lamp, line=False, m="glass")]
    return p


def xray(on):
    # X-ray scanner: a patient table with a C-arm and a lightbox on a stand
    body = (0.88, 0.89, 0.88)
    screen = (0.55, 0.75, 0.95) if on else (0.12, 0.14, 0.16)
    p = [B(0.08, 0.3, 1.45, 0.85, 0, 0.42, (0.7, 0.72, 0.74)), B(0.05, 0.28, 1.5, 0.88, 0.42, 0.5, body),
         B(0.1, 0.32, 1.45, 0.84, 0.5, 0.54, (0.3, 0.45, 0.6), m="fabric")]
    # C-arm
    p += [B(1.55, 0.25, 1.95, 0.9, 0, 0.35, body), B(1.6, 0.45, 1.75, 0.7, 0.35, 1.45, body),
          B(0.55, 0.45, 1.75, 0.7, 1.35, 1.5, body), B(0.55, 0.45, 0.75, 0.7, 0.95, 1.35, (0.3, 0.32, 0.35)),
          B(1.62, 0.7, 1.73, 0.71, 0.9, 1.05, (0.95, 0.75, 0.15), line=False)]
    # Lightbox with a film on it
    p += [B(1.75, 0.05, 1.95, 0.2, 0.9, 1.45, (0.25, 0.26, 0.28)),
          B(1.77, 0.2, 1.93, 0.21, 0.95, 1.4, screen, m="glass")]
    return p


def workbench():
    # Heavy steel bench: wooden top, vice, toolbox, parts, a pegboard at the back
    top = 0.46
    p = [B(0.05, 0.2, 1.95, 0.88, 0, top, (0.34, 0.37, 0.4)),
         B(0.03, 0.18, 1.97, 0.9, top, top + 0.06, WOOD_D, m="wood")]
    for x in (0.12, 0.75, 1.38):
        p.append(B(x, 0.88, x + 0.5, 0.89, 0.06, top - 0.06, (0.4, 0.43, 0.46)))
        p.append(B(x + 0.2, 0.89, x + 0.3, 0.91, top - 0.14, top - 0.1, STEEL))
    z = top + 0.06
    p += [B(0.12, 0.3, 0.42, 0.55, z, z + 0.12, (0.2, 0.3, 0.6)), B(0.2, 0.25, 0.34, 0.3, z + 0.02, z + 0.1, STEEL),
          B(0.6, 0.35, 1.0, 0.65, z, z + 0.2, (0.8, 0.15, 0.1)), B(0.6, 0.35, 1.0, 0.65, z + 0.2, z + 0.23, (0.65, 0.12, 0.08)),
          B(0.76, 0.45, 0.84, 0.55, z + 0.23, z + 0.27, BLACK)]                         # vice, red toolbox
    p += [C(1.25, 0.5, 0.06, z, z + 0.08, STEEL), C(1.4, 0.6, 0.05, z, z + 0.1, (0.7, 0.55, 0.2)),
          B(1.5, 0.35, 1.85, 0.5, z, z + 0.02, STEEL_D), B(1.55, 0.6, 1.8, 0.75, z, z + 0.05, (0.2, 0.2, 0.22))]
    p += [B(0.05, 0.1, 1.95, 0.18, z, z + 0.9, (0.62, 0.5, 0.36), m="wood")]          # pegboard
    for k, col in enumerate([STEEL, (0.8, 0.15, 0.1), STEEL, (0.9, 0.7, 0.1), STEEL, STEEL_D]):
        x = 0.2 + k * 0.28
        p.append(B(x, 0.18, x + 0.06, 0.19, z + 0.25, z + 0.7, col, line=False))
    return p


def tool_rack():
    # Free-standing pegboard rack with tools and a coil of cable
    p = [B(0.1, 0.4, 0.9, 0.55, 0, 0.05, STEEL_D), B(0.12, 0.42, 0.88, 0.5, 0.05, 1.45, (0.62, 0.5, 0.36), m="wood"),
         B(0.1, 0.4, 0.15, 0.55, 0, 1.5, STEEL_D), B(0.85, 0.4, 0.9, 0.55, 0, 1.5, STEEL_D)]
    for k, col in enumerate([STEEL, (0.85, 0.15, 0.1), STEEL, (0.95, 0.72, 0.1)]):
        x = 0.2 + k * 0.17
        p.append(B(x, 0.5, x + 0.05, 0.52, 0.75, 1.25, col, line=False))
    p += [C(0.5, 0.56, 0.14, 0.3, 0.38, (0.15, 0.15, 0.16)), C(0.5, 0.56, 0.08, 0.3, 0.385, (0.62, 0.5, 0.36), line=False),
          B(0.2, 0.5, 0.8, 0.62, 0.05, 0.25, (0.75, 0.75, 0.72), m="card")]
    return p



def tesla_gate(on):
    # Tesla Gate across a 3-wide corridor. Grated deck with hazard edges and a cable trench
    # between two heavy pylons. Each pylon: a ribbed base with a capacitor bank, a steel
    # tower with vent panels, warning chevrons and a status light, a column of ceramic
    # insulators and an amber beacon on top, and a copper discharge horn (wound coil and a
    # polished ball electrode) reaching into the gap.
    cu, cu_d = (0.8, 0.47, 0.22), (0.55, 0.3, 0.14)
    tip = (0.66, 0.86, 1.0) if on else (0.62, 0.64, 0.68)
    ylw = (0.95, 0.75, 0.1)
    p = [B(0.0, 0.2, 3.0, 0.8, 0, 0.03, (0.18, 0.19, 0.2)),
         B(0.42, 0.28, 2.58, 0.72, 0.03, 0.04, (0.1, 0.1, 0.11))]
    for k in range(15):                                     # deck grating
        x = 0.47 + k * 0.14
        p.append(B(x, 0.29, x + 0.045, 0.71, 0.04, 0.05, (0.34, 0.35, 0.37), line=False))
    p.append(B(0.42, 0.47, 2.58, 0.53, 0.04, 0.06, (0.12, 0.12, 0.13), line=False))   # cable trench cover
    for y0 in (0.2, 0.76):                                  # hazard edges
        for k in range(15):
            x = 0.04 + k * 0.2
            p.append(B(x, y0, x + 0.1, y0 + 0.04, 0.03, 0.04, ylw, line=False))
    for sx in (0, 1):
        x0 = 0.0 if sx == 0 else 2.58
        x1 = x0 + 0.42
        cx = (x0 + x1) / 2
        inward = 1 if sx == 0 else -1
        face = x1 if sx == 0 else x0                        # side facing the gap
        # Ribbed base and capacitor cans on the outer side
        p += [B(x0, 0.08, x1, 0.92, 0, 0.16, (0.22, 0.23, 0.25)),
              B(x0 + 0.02, 0.1, x1 - 0.02, 0.9, 0.16, 0.2, (0.3, 0.31, 0.33))]
        for k in range(4):
            y = 0.14 + k * 0.2
            p.append(B(x0 - 0.0, y, x1, y + 0.03, 0.02, 0.15, (0.15, 0.15, 0.16), line=False))
        for k, y in enumerate((0.2, 0.42, 0.64)):
            ccx = x0 + 0.1 if sx == 0 else x1 - 0.1
            p += [C(ccx, y + 0.08, 0.07, 0.2, 0.42, (0.2, 0.32, 0.6), m="metal"),
                  C(ccx, y + 0.08, 0.07, 0.42, 0.45, STEEL)]
        # Tower
        tx0, tx1 = x0 + 0.08, x1 - 0.08
        p += [B(tx0, 0.2, tx1, 0.8, 0.2, 1.62, (0.34, 0.36, 0.38), m="metal"),
              B(tx0 - 0.02, 0.18, tx1 + 0.02, 0.82, 1.62, 1.7, (0.22, 0.23, 0.25))]
        for k in range(3):                                  # vent panels on the front
            z = 0.55 + k * 0.28
            p.append(B(tx0 + 0.03, 0.8, tx1 - 0.03, 0.81, z, z + 0.2, (0.2, 0.21, 0.22), line=False))
            for j in range(4):
                p.append(B(tx0 + 0.05, 0.81, tx1 - 0.05, 0.815, z + 0.03 + j * 0.045, z + 0.05 + j * 0.045,
                           (0.42, 0.44, 0.46), line=False))
        for k in range(3):                                  # chevrons low on the front
            z = 0.24 + k * 0.09
            p.append(B(tx0 + 0.02, 0.8, tx1 - 0.02, 0.812, z, z + 0.045, ylw if k % 2 == 0 else (0.1, 0.1, 0.1),
                       line=False))
        p.append(B(cx - 0.04, 0.81, cx + 0.04, 0.82, 1.45, 1.53, (0.2, 0.95, 0.35) if on else (0.25, 0.3, 0.25),
                   line=False))                                                     # status light
        # Insulator column and beacon
        for k in range(5):
            z = 1.7 + k * 0.065
            p += [C(cx, 0.5, 0.13, z, z + 0.025, (0.9, 0.88, 0.82)), C(cx, 0.5, 0.085, z + 0.025, z + 0.065,
                                                                       (0.74, 0.72, 0.67))]
        p += [C(cx, 0.5, 0.06, 2.02, 2.06, STEEL_D), C(cx, 0.5, 0.05, 2.06, 2.14,
                                                         (1.0, 0.7, 0.15) if on else (0.6, 0.45, 0.2))]
        # Discharge horn: copper arm with a wound coil and a ball electrode
        h0, h1 = (face, face + 0.12) if sx == 0 else (face - 0.12, face)
        p += [B(h0 - 0.06 * inward, 0.38, h1 + 0.0, 0.62, 0.8, 1.2, (0.22, 0.23, 0.25))]
        for k in range(6):
            z = 0.83 + k * 0.06
            p.append(B(h0, 0.4, h1, 0.6, z, z + 0.035, cu if k % 2 == 0 else cu_d, m="metal"))
        bx = h1 + 0.05 if sx == 0 else h0 - 0.05
        p += [C(bx, 0.5, 0.07, 0.93, 1.07, tip, m="metal")]
    return p


ITEMS = [("desk", 2, 1, desk, False), ("chair", 1, 1, chair, False), ("table", 2, 2, table, False),
         ("computer", 1, 1, computer, True), ("cabinet", 1, 1, cabinet, False), ("bed", 1, 2, bed, False),
         ("locker", 1, 1, locker, False), ("server", 1, 1, server, True), ("plant", 1, 1, plant, False),
         ("vending", 1, 1, vending, True), ("lab_bench", 2, 1, lab_bench, False), ("crate", 1, 1, crate, False),
         ("sofa", 2, 1, sofa, False), ("toilet", 1, 1, toilet, False), ("shelf", 2, 1, shelf, False),
         ("med_bed", 1, 2, med_bed, False), ("console", 2, 1, console, True), ("cooler", 1, 1, cooler, False),
         ("barrel", 1, 1, barrel, False), ("box106", 2, 2, box106, False),
         ("med_cabinet", 1, 1, med_cabinet, False), ("operating_table", 1, 2, operating_table, True),
         ("xray", 2, 1, xray, True), ("workbench", 2, 1, workbench, False), ("tool_rack", 1, 1, tool_rack, False),
         ("tesla_gate", 3, 1, tesla_gate, True)]

if __name__ == "__main__":
    import sys
    only = sys.argv[1:]
    for name, w, h, fn, on in ITEMS:
        if only and name not in only:
            continue
        build(name, w, h, fn, on)
