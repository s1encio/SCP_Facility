#!/usr/bin/env python3
"""Generates the personnel sprites in assets/people/.

    python3 tools/gen_people.py

Extremely simplified colony-sim characters: a rounded bell-shaped body with no
arms, a big round head sitting on top, dot eyes, a thick black outline and flat
colours. Three directions per character: s (front), n (back) and e (side); the
game mirrors e for west.

Files: <role>_<variant>_<dir>.png, 128x128, feet at about 93% of the height.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "people")
TILE = 128
K = 4
S = TILE * K
INK = (14, 12, 12)
OUT_W = 0.034          # outline width in tiles (thick, like a marker)
VARIANTS = 4

SKIN = [(246, 206, 178), (214, 158, 120), (160, 104, 70), (96, 62, 44)]
HAIR = [(40, 30, 26), (126, 72, 38), (218, 186, 120), (170, 170, 168), (150, 50, 30)]


def P(x, y):
    return (x * S, y * S)


class Fig:
    def __init__(self):
        self.img = np.zeros((S, S, 4), np.float32)

    def mask(self, fn):
        m = Image.new("L", (S, S), 0)
        fn(ImageDraw.Draw(m))
        return np.asarray(m, np.float32) / 255.0

    def part(self, fn, colour, outline=True, clip=None):
        m = fn if isinstance(fn, np.ndarray) else self.mask(fn)
        if clip is not None:
            m = m * clip
        if m.max() <= 0:
            return m
        if outline:
            r = int(OUT_W * S)
            dil = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(r * 2 + 1)),
                             np.float32) / 255.0
            self._paint(dil, INK)
        self._paint(m, colour)
        return m

    def ink(self, fn, colour=INK):
        return self.part(fn, colour, outline=False)

    def _paint(self, m, colour):
        a = m[..., None]
        self.img[..., :3] = self.img[..., :3] * (1 - a) + np.asarray(colour, np.float32) * a
        self.img[..., 3] = np.maximum(self.img[..., 3], m * 255)

    def save(self, name):
        os.makedirs(OUT, exist_ok=True)
        img = Image.fromarray(np.clip(self.img, 0, 255).astype(np.uint8), "RGBA")
        img.resize((TILE, TILE), Image.LANCZOS).save(os.path.join(OUT, name + ".png"))


def ell(cx, cy, rx, ry=None):
    ry = rx if ry is None else ry
    return lambda d: d.ellipse([P(cx - rx, cy - ry), P(cx + rx, cy + ry)], fill=255)


def rrect(x0, y0, x1, y1, r):
    return lambda d: d.rounded_rectangle([P(x0, y0), P(x1, y1)], radius=r * S, fill=255)


def poly(pts):
    return lambda d: d.polygon([P(*p) for p in pts], fill=255)


def line(pts, w):
    return lambda d: d.line([P(*p) for p in pts], fill=255, width=max(1, int(w * S)), joint="curve")


def lighter(c, f=1.18):
    return tuple(min(255, int(v * f + 10)) for v in c)


def darker(c, f=0.78):
    return tuple(int(v * f) for v in c)


# ---------------------------------------------------------------- the figure

HX, HY, HR = 0.5, 0.25, 0.165         # head
BODY_TOP, BODY_BOT = 0.38, 0.95


def body_mask(f, view):
    """Bell shape: narrow rounded shoulders widening to a flat, rounded base."""
    w = 0.3 if view != "e" else 0.24          # half width at the base
    top = 0.2 if view != "e" else 0.17        # half width at the shoulders
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    t = np.clip((yy - (BODY_TOP + 0.1)) / (BODY_BOT - BODY_TOP - 0.1), 0, 1)
    half = top + (w - top) * (1 - (1 - t) ** 1.8)               # flares out toward the bottom
    m = ((np.abs(xx - 0.5) < half) & (yy > BODY_TOP + 0.1) & (yy < BODY_BOT)).astype(np.float32)
    m = np.maximum(m, f.mask(ell(0.5, BODY_TOP + 0.12, top, 0.12)))
    # Round the bottom corners
    corner = f.mask(rrect(0.5 - w - 0.01, BODY_TOP, 0.5 + w + 0.01, BODY_BOT, 0.09))
    m = m * corner
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)),
                      np.float32) / 255.0


def body(f, colour, view):
    return f.part(body_mask(f, view), colour)


def head(f, skin, view):
    f.part(ell(HX, HY, HR), skin)


def eyes(f, view, glasses=False):
    if view == "s":
        for sx in (-1, 1):
            f.ink(ell(HX + sx * 0.065, HY + 0.02, 0.022, 0.026))
        if glasses:
            for sx in (-1, 1):
                f.ink(lambda d, sx=sx: d.rounded_rectangle([P(HX + sx * 0.065 - 0.05, HY - 0.025),
                                                            P(HX + sx * 0.065 + 0.05, HY + 0.06)],
                                                           radius=0.02 * S, outline=255, width=int(0.016 * S)))
            f.ink(line([(HX - 0.02, HY + 0.005), (HX + 0.02, HY + 0.005)], 0.014))
    elif view == "e":
        f.ink(ell(HX + 0.1, HY + 0.02, 0.022, 0.026))
        if glasses:
            f.ink(lambda d: d.rounded_rectangle([P(HX + 0.05, HY - 0.025), P(HX + 0.16, HY + 0.06)],
                                                radius=0.02 * S, outline=255, width=int(0.016 * S)))
            f.ink(line([(HX + 0.05, HY + 0.0), (HX - 0.06, HY - 0.01)], 0.012))


def beard(f, colour, view):
    if view == "s":
        f.part(lambda d: d.chord([P(HX - HR, HY - HR * 0.6), P(HX + HR, HY + HR)], 20, 160, fill=255), colour,
               outline=False, clip=f.mask(ell(HX, HY, HR)))
        f.ink(rrect(HX - 0.04, HY + 0.085, HX + 0.04, HY + 0.11, 0.01), (120, 60, 50))
    elif view == "e":
        # Jawline beard on the front half of the face
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
        jaw = f.mask(ell(HX, HY, HR)) * (yy > HY + 0.06) * (xx > HX - 0.02)
        f.part(jaw.astype(np.float32), colour, outline=False)


def hair(f, colour, style, view):
    """0 short, 1 side part, 2 long, 3 bald, 4 bun, 5 big curls."""
    hm = f.mask(ell(HX, HY, HR))
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    if style == 3:
        return
    if style == 5:
        f.part(ell(HX, HY - 0.03, HR + 0.06, HR + 0.045), colour)
        if view != "n":
            head(f, f._skin, view)
            f.part(ell(HX, HY - 0.1, HR + 0.04, 0.09), colour, outline=False, clip=f.mask(ell(HX, HY - 0.03, HR + 0.06,
                                                                                             HR + 0.045)))
        return
    if style == 2:
        f.part(rrect(HX - HR - 0.025, HY - 0.06, HX + HR + 0.025, HY + 0.17, 0.08), colour)
        head(f, f._skin, view) if view != "n" else None
    if style == 4:
        bun_x = HX if view != "e" else HX - 0.13
        f.part(ell(bun_x, HY - HR - 0.02, 0.075), colour)
        head(f, f._skin, view) if view == "s" else None
    if view == "n":
        f.part(hm * (yy < HY + 0.1), colour, outline=False)
        return
    if view == "e":
        line_y = HY - 0.05 + np.clip((HX + 0.02 - xx) / HR, 0, 1) * 0.16
        f.part(hm * (yy < line_y), colour, outline=False)
        return
    if style == 1:
        edge = HY - 0.06 - (xx - HX) * 0.35
        f.part(hm * (yy < edge), colour, outline=False)
    else:
        edge = HY - 0.065 + np.abs(xx - HX) * 0.35
        f.part(hm * (yy < edge), colour, outline=False)


def person(role_fn, v, view):
    f = Fig()
    rng = np.random.default_rng(1000 + v * 7 + hash(role_fn.__name__) % 97)
    skin = SKIN[v % len(SKIN)]
    f._skin = skin
    role_fn(f, v, view, skin, rng)
    return f


# ---------------------------------------------------------------- roles

def dclass(f, v, view, skin, rng):
    orange = (247, 150, 40)
    body(f, orange, view)
    if view != "e":
        f.ink(line([(0.5, BODY_TOP + 0.08), (0.5, BODY_BOT - 0.02)], 0.03), lighter(orange))   # jumpsuit seam
    if view == "s":
        f.ink(poly([(0.42, BODY_TOP + 0.02), (0.5, BODY_TOP + 0.09), (0.58, BODY_TOP + 0.02)]), darker(orange))
    head(f, skin, view)
    styles = [3, 0, 5, 0]
    hair(f, HAIR[[0, 1, 0, 2][v]], styles[v], view)
    if v == 0:
        beard(f, HAIR[0], view)
    eyes(f, view)


def researcher(f, v, view, skin, rng):
    coat = (240, 240, 236)
    body(f, coat, view)
    if view == "s":
        f.ink(poly([(0.42, BODY_TOP + 0.03), (0.58, BODY_TOP + 0.03), (0.5, BODY_TOP + 0.2)]), (150, 190, 230))
        f.ink(poly([(0.49, BODY_TOP + 0.05), (0.51, BODY_TOP + 0.05), (0.52, BODY_TOP + 0.17), (0.5, BODY_TOP + 0.2),
                    (0.48, BODY_TOP + 0.17)]), (190, 40, 40))
        f.ink(line([(0.43, BODY_TOP + 0.03), (0.5, BODY_TOP + 0.22), (0.57, BODY_TOP + 0.03)], 0.02))
        f.ink(line([(0.5, BODY_TOP + 0.22), (0.5, BODY_BOT - 0.02)], 0.018), (190, 190, 186))
    elif view == "e":
        f.ink(line([(0.62, BODY_TOP + 0.06), (0.7, BODY_TOP + 0.25)], 0.018), (190, 190, 186))
    head(f, skin, view)
    hair(f, HAIR[[1, 3, 0, 2][v]], [1, 3, 4, 2][v], view)
    eyes(f, view, glasses=v in (0, 1))


def janitor(f, v, view, skin, rng):
    shirt = (190, 190, 180)
    overall = (60, 120, 150)
    body(f, shirt, view)
    bm = body_mask(f, view)
    yy = np.mgrid[0:S, 0:S][0].astype(np.float32) / S
    f.part(bm * (yy > BODY_TOP + 0.2), overall, outline=False)
    if view != "e":
        for sx in (-1, 1):
            f.ink(line([(0.5 + sx * 0.12, BODY_TOP + 0.08), (0.5 + sx * 0.12, BODY_TOP + 0.22)], 0.035), overall)
        f.ink(line([(0.2, BODY_TOP + 0.2), (0.8, BODY_TOP + 0.2)], 0.012), darker(overall))
    head(f, skin, view)
    hair(f, HAIR[[0, 2, 1, 0][v]], 0, view)
    if v == 2:
        beard(f, HAIR[1], view)
    eyes(f, view)
    # Cap with a brim
    cap = (40, 90, 130)
    hm = f.mask(ell(HX, HY, HR + 0.012))
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    f.part(hm * (yy < HY - 0.045), cap)
    if view == "s":
        f.part(rrect(HX - HR - 0.01, HY - 0.07, HX + HR + 0.01, HY - 0.035, 0.015), darker(cap))
    elif view == "e":
        f.part(rrect(HX, HY - 0.07, HX + HR + 0.09, HY - 0.035, 0.015), darker(cap))


def guard(f, v, view, skin, rng):
    navy = (40, 58, 84)
    body(f, navy, view)
    if view == "s":
        f.ink(poly([(0.42, BODY_TOP + 0.03), (0.58, BODY_TOP + 0.03), (0.5, BODY_TOP + 0.17)]), (235, 235, 230))
        f.ink(poly([(0.49, BODY_TOP + 0.05), (0.51, BODY_TOP + 0.05), (0.52, BODY_TOP + 0.15), (0.5, BODY_TOP + 0.17),
                    (0.48, BODY_TOP + 0.15)]), (20, 20, 24))
        f.ink(rrect(0.58, BODY_TOP + 0.13, 0.66, BODY_TOP + 0.17, 0.008), (220, 190, 90))          # badge
    f.ink(rrect(0.2 if view != "e" else 0.26, BODY_TOP + 0.36, 0.8 if view != "e" else 0.74, BODY_TOP + 0.39, 0.01),
          (20, 20, 22))                                                                          # belt
    head(f, skin, view)
    hair(f, HAIR[[0, 1, 0, 2][v]], [0, 1, 3, 2][v], view)
    if v == 3:
        beard(f, HAIR[0], view)
    eyes(f, view)
    # Peaked cap
    cap = (30, 42, 60)
    hm = f.mask(ell(HX, HY, HR + 0.02))
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    crown = f.mask(rrect(HX - HR - 0.02, HY - HR - 0.05, HX + HR + 0.02, HY - 0.05, 0.05))
    f.part(np.maximum(crown, hm * (yy < HY - 0.05)), cap)
    if view == "s":
        f.part(rrect(HX - HR + 0.02, HY - 0.075, HX + HR - 0.02, HY - 0.035, 0.02), (16, 18, 22))
        f.ink(poly([(HX - 0.03, HY - HR - 0.01), (HX + 0.03, HY - HR - 0.01), (HX, HY - HR + 0.05)]),
              (220, 220, 215))
    elif view == "e":
        f.part(rrect(HX + 0.02, HY - 0.075, HX + HR + 0.08, HY - 0.04, 0.02), (16, 18, 22))
    # Baton in a hand at the side (front and side views)
    if view != "n":
        hx = 0.82 if view == "s" else 0.7
        f.part(rrect(hx - 0.02, BODY_TOP + 0.02, hx + 0.02, BODY_TOP + 0.28, 0.01), (25, 25, 28))
        f.part(ell(hx, BODY_TOP + 0.22, 0.05), skin)


ROLES = {"dclass": dclass, "researcher": researcher, "janitor": janitor, "guard": guard}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for old in os.listdir(OUT):
        if old.endswith(".png"):
            os.remove(os.path.join(OUT, old))
    for name, fn in ROLES.items():
        for v in range(VARIANTS):
            for view in ("s", "n", "e"):
                person(fn, v, view).save("%s_%d_%s" % (name, v, view))
        print("wrote", name)
