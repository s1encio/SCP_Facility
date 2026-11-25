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

    def part(self, fn, colour, outline=True, clip=None, tex=None):
        """tex: None (flat), "cloth", "skin", "hair", "hard" (helmets, plastic, metal)."""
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
        if tex is None:
            self._paint(m, colour)
            return m
        self._paint(m, _textured(m, colour, tex))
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

_NOISE = {}


def _noise(beta, seed, ax=1.0, ay=1.0):
    key = (beta, seed, ax, ay)
    if key not in _NOISE:
        import sys
        sys.path.insert(0, os.path.dirname(__file__))
        from gen_textures import noise
        _NOISE[key] = noise(S, S, beta, seed, ax, ay).astype(np.float32)
    return _NOISE[key]


def _textured(m, colour, tex):
    """Colour field for a part: light from the top-left across the part, a darker
    rim along its lower-right edge, and a surface grain that suits the material."""
    ys, xs = np.nonzero(m > 0.5)
    if len(xs) == 0:
        return np.broadcast_to(np.asarray(colour, np.float32), (S, S, 3))
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    u = np.clip((xx - x0) / max(1, x1 - x0), 0, 1)
    v = np.clip((yy - y0) / max(1, y1 - y0), 0, 1)
    light = 1.1 - 0.2 * (0.55 * u + 0.45 * v)
    # Rim shade: a soft band inside the lower-right outline
    k = int(0.045 * S)
    inner = np.roll(np.roll(m, -k, 0), -k, 1)
    rim = np.clip(m - inner, 0, 1)
    rim = np.asarray(Image.fromarray((rim * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)),
                     np.float32) / 255.0
    light *= 1 - 0.2 * rim
    if tex == "cloth":
        grain = (_noise(0.6, 11) - 0.5) * 0.07 + (_noise(1.6, 12, 1.0, 6.0) - 0.5) * 0.12   # weave + folds
        light *= 1 + grain
    elif tex == "hair":
        light *= 1 + (_noise(1.0, 13, 1.0, 10.0) - 0.5) * 0.25
    elif tex == "skin":
        light *= 1 + (_noise(2.6, 14) - 0.5) * 0.05
    elif tex == "hard":
        # Glossy: a highlight near the top-left
        hl = np.exp(-(((u - 0.32) / 0.22) ** 2 + ((v - 0.25) / 0.18) ** 2))
        light = light + 0.35 * hl
    c = np.asarray(colour, np.float32)[None, None, :] * light[..., None]
    return np.clip(c, 0, 255)


_LOGO = None


def emblem(f, cx, cy, size, colour=(40, 30, 20)):
    """The foundation emblem printed on a shirt (from assets/logo.png)."""
    global _LOGO
    if _LOGO is None:
        path = os.path.join(os.path.dirname(__file__), "..", "assets", "logo.png")
        _LOGO = Image.open(path).convert("RGBA")
    px = int(size * S)
    lg = _LOGO.resize((px, int(px * _LOGO.height / _LOGO.width)), Image.LANCZOS)
    a = np.asarray(lg, np.float32)
    # The logo is light on transparent: use its alpha as the print
    alpha = a[..., 3] / 255.0
    m = np.zeros((S, S), np.float32)
    ox, oy = int(cx * S - px / 2), int(cy * S - lg.height / 2)
    m[oy:oy + lg.height, ox:ox + lg.width] = alpha
    f._paint(m * 0.85, colour)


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
    f.part(ell(HX, HY, HR), skin, tex="skin")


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
        # Stubbly jaw along the lower edge of the face
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
        face_m = f.mask(ell(HX, HY, HR))
        inner = f.mask(ell(HX + 0.01, HY - 0.03, HR - 0.02, HR - 0.03))
        jaw = face_m * (1 - inner) * (yy > HY + 0.02) * (xx > HX - 0.06)
        f.part(jaw.astype(np.float32), colour, outline=False, tex="hair")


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
        f.part(hm * (yy < HY + 0.1), colour, outline=False, tex="hair")
        return
    if view == "e":
        line_y = HY - 0.05 + np.clip((HX + 0.02 - xx) / HR, 0, 1) * 0.16
        f.part(hm * (yy < line_y), colour, outline=False, tex="hair")
        return
    if style == 1:
        edge = HY - 0.06 - (xx - HX) * 0.35
        f.part(hm * (yy < edge), colour, outline=False, tex="hair")
    else:
        edge = HY - 0.065 + np.abs(xx - HX) * 0.35
        f.part(hm * (yy < edge), colour, outline=False, tex="hair")


def person(role_fn, v, view):
    f = Fig()
    rng = np.random.default_rng(1000 + v * 7 + hash(role_fn.__name__) % 97)
    skin = SKIN[v % len(SKIN)]
    f._skin = skin
    role_fn(f, v, view, skin, rng)
    return f


# ---------------------------------------------------------------- roles

def _rows():
    return np.mgrid[0:S, 0:S].astype(np.float32) / S


def outfit(f, view, top, bottom, split):
    """Shirt/jacket colour above `split`, trousers below, one outlined body."""
    bm = body_mask(f, view)
    f.part(bm, top, tex="cloth")
    yy, xx = _rows()
    f.part(bm * (yy > split), bottom, outline=False, tex="cloth")
    f.ink(bm * (np.abs(yy - split) < 0.008), darker(top, 0.55))
    if view != "e":
        # Trouser legs: a crease down the middle
        f.ink(bm * (yy > split + 0.03) * (np.abs(xx - 0.5) < 0.006), darker(bottom, 0.6))
    return bm


def buttons(f, x, y0, y1, n, colour=(30, 30, 34)):
    for i in range(n):
        y = y0 + (y1 - y0) * i / max(1, n - 1)
        f.ink(ell(x, y, 0.014), colour)


def collar_v(f, skin, depth=0.1):
    """Open V-neck showing the throat."""
    f.ink(poly([(0.44, BODY_TOP + 0.03), (0.56, BODY_TOP + 0.03), (0.5, BODY_TOP + depth)]), skin)
    f.ink(line([(0.43, BODY_TOP + 0.03), (0.5, BODY_TOP + depth), (0.57, BODY_TOP + 0.03)], 0.016), INK)


def dclass(f, v, view, skin, rng):
    # Prison uniform: ochre-orange short-sleeve button shirt and matching trousers
    shirt = (205, 128, 44)
    pants = (186, 112, 36)
    split = BODY_TOP + 0.38
    outfit(f, view, shirt, pants, split)
    if view == "s":
        collar_v(f, skin)
        buttons(f, 0.5, BODY_TOP + 0.13, split - 0.04, 4)
        emblem(f, 0.6, BODY_TOP + 0.13, 0.075, (60, 36, 14))
        f.ink(line([(0.54, BODY_TOP + 0.075), (0.665, BODY_TOP + 0.075)], 0.008), darker(shirt, 0.7))   # pocket
    elif view == "e":
        f.ink(line([(0.6, BODY_TOP + 0.05), (0.62, split - 0.03)], 0.01), darker(shirt, 0.7))
    head(f, skin, view)
    styles = [3, 0, 5, 3]
    hair(f, HAIR[[0, 1, 0, 0][v]], styles[v], view)
    if v == 0:
        beard(f, HAIR[0], view)
    eyes(f, view)


def researcher(f, v, view, skin, rng):
    # White suit jacket, beige shirt, thin black tie, grey pinstripe trousers
    jacket = (236, 234, 236)
    pants = (92, 94, 98)
    split = BODY_TOP + 0.4
    bm = outfit(f, view, jacket, pants, split)
    yy, xx = _rows()
    # Pinstripes on the trousers
    stripes = (np.abs(((xx * S) % 9) - 4.5) < 0.9).astype(np.float32)
    f._paint(bm * (yy > split + 0.01) * stripes * 0.5, (130, 132, 136))
    if view == "s":
        f.ink(poly([(0.42, BODY_TOP + 0.03), (0.58, BODY_TOP + 0.03), (0.5, BODY_TOP + 0.24)]), (232, 214, 184))
        f.ink(poly([(0.49, BODY_TOP + 0.06), (0.51, BODY_TOP + 0.06), (0.515, BODY_TOP + 0.2), (0.5, BODY_TOP + 0.23),
                    (0.485, BODY_TOP + 0.2)]), (24, 20, 20))
        for sx in (-1, 1):   # lapels
            f.ink(line([(0.5 + sx * 0.085, BODY_TOP + 0.02), (0.5 + sx * 0.03, BODY_TOP + 0.13),
                        (0.5, BODY_TOP + 0.25)], 0.014), (150, 148, 150))
        buttons(f, 0.5, BODY_TOP + 0.29, BODY_TOP + 0.35, 2)
        f.ink(line([(0.56, BODY_TOP + 0.15), (0.65, BODY_TOP + 0.15)], 0.01), (160, 158, 160))       # breast pocket
        for sx in (-1, 1):
            f.ink(line([(0.5 + sx * 0.08, split - 0.06), (0.5 + sx * 0.19, split - 0.065)], 0.01), (160, 158, 160))
    elif view == "n":
        f.ink(line([(0.5, BODY_TOP + 0.26), (0.5, split)], 0.01), (170, 168, 170))                   # back vent
    elif view == "e":
        f.ink(line([(0.62, BODY_TOP + 0.04), (0.66, BODY_TOP + 0.2)], 0.012), (150, 148, 150))
        f.ink(line([(0.66, BODY_TOP + 0.22), (0.7, split - 0.04)], 0.01), (24, 20, 20))
    head(f, skin, view)
    hair(f, HAIR[[0, 3, 0, 2][v]], [1, 3, 4, 2][v], view)
    if v in (0, 1) and view != "n":
        moustache(f, HAIR[[0, 3][v]], view)
    eyes(f, view, glasses=v in (0, 1, 3))


def moustache(f, colour, view):
    if view == "s":
        f.part(poly([(HX - 0.075, HY + 0.1), (HX - 0.05, HY + 0.07), (HX, HY + 0.075), (HX + 0.05, HY + 0.07),
                     (HX + 0.075, HY + 0.1), (HX + 0.04, HY + 0.088), (HX, HY + 0.095), (HX - 0.04, HY + 0.088)]),
               colour, outline=False)
    else:
        f.part(poly([(HX + 0.07, HY + 0.075), (HX + 0.15, HY + 0.07), (HX + 0.16, HY + 0.1), (HX + 0.1, HY + 0.09)]),
               colour, outline=False)


def janitor(f, v, view, skin, rng):
    # Light blue work shirt (short sleeves, buttons, emblem) and matching trousers
    shirt = (124, 172, 214)
    pants = (110, 156, 200)
    split = BODY_TOP + 0.38
    outfit(f, view, shirt, pants, split)
    if view == "s":
        # Shirt collar points
        f.ink(poly([(0.45, BODY_TOP + 0.02), (0.55, BODY_TOP + 0.02), (0.5, BODY_TOP + 0.08)]), skin)
        for sx in (-1, 1):
            # Collar flap lying on the shoulder, pointing down toward the chest
            f.part(poly([(0.5 + sx * 0.05, BODY_TOP + 0.01), (0.5 + sx * 0.005, BODY_TOP + 0.085),
                         (0.5 + sx * 0.1, BODY_TOP + 0.075), (0.5 + sx * 0.11, BODY_TOP + 0.02)]),
                   lighter(shirt, 1.06), tex="cloth")
        buttons(f, 0.5, BODY_TOP + 0.1, split - 0.04, 4, (36, 50, 70))
        emblem(f, 0.6, BODY_TOP + 0.15, 0.07, (30, 40, 56))
    elif view == "e":
        f.part(poly([(0.56, BODY_TOP + 0.03), (0.66, BODY_TOP + 0.02), (0.64, BODY_TOP + 0.09)]), lighter(shirt, 1.05),
               tex="cloth")
    head(f, skin, view)
    hair(f, HAIR[[0, 1, 0, 3][v]], [0, 1, 3, 0][v], view)
    if v == 2:
        beard(f, HAIR[1], view)
    eyes(f, view)


def guard(f, v, view, skin, rng):
    # Tactical: black armoured vest over grey fatigues, knee pads, black helmet,
    # balaclava and a green visor, rifle held across the chest
    grey = (120, 122, 124)
    black = (30, 31, 34)
    bm = body_mask(f, view)
    f.part(bm, grey, tex="cloth")
    yy, xx = _rows()
    vest_w = 0.17 if view != "e" else 0.15
    vest = bm * (yy < BODY_TOP + 0.37) * (np.abs(xx - 0.5) < vest_w + (yy - BODY_TOP) * 0.12)
    f.part(vest, black, outline=False, tex="cloth")
    f.ink(vest - np.asarray(Image.fromarray((vest * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9)),
                            np.float32) / 255.0, (12, 12, 14))
    if view != "e":
        # Shoulder pads, plate seams and pouches
        for sx in (-1, 1):
            f.part(ell(0.5 + sx * 0.17, BODY_TOP + 0.08, 0.07, 0.05), (24, 25, 28), tex="hard")
        if view == "s":
            f.ink(line([(0.4, BODY_TOP + 0.3), (0.6, BODY_TOP + 0.3)], 0.008), (50, 52, 56))      # plate seam
    # Belt and knee pads
    f.ink(bm * (np.abs(yy - (BODY_TOP + 0.39)) < 0.014), (16, 16, 18))
    # Boots: a dark band along the base
    f.part(bm * (yy > BODY_BOT - 0.06), (18, 18, 20), outline=False, tex="hard")
    # Rifle
    if view == "s":
        f.part(poly([(0.28, BODY_TOP + 0.3), (0.31, BODY_TOP + 0.25), (0.74, BODY_TOP + 0.15),
                     (0.76, BODY_TOP + 0.2)]), (18, 18, 20), tex="hard")
        f.part(rrect(0.5, BODY_TOP + 0.2, 0.6, BODY_TOP + 0.26, 0.01), (34, 34, 38), outline=False, tex="hard")
    elif view == "e":
        f.part(rrect(0.42, BODY_TOP + 0.17, 0.86, BODY_TOP + 0.24, 0.012), (18, 18, 20), tex="hard")
        f.part(rrect(0.5, BODY_TOP + 0.23, 0.56, BODY_TOP + 0.32, 0.01), (18, 18, 20), tex="hard")
    # Head: balaclava, helmet, visor
    f.part(ell(HX, HY, HR), (22, 22, 25), tex="cloth")
    hm = f.mask(ell(HX, HY, HR + 0.03))
    f.part(hm * (yy < HY - 0.02), (36, 38, 42), tex="hard")                                   # helmet shell
    f.ink(f.mask(ell(HX, HY, HR + 0.03)) * (np.abs(yy - (HY - 0.02)) < 0.008), (10, 10, 12))
    if view == "s":
        f.part(rrect(HX - 0.13, HY - 0.015, HX + 0.13, HY + 0.06, 0.025), (92, 104, 58), tex="hard")
    elif view == "e":
        f.part(rrect(HX + 0.02, HY - 0.015, HX + HR + 0.035, HY + 0.06, 0.025), (92, 104, 58), tex="hard")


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
