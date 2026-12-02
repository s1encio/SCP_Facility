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
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "people")
TILE = 192
K = 3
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

    def part(self, fn, colour, outline=True, clip=None, tex=None, drop=0.3):
        """tex: None (flat), "cloth", "skin", "hair", "hard" (helmets, plastic, metal).
        drop: strength of the small shadow the part casts on what is under it."""
        m = fn if isinstance(fn, np.ndarray) else self.mask(fn)
        if clip is not None:
            m = m * clip
        if m.max() <= 0:
            return m
        if outline and drop > 0:
            ox, oy = int(0.012 * S), int(0.022 * S)
            sh = np.roll(np.roll(m, oy, 0), ox, 1)
            sh = np.asarray(Image.fromarray((sh * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.012 * S)),
                            np.float32) / 255.0
            self.darken(sh, drop)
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

    def darken(self, m, amount):
        """Multiplies what is already painted (shadows, occlusion)."""
        self.img[..., :3] *= (1 - amount * m * (self.img[..., 3] / 255.0))[..., None]

    def glaze(self, m, colour, amount):
        """Tints what is already painted without changing its shape."""
        a = (amount * m * (self.img[..., 3] / 255.0))[..., None]
        self.img[..., :3] = self.img[..., :3] * (1 - a) + np.asarray(colour, np.float32) * a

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


def body_half(y, view):
    """Half width of the body at height y."""
    w = 0.3 if view != "e" else 0.24          # half width at the base
    top = 0.2 if view != "e" else 0.17        # half width at the shoulders
    t = np.clip((y - (BODY_TOP + 0.1)) / (BODY_BOT - BODY_TOP - 0.1), 0, 1)
    return top + (w - top) * (1 - (1 - t) ** 1.8)                # flares out toward the bottom


def body_mask(f, view):
    """Bell shape: narrow rounded shoulders widening to a flat, rounded base."""
    w = 0.3 if view != "e" else 0.24
    top = 0.2 if view != "e" else 0.17
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    half = body_half(yy, view)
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
    # The head shades the collar and shoulders below it (clothing shading, not the face)
    sh = f.mask(ell(HX + 0.015, HY + HR * 0.9, HR * 0.95, HR * 0.45))
    sh = np.asarray(Image.fromarray((sh * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.025 * S)),
                    np.float32) / 255.0
    f.darken(sh, 0.3)
    f.part(ell(HX, HY, HR), skin, tex="skin", drop=0)


def brows(f, view):
    c = darker(getattr(f, "_brow", (40, 30, 26)), 0.85)
    if view == "s":
        for sx in (-1, 1):
            f.ink(line([(HX + sx * 0.04, HY - 0.025), (HX + sx * 0.09, HY - 0.03 + 0.004 * sx * 0)], 0.016), c)
    elif view == "e":
        f.ink(line([(HX + 0.075, HY - 0.028), (HX + 0.125, HY - 0.03)], 0.016), c)


def _soft(f, shape, r):
    m = f.mask(shape) if not isinstance(shape, np.ndarray) else shape
    return np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * S)),
                      np.float32) / 255.0


EYE_COLOURS = [(92, 62, 38), (70, 46, 28), (64, 96, 130), (78, 100, 66), (48, 34, 24)]


def face(f, view, skin, hair_c, rng, stubble=False):
    """Colony-sim face: two dark dot eyes, nothing else."""
    if view == "s":
        for sx in (-1, 1):
            f.ink(ell(HX + sx * 0.065, HY + 0.02, 0.022, 0.026))
    elif view == "e":
        f.ink(ell(HX + 0.1, HY + 0.02, 0.022, 0.026))


def ring_mask(cx, cy, r0, r1):
    return lambda d: (d.ellipse([P(cx - r1, cy - r1), P(cx + r1, cy + r1)], fill=255),
                      d.ellipse([P(cx - r0, cy - r0), P(cx + r0, cy + r0)], fill=0))


def nose_profile(f, skin):
    """Side view: the nose sticks out past the head outline."""
    f.part(poly([(HX + HR * 0.86, HY - 0.0), (HX + HR + 0.03, HY + 0.07), (HX + HR + 0.012, HY + 0.085),
                 (HX + HR * 0.86, HY + 0.085)]), skin, tex="skin", drop=0)
    f.part(f.mask(ell(HX + HR * 0.75, HY + 0.045, 0.035, 0.05)), skin, outline=False, tex="skin")


def eyes(f, view, glasses=False):
    if not glasses:
        return
    if view == "s":
        for sx in (-1, 1):
            f.ink(lambda d, sx=sx: d.rounded_rectangle([P(HX + sx * 0.065 - 0.05, HY - 0.025),
                                                        P(HX + sx * 0.065 + 0.05, HY + 0.06)],
                                                       radius=0.02 * S, outline=255, width=int(0.016 * S)))
        f.ink(line([(HX - 0.02, HY + 0.005), (HX + 0.02, HY + 0.005)], 0.014))
    elif view == "e":
        f.ink(lambda d: d.rounded_rectangle([P(HX + 0.05, HY - 0.025), P(HX + 0.16, HY + 0.06)],
                                            radius=0.02 * S, outline=255, width=int(0.016 * S)))
        f.ink(line([(HX + 0.05, HY + 0.0), (HX - 0.06, HY - 0.01)], 0.012))


def beard(f, colour, view):
    """Flat beard covering the lower face, with a small mouth gap."""
    head_m = f.mask(ell(HX, HY, HR))
    yy, xx = _rows()
    if view == "s":
        f.part(lambda d: d.chord([P(HX - HR, HY - HR * 0.6), P(HX + HR, HY + HR)], 20, 160, fill=255), colour,
               outline=False, clip=head_m)
        f.ink(rrect(HX - 0.035, HY + 0.09, HX + 0.035, HY + 0.11, 0.01), darker(colour, 1.8))
    elif view == "e":
        m = head_m * (yy > HY + 0.06) * (xx > HX - 0.03)
        f.part(m.astype(np.float32), colour, outline=False)


def hair(f, colour, style, view):
    _hair(f, colour, style, view)


def _hair(f, colour, style, view):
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
    hw = float(body_half(np.float32(split), view))
    stitches(f, [(0.5 - hw + 0.03, split + 0.018), (0.5 + hw - 0.03, split + 0.018)], lighter(bottom, 1.25))
    wrinkles(f, view, split)
    if view != "e":
        # Trouser legs: a crease down the middle
        f.ink(bm * (yy > split + 0.03) * (np.abs(xx - 0.5) < 0.006), darker(bottom, 0.6))
    return bm


def arms(f, view, sleeve, skin, short=False, hand=None):
    """Arms resting against the sides of the body; short sleeves show the forearm."""
    hand = skin if hand is None else hand
    yy, xx = _rows()
    y0, y1 = BODY_TOP + 0.1, BODY_TOP + 0.44
    cuff = BODY_TOP + 0.2
    blur = lambda m, r: np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * S)),
                                   np.float32) / 255.0
    if view == "e":
        # Shadow the arm throws on the body, then the arm with a thin edge
        f.darken(blur(f.mask(rrect(0.47, BODY_TOP + 0.07, 0.6, y1 + 0.01, 0.06)), 0.012), 0.3)
        arm = f.part(rrect(0.45, BODY_TOP + 0.05, 0.58, y1, 0.06), sleeve, outline=False, tex="cloth")
        f.ink(lambda d: d.rounded_rectangle([P(0.45, BODY_TOP + 0.05), P(0.58, y1)], radius=0.06 * S, outline=255,
                                            width=int(0.009 * S)), darker(sleeve, 0.5))
        if short:
            f.part(arm * (yy > cuff), skin, outline=False, tex="skin")
            f.ink(arm * (np.abs(yy - cuff) < 0.007), darker(sleeve, 0.6))
        return
    half = body_half(yy, view)
    for sx in (-1, 1):
        dx = (xx - 0.5) * sx
        band = ((dx > half - 0.08) & (dx < half + 0.01) & (yy > y0) & (yy < y1)).astype(np.float32)
        band *= body_mask(f, view)
        f.part(band, sleeve, outline=False, tex="cloth")
        if short:
            f.part(band * (yy > cuff), skin, outline=False, tex="skin")
            f.ink(band * (np.abs(yy - cuff) < 0.007), darker(sleeve, 0.6))
        # Crease where the arm meets the body, with a soft shadow beside it
        inner = ((np.abs(dx - (half - 0.08)) < 0.006) & (yy > y0 + 0.04) & (yy < y1)).astype(np.float32)
        f.darken(blur(inner, 0.012), 0.35)
        f.ink(inner, darker(sleeve if not short else skin, 0.55))



def _hand(f, x, y, colour, skin):
    """Small hand at the end of the arm: no heavy outline, just a darker rim."""
    m = f.mask(ell(x, y, 0.038, 0.034))
    rim = np.clip(np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)),
                             np.float32) / 255.0 - m, 0, 1)
    f._paint(rim * 0.8, darker(colour, 0.45))
    f.part(m, colour, outline=False, tex="skin" if colour == skin else "hard")


def wrinkles(f, view, split):
    """A few soft fold shadows at the waist and under the arms."""
    blur = lambda m, r: np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * S)),
                                   np.float32) / 255.0
    for sx in ((-1, 1) if view != "e" else (1,)):
        for k in range(2):
            x = 0.5 + sx * (0.08 + k * 0.05)
            arc = f.mask(line([(x - sx * 0.03, split - 0.07), (x, split - 0.035 + k * 0.01), (x + sx * 0.02, split - 0.005)],
                              0.008))
            f.darken(blur(arc, 0.006), 0.25)


def stitches(f, pts, colour):
    """Dashed seam line."""
    for a, b in zip(pts, pts[1:]):
        n = int(np.hypot(b[0] - a[0], b[1] - a[1]) / 0.02)
        for i in range(0, n, 2):
            t0, t1 = i / n, (i + 1) / n
            f.ink(line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                        (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], 0.006), colour)


def buttons(f, x, y0, y1, n, colour=(30, 30, 34)):
    for i in range(n):
        y = y0 + (y1 - y0) * i / max(1, n - 1)
        f.ink(ell(x, y, 0.014), colour)
        f.ink(ell(x - 0.004, y - 0.004, 0.005), lighter(colour, 2.2))


def collar_v(f, skin, depth=0.1):
    """Open V-neck showing the throat."""
    f.ink(poly([(0.44, BODY_TOP + 0.03), (0.56, BODY_TOP + 0.03), (0.5, BODY_TOP + depth)]), skin)
    f.ink(line([(0.43, BODY_TOP + 0.03), (0.5, BODY_TOP + depth), (0.57, BODY_TOP + 0.03)], 0.016), INK)


def _blur(m, r):
    return np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * S)),
                      np.float32) / 255.0


def seam(f, pts, colour, w=0.008, shadow=0.25):
    """A sewn edge: a thin line with a soft shadow under it."""
    m = f.mask(line(pts, w))
    f.darken(_blur(np.roll(m, int(0.008 * S), 0), 0.008), shadow)
    f.ink(m, colour)


def panel(f, shape, colour, edge=None, tex="cloth", shadow=0.3):
    """A piece of fabric sewn on top (pocket, lapel, plate): soft shadow, fill, thin edge."""
    m = f.mask(shape) if not isinstance(shape, np.ndarray) else shape
    f.darken(_blur(np.roll(np.roll(m, int(0.012 * S), 0), int(0.006 * S), 1), 0.01), shadow)
    f.part(m, colour, outline=False, tex=tex)
    e = np.clip(np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)),
                           np.float32) / 255.0 - m, 0, 1)
    f._paint(e, darker(colour, 0.55) if edge is None else edge)
    return m


def shoes(f, view, colour=(28, 26, 26)):
    """Toe caps peeking out at the base of the body."""
    if view == "n":
        xs = [0.4, 0.6]
    elif view == "e":
        xs = [0.56]
    else:
        xs = [0.4, 0.6]
    bm = body_mask(f, view)
    for x in xs:
        m = f.mask(ell(x + (0.03 if view == "e" else 0), BODY_BOT - 0.02, 0.085 if view != "e" else 0.11, 0.04)) * bm
        f.part(m, colour, outline=False, tex="hard")


def trouser_legs(f, view, split, colour):
    """Side seams and the gap between the legs."""
    yy, xx = _rows()
    bm = body_mask(f, view)
    if view != "e":
        gap = bm * (yy > split + 0.1) * (np.abs(xx - 0.5) < 0.008)
        f.darken(_blur(gap, 0.01), 0.35)
        f.ink(gap, darker(colour, 0.5))
    else:
        f.ink(bm * (yy > split + 0.02) * (np.abs(xx - 0.5 - (yy - split) * 0.05) < 0.005), darker(colour, 0.65))


def camp_collar(f, colour, skin, depth=0.12):
    """Open camp-shirt collar: flaps folded back on the shoulders, V of skin between."""
    f.ink(poly([(0.44, BODY_TOP + 0.02), (0.56, BODY_TOP + 0.02), (0.5, BODY_TOP + depth)]), skin)
    for sx in (-1, 1):
        panel(f, poly([(0.5 + sx * 0.045, BODY_TOP + 0.005), (0.5 + sx * 0.003, BODY_TOP + depth),
                       (0.5 + sx * 0.06, BODY_TOP + depth - 0.02), (0.5 + sx * 0.12, BODY_TOP + 0.05),
                       (0.5 + sx * 0.11, BODY_TOP + 0.01)]), lighter(colour, 1.05))


def pocket(f, x, y, w, h, colour, flap=True):
    panel(f, rrect(x - w / 2, y, x + w / 2, y + h, 0.012), colour)
    if flap:
        panel(f, poly([(x - w / 2 - 0.005, y - 0.005), (x + w / 2 + 0.005, y - 0.005), (x + w / 2, y + h * 0.35),
                       (x, y + h * 0.45), (x - w / 2, y + h * 0.35)]), lighter(colour, 1.04))


def sleeve_hems(f, view, colour):
    """Band at the end of short sleeves."""
    yy, xx = _rows()
    cuff = BODY_TOP + 0.2
    if view == "e":
        f.part(f.mask(rrect(0.448, cuff - 0.03, 0.582, cuff + 0.003, 0.01)), lighter(colour, 1.05), outline=False,
               tex="cloth")
        f.ink(f.mask(line([(0.45, cuff), (0.58, cuff)], 0.007)), darker(colour, 0.55))
        return
    half = body_half(yy, view)
    for sx in (-1, 1):
        dx = (xx - 0.5) * sx
        band = ((dx > half - 0.08) & (dx < half + 0.01) & (yy > cuff - 0.03) & (yy < cuff)).astype(np.float32)
        band *= body_mask(f, view)
        f.part(band, lighter(colour, 1.05), outline=False, tex="cloth")
        f.ink(band * (yy > cuff - 0.007), darker(colour, 0.55))


def belt(f, view, y, colour=(40, 32, 26), buckle=(200, 180, 110)):
    yy, xx = _rows()
    bm = body_mask(f, view)
    b = bm * (np.abs(yy - y) < 0.016)
    f.part(b, colour, outline=False, tex="hard")
    f.ink(bm * (np.abs(yy - (y - 0.016)) < 0.004), darker(colour, 0.5))
    if view == "s":
        panel(f, rrect(0.47, y - 0.02, 0.53, y + 0.02, 0.006), buckle, tex="hard", shadow=0.2)
    elif view == "e":
        panel(f, rrect(0.6, y - 0.02, 0.64, y + 0.02, 0.006), buckle, tex="hard", shadow=0.2)


def dclass(f, v, view, skin, rng):
    # Prison uniform: ochre-orange camp shirt over matching trousers
    shirt = (205, 128, 44)
    pants = (178, 106, 34)
    split = BODY_TOP + 0.38
    outfit(f, view, shirt, pants, split)
    trouser_legs(f, view, split, pants)
    shoes(f, view, (40, 34, 30))
    if view == "s":
        # Placket with buttons, breast pocket with the emblem
        seam(f, [(0.475, BODY_TOP + 0.12), (0.475, split - 0.01)], darker(shirt, 0.6))
        buttons(f, 0.5, BODY_TOP + 0.15, split - 0.04, 4, (70, 44, 18))
        pocket(f, 0.6, BODY_TOP + 0.12, 0.1, 0.1, shirt)
        emblem(f, 0.6, BODY_TOP + 0.185, 0.06, (70, 40, 14))
        camp_collar(f, shirt, skin)
        # Stencilled ID number on the trouser leg
        f.ink(rrect(0.36, split + 0.1, 0.44, split + 0.125, 0.004), (232, 222, 200))
        for i in range(4):
            f.ink(line([(0.37 + i * 0.019, split + 0.106), (0.37 + i * 0.019, split + 0.119)], 0.006), (50, 40, 30))
    elif view == "n":
        f.part(rrect(0.4, BODY_TOP + 0.08, 0.6, BODY_TOP + 0.11, 0.01), lighter(shirt, 1.05), outline=False,
               tex="cloth")
        seam(f, [(0.33, BODY_TOP + 0.13), (0.67, BODY_TOP + 0.13)], darker(shirt, 0.65))       # yoke
        f.ink(rrect(0.38, BODY_TOP + 0.17, 0.62, BODY_TOP + 0.27, 0.01), (232, 222, 200))     # D-class stencil
        f.ink(line([(0.43, BODY_TOP + 0.19), (0.43, BODY_TOP + 0.25), (0.47, BODY_TOP + 0.25), (0.49, BODY_TOP + 0.22),
                    (0.47, BODY_TOP + 0.19), (0.43, BODY_TOP + 0.19)], 0.012), (50, 40, 30))
        f.ink(line([(0.51, BODY_TOP + 0.22), (0.54, BODY_TOP + 0.22)], 0.01), (50, 40, 30))
        for i in range(3):
            f.ink(line([(0.555 + i * 0.018, BODY_TOP + 0.19), (0.555 + i * 0.018, BODY_TOP + 0.25)], 0.008),
                  (50, 40, 30))
    else:
        f.part(poly([(0.55, BODY_TOP + 0.02), (0.66, BODY_TOP + 0.02), (0.64, BODY_TOP + 0.1)]),
               lighter(shirt, 1.05), outline=False, tex="cloth")
        seam(f, [(0.6, BODY_TOP + 0.08), (0.62, split - 0.02)], darker(shirt, 0.6))
    head(f, skin, view)
    face(f, view, skin, HAIR[[0, 1, 0, 0][v]], rng, stubble=v in (1, 3))
    styles = [3, 0, 5, 3]
    hair(f, HAIR[[0, 1, 0, 0][v]], styles[v], view)
    if v == 0:
        beard(f, HAIR[0], view)
    eyes(f, view)


def researcher(f, v, view, skin, rng):
    # White suit jacket with notched lapels, beige shirt and knotted black tie,
    # charcoal pinstripe trousers, black shoes
    jacket = (236, 234, 236)
    pants = (88, 90, 96)
    shirt = (234, 218, 190)
    hem = BODY_TOP + 0.44                          # jacket hem (lower than the trouser line)
    split = BODY_TOP + 0.44
    bm = outfit(f, view, jacket, pants, split)
    yy, xx = _rows()
    stripes = (np.abs(((xx * S) % (0.018 * S)) - 0.009 * S) < 0.0016 * S).astype(np.float32)
    f._paint(bm * (yy > split + 0.01) * stripes * 0.45, (140, 142, 148))
    trouser_legs(f, view, split, pants)
    shoes(f, view, (20, 18, 18))
    if view == "s":
        # The jacket front parts below the last button, showing trousers in an upside-down V
        opening = bm * (yy > BODY_TOP + 0.36) * (np.abs(xx - 0.5) < (yy - (BODY_TOP + 0.36)) * 0.9)
        f.part(opening, pants, outline=False, tex="cloth")
        f._paint(opening * stripes * 0.45, (140, 142, 148))
        seam(f, [(0.5, BODY_TOP + 0.36), (0.5 - 0.075, split + 0.0)], darker(jacket, 0.6))
        seam(f, [(0.5, BODY_TOP + 0.36), (0.5 + 0.075, split + 0.0)], darker(jacket, 0.6))
    if view == "s":
        # Shirt, collar points and tie
        f.part(poly([(0.42, BODY_TOP + 0.02), (0.58, BODY_TOP + 0.02), (0.5, BODY_TOP + 0.26)]), shirt,
               outline=False, tex="cloth")
        for sx in (-1, 1):
            panel(f, poly([(0.5, BODY_TOP + 0.035), (0.5 + sx * 0.055, BODY_TOP + 0.005),
                           (0.5 + sx * 0.045, BODY_TOP + 0.065)]), lighter(shirt, 1.05))
        panel(f, poly([(0.485, BODY_TOP + 0.035), (0.515, BODY_TOP + 0.035), (0.51, BODY_TOP + 0.06),
                       (0.49, BODY_TOP + 0.06)]), (26, 22, 22), tex="hard")                     # knot
        panel(f, poly([(0.49, BODY_TOP + 0.06), (0.51, BODY_TOP + 0.06), (0.52, BODY_TOP + 0.22),
                       (0.5, BODY_TOP + 0.25), (0.48, BODY_TOP + 0.22)]), (30, 26, 26), tex="hard")
        # Notched lapels
        for sx in (-1, 1):
            lap = poly([(0.5 + sx * 0.08, BODY_TOP + 0.0), (0.5 + sx * 0.125, BODY_TOP + 0.06),
                        (0.5 + sx * 0.1, BODY_TOP + 0.075), (0.5 + sx * 0.115, BODY_TOP + 0.095),
                        (0.5 + sx * 0.02, BODY_TOP + 0.28), (0.5 + sx * 0.005, BODY_TOP + 0.27),
                        (0.5 + sx * 0.06, BODY_TOP + 0.05)])
            panel(f, lap, lighter(jacket, 1.02), edge=(150, 148, 152))
        buttons(f, 0.5, BODY_TOP + 0.3, BODY_TOP + 0.35, 2, (40, 38, 40))
        # Breast pocket and flap pockets
        seam(f, [(0.56, BODY_TOP + 0.15), (0.65, BODY_TOP + 0.145)], (160, 158, 162))
        for sx in (-1, 1):
            panel(f, rrect(0.5 + sx * 0.14 - 0.05, BODY_TOP + 0.33, 0.5 + sx * 0.14 + 0.05, BODY_TOP + 0.355, 0.006),
                  lighter(jacket, 1.02), edge=(160, 158, 162))
    elif view == "n":
        seam(f, [(0.5, BODY_TOP + 0.06), (0.5, hem - 0.06)], (176, 174, 178))                 # back seam
        f.part(bm * (yy > hem - 0.06) * (np.abs(xx - 0.5) < 0.006), pants, outline=False)      # vent
        f.part(rrect(0.42, BODY_TOP - 0.005, 0.58, BODY_TOP + 0.03, 0.01), jacket, outline=False, tex="cloth")
    else:
        panel(f, poly([(0.56, BODY_TOP + 0.0), (0.665, BODY_TOP + 0.03), (0.66, BODY_TOP + 0.24),
                       (0.62, BODY_TOP + 0.22)]), lighter(jacket, 1.02), edge=(150, 148, 152))
        f.part(poly([(0.655, BODY_TOP + 0.02), (0.68, BODY_TOP + 0.04), (0.67, BODY_TOP + 0.24)]), shirt,
               outline=False)
    head(f, skin, view)
    face(f, view, skin, HAIR[[0, 3, 0, 2][v]], rng, stubble=v == 1)
    hair(f, HAIR[[0, 3, 0, 2][v]], [1, 3, 4, 2][v], view)
    if v in (0, 1) and view != "n":
        moustache(f, HAIR[[0, 3][v]], view)
    eyes(f, view, glasses=v in (0, 1, 3))


def moustache(f, colour, view):
    if view == "s":
        f.part(rrect(HX - 0.05, HY + 0.08, HX + 0.05, HY + 0.105, 0.012), colour, outline=False)
    else:
        f.part(rrect(HX + 0.08, HY + 0.08, HX + 0.16, HY + 0.105, 0.012), colour, outline=False)


def janitor(f, v, view, skin, rng):
    # Light blue work shirt (collar, placket, pocket with emblem), matching trousers,
    # work belt, dark work shoes
    shirt = (126, 174, 216)
    pants = (104, 150, 196)
    split = BODY_TOP + 0.38
    outfit(f, view, shirt, pants, split)
    trouser_legs(f, view, split, pants)
    shoes(f, view, (34, 30, 28))
    belt(f, view, split + 0.01, (46, 40, 36), (190, 190, 196))
    if view == "s":
        panel(f, rrect(0.475, BODY_TOP + 0.08, 0.525, split - 0.005, 0.006), lighter(shirt, 1.03))   # placket
        buttons(f, 0.5, BODY_TOP + 0.12, split - 0.04, 4, (40, 56, 78))
        pocket(f, 0.6, BODY_TOP + 0.12, 0.1, 0.1, shirt, flap=False)
        emblem(f, 0.6, BODY_TOP + 0.175, 0.065, (30, 44, 64))
        f.ink(line([(0.59, BODY_TOP + 0.11), (0.59, BODY_TOP + 0.14)], 0.01), (40, 40, 44))          # pen
        f.ink(poly([(0.45, BODY_TOP + 0.02), (0.55, BODY_TOP + 0.02), (0.5, BODY_TOP + 0.075)]), skin)
        for sx in (-1, 1):
            panel(f, poly([(0.5 + sx * 0.05, BODY_TOP + 0.005), (0.5 + sx * 0.006, BODY_TOP + 0.08),
                           (0.5 + sx * 0.1, BODY_TOP + 0.075), (0.5 + sx * 0.11, BODY_TOP + 0.015)]),
                  lighter(shirt, 1.06))
    elif view == "n":
        seam(f, [(0.33, BODY_TOP + 0.12), (0.67, BODY_TOP + 0.12)], darker(shirt, 0.65))       # yoke
        f.part(rrect(0.4, BODY_TOP - 0.005, 0.6, BODY_TOP + 0.04, 0.012), lighter(shirt, 1.06), tex="cloth")
    else:
        panel(f, poly([(0.56, BODY_TOP + 0.02), (0.665, BODY_TOP + 0.015), (0.645, BODY_TOP + 0.09)]),
              lighter(shirt, 1.05))
        # Keys on the belt
        f.ink(ell(0.4, split + 0.045, 0.02), (180, 180, 186))
        f.ink(line([(0.4, split + 0.06), (0.39, split + 0.1)], 0.01), (150, 150, 156))
    head(f, skin, view)
    face(f, view, skin, HAIR[[0, 1, 0, 3][v]], rng, stubble=v in (1, 3))
    hair(f, HAIR[[0, 1, 0, 3][v]], [0, 1, 3, 0][v], view)
    if v == 2:
        beard(f, HAIR[1], view)
    eyes(f, view)


def _text(f, txt, cx, cy, h, colour):
    """Small block letters (patch lettering)."""
    from PIL import ImageFont
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(h * S))
    except OSError:
        font = ImageFont.load_default()
    img = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(img)
    w = d.textlength(txt, font=font)
    d.text((cx * S - w / 2, cy * S - h * S * 0.62), txt, fill=255, font=font)
    f._paint(np.asarray(img, np.float32) / 255.0, colour)


def p90(f, x0, y0, length, angle=0.0, flip=False):
    """P90-style bullpup PDW in profile: rounded one-piece body, top-mounted
    translucent magazine with the rounds showing, thumbhole stock, front grip
    loop, reflex sight and a short muzzle. (x0, y0) is the rear end of the gun."""
    c, s_ = np.cos(angle), np.sin(angle)

    def T(pts):
        out = []
        for x, y in pts:
            if flip:
                x = 1.0 - x
            out.append((x0 + (x * c - y * s_) * length, y0 + (x * s_ + y * c) * length))
        return out
    body_c, edge = (24, 24, 27), (6, 6, 8)
    # Shadow on the vest, then the body
    body = [(0.0, 0.08), (0.06, 0.02), (0.3, 0.0), (0.82, 0.0), (0.93, 0.05), (1.0, 0.12), (1.0, 0.2),
            (0.9, 0.24), (0.74, 0.24), (0.7, 0.4), (0.6, 0.42), (0.56, 0.24), (0.4, 0.24), (0.36, 0.42),
            (0.12, 0.42), (0.02, 0.3)]
    panel(f, poly(T(body)), body_c, edge=edge, tex="hard", shadow=0.5)
    # Thumbhole and trigger-guard holes show the vest through (dark)
    f.ink(poly(T([(0.14, 0.27), (0.3, 0.27), (0.28, 0.36), (0.16, 0.36)])), (40, 40, 44))
    f.ink(poly(T([(0.6, 0.27), (0.68, 0.27), (0.66, 0.36), (0.61, 0.36)])), (40, 40, 44))
    # Translucent magazine along the top with the rounds visible
    panel(f, poly(T([(0.24, -0.08), (0.86, -0.08), (0.88, 0.01), (0.24, 0.01)])), (70, 72, 70), edge=edge,
          tex="hard", shadow=0.3)
    for k in range(9):
        x = 0.28 + k * 0.064
        f.ink(poly(T([(x, -0.055), (x + 0.035, -0.055), (x + 0.035, -0.01), (x, -0.01)])), (150, 120, 60))
    f.ink(line(T([(0.26, -0.07), (0.84, -0.07)]), 0.004), (130, 134, 130))
    # Sight on the front of the magazine
    panel(f, poly(T([(0.72, -0.17), (0.86, -0.17), (0.86, -0.08), (0.72, -0.08)])), body_c, edge=edge, tex="hard")
    f.ink(poly(T([(0.75, -0.145), (0.83, -0.145), (0.83, -0.105), (0.75, -0.105)])), (60, 110, 90))
    # Muzzle
    panel(f, poly(T([(1.0, 0.13), (1.1, 0.13), (1.1, 0.19), (1.0, 0.19)])), body_c, edge=edge, tex="hard")
    # Edge highlight along the top of the body
    f.ink(line(T([(0.06, 0.035), (0.3, 0.02)]), 0.005), (70, 72, 78))


def mp5(f, x0, y0, length, angle=0.0):
    """MP5 in profile, traced from a reference side view: fixed stock, receiver
    with rear sight drum, slim handguard, hooded ring front sight, short muzzle,
    trigger housing with guard, angled pistol grip and the long curved magazine.
    (x0, y0) is the butt of the stock; coordinates are fractions of the length."""
    c, s_ = np.cos(angle), np.sin(angle)

    def T(pts):
        return [(x0 + (x * c - y * s_) * length, y0 + (x * s_ + y * c) * length) for x, y in pts]
    blk, edge, hi = (26, 26, 29), (6, 6, 8), (78, 80, 86)
    # Magazine (behind the receiver): curved, narrowing slightly
    mag = [(0.622, 0.12), (0.656, 0.12), (0.676, 0.2), (0.71, 0.29), (0.74, 0.335), (0.7, 0.352),
           (0.668, 0.305), (0.638, 0.21)]
    panel(f, poly(T(mag)), blk, edge=edge, tex="hard", shadow=0.45)
    f.ink(line(T([(0.636, 0.13), (0.656, 0.21), (0.69, 0.3)]), 0.004), hi)
    # Pistol grip and trigger guard
    panel(f, poly(T([(0.455, 0.13), (0.505, 0.13), (0.47, 0.285), (0.43, 0.29), (0.37, 0.262), (0.41, 0.2)])), blk,
          edge=edge, tex="hard", shadow=0.45)
    f.ink(line(T([(0.505, 0.14), (0.52, 0.2), (0.565, 0.205), (0.58, 0.14)]), 0.012), (34, 34, 38))
    # Stock
    panel(f, poly(T([(0.0, 0.055), (0.28, 0.046), (0.34, 0.0), (0.41, 0.0), (0.41, 0.118), (0.34, 0.118),
                     (0.13, 0.19), (0.03, 0.218), (0.005, 0.205)])), blk, edge=edge, tex="hard", shadow=0.45)
    f.ink(line(T([(0.0, 0.06), (0.0, 0.2)]), 0.01), (14, 14, 16))                           # butt plate
    for x in (0.09, 0.15):
        f.ink(ell(*T([(x, 0.115)])[0], 0.006), (120, 120, 124))                            # stock pins
    # Lower receiver / trigger housing and mag well
    panel(f, poly(T([(0.395, 0.08), (0.64, 0.08), (0.66, 0.13), (0.395, 0.138)])), (34, 34, 38), edge=edge,
          tex="hard")
    panel(f, poly(T([(0.62, 0.09), (0.67, 0.09), (0.668, 0.135), (0.622, 0.135)])), blk, edge=edge, tex="hard")
    # Upper receiver and handguard
    panel(f, poly(T([(0.4, 0.0), (0.68, 0.0), (0.68, 0.082), (0.4, 0.082)])), blk, edge=edge, tex="hard",
          shadow=0.45)
    f.ink(line(T([(0.41, 0.05), (0.62, 0.05)]), 0.008), (12, 12, 14))                      # cocking slot
    panel(f, poly(T([(0.675, 0.025), (0.905, 0.025), (0.925, 0.045), (0.925, 0.085), (0.905, 0.102),
                     (0.675, 0.102)])), (30, 30, 34), edge=edge, tex="hard", shadow=0.45)
    # Cocking tube above the handguard, front sight ring, muzzle
    f.ink(line(T([(0.68, 0.012), (0.93, 0.012)]), 0.014), blk)
    f.ink(line(T([(0.94, -0.03), (0.94, 0.06)]), 0.012), blk)
    f.ink(lambda d: d.ellipse([T([(0.925, -0.04)])[0][0] * S - 0.012 * length * S,
                               T([(0.925, -0.04)])[0][1] * S - 0.012 * length * S,
                               T([(0.955, -0.01)])[0][0] * S + 0.004 * length * S,
                               T([(0.955, -0.01)])[0][1] * S + 0.004 * length * S], outline=255,
                              width=max(2, int(0.012 * length * S))), blk)
    panel(f, poly(T([(0.925, 0.036), (1.0, 0.036), (1.0, 0.058), (0.925, 0.058)])), (70, 72, 76), edge=edge,
          tex="hard")
    # Rear sight drum
    panel(f, poly(T([(0.42, -0.035), (0.455, -0.035), (0.455, 0.0), (0.42, 0.0)])), blk, edge=edge, tex="hard")
    # Highlights along the top
    f.ink(line(T([(0.41, 0.006), (0.67, 0.006)]), 0.004), hi)
    f.ink(line(T([(0.02, 0.06), (0.27, 0.052)]), 0.004), hi)


def guard(f, v, view, skin, rng):
    # After the classic containment-site guard: white/light grey fatigues, big dark
    # grey-green shoulder pads, black webbed vest with a hanging groin flap, dark
    # knee pads, black boots, black helmet and balaclava with a wide yellow-green
    # visor, compact black gun held in front.
    white = (214, 216, 216)
    pad = (66, 74, 70)
    vest_c = (30, 31, 34)
    split = BODY_TOP + 0.33
    yy, xx = _rows()
    bm = body_mask(f, view)
    f.part(bm, white, tex="cloth")
    trouser_legs(f, view, split, white)
    wrinkles(f, view, split)
    # Knee pads, boots
    if view != "n":
        for x in ([0.39, 0.61] if view == "s" else [0.57]):
            panel(f, ell(x, split + 0.17, 0.065, 0.045), pad, edge=(30, 34, 32), tex="hard", shadow=0.35)
    f.part(bm * (yy > BODY_BOT - 0.06), (20, 20, 22), outline=False, tex="hard")
    f.ink(bm * (np.abs(yy - (BODY_BOT - 0.06)) < 0.004), (60, 60, 64))
    # Vest
    vw = 0.19 if view != "e" else 0.15
    vx = 0.5 if view != "e" else 0.51
    vest = f.mask(rrect(vx - vw, BODY_TOP + 0.02, vx + vw, split + 0.005, 0.04)) * bm
    panel(f, vest, vest_c, edge=(10, 10, 12), shadow=0.45)
    for k in range(3):                                         # webbing rows
        y = BODY_TOP + 0.13 + k * 0.055
        f.ink(vest * (np.abs(yy - y) < 0.006), (18, 18, 20))
        f.ink(vest * (np.abs(yy - (y - 0.009)) < 0.003), (56, 58, 62))
    belt(f, view, split + 0.01, (22, 22, 24), (60, 62, 66))
    # Groin flap hanging from the belt
    if view == "s":
        panel(f, poly([(0.43, split + 0.02), (0.57, split + 0.02), (0.555, split + 0.1), (0.5, split + 0.115),
                       (0.445, split + 0.1)]), vest_c, edge=(10, 10, 12), shadow=0.4)
    elif view == "e":
        panel(f, poly([(0.56, split + 0.02), (0.64, split + 0.02), (0.63, split + 0.1), (0.57, split + 0.1)]), vest_c,
              edge=(10, 10, 12), shadow=0.4)
    # Big shoulder pads
    if view != "e":
        for sx in (-1, 1):
            panel(f, poly([(0.5 + sx * 0.1, BODY_TOP - 0.01), (0.5 + sx * 0.25, BODY_TOP + 0.03),
                           (0.5 + sx * 0.27, BODY_TOP + 0.13), (0.5 + sx * 0.17, BODY_TOP + 0.12),
                           (0.5 + sx * 0.09, BODY_TOP + 0.05)]), pad, edge=(30, 34, 32), tex="hard", shadow=0.45)
    else:
        panel(f, ell(0.5, BODY_TOP + 0.07, 0.1, 0.07), pad, edge=(30, 34, 32), tex="hard", shadow=0.45)
    # MP5 held across the body, muzzle up and to the right
    if view == "s":
        mp5(f, 0.24, BODY_TOP + 0.3, 0.56, angle=-0.28)
    elif view == "e":
        mp5(f, 0.34, BODY_TOP + 0.19, 0.6, angle=0.0)
    # Head: black balaclava, black helmet, wide yellow-green visor
    f.part(ell(HX, HY, HR), (24, 24, 27), tex="cloth")
    shell = f.mask(ell(HX, HY - 0.015, HR + 0.03, HR + 0.025)) * (yy < HY - 0.03)
    f.part(shell, (30, 32, 36), tex="hard")
    visor_c = (186, 194, 110)
    if view == "s":
        panel(f, rrect(HX - 0.16, HY - 0.045, HX + 0.16, HY + 0.055, 0.025), visor_c, edge=(40, 42, 26),
              tex="hard", shadow=0.35)
        f.glaze(_soft(f, rrect(HX - 0.15, HY - 0.04, HX + 0.15, HY - 0.015, 0.012), 0.004), (236, 240, 200), 0.5)
    elif view == "e":
        panel(f, rrect(HX - 0.02, HY - 0.045, HX + HR + 0.045, HY + 0.055, 0.025), visor_c, edge=(40, 42, 26),
              tex="hard", shadow=0.35)
        f.glaze(_soft(f, rrect(HX, HY - 0.04, HX + HR + 0.035, HY - 0.015, 0.012), 0.004), (236, 240, 200), 0.5)
    else:
        f.ink(f.mask(ell(HX, HY - 0.015, HR + 0.03, HR + 0.025)) * (np.abs(yy - (HY - 0.03)) < 0.008), (60, 62, 40))


def employee(f, v, view, skin, rng):
    # Business casual: collared shirt (colour varies), dark trousers, belt,
    # ID badge on a red lanyard, tie on some
    shirt = [(178, 204, 230), (238, 238, 232), (214, 186, 196), (196, 210, 186)][v]
    pants = [(52, 56, 66), (70, 66, 62), (40, 42, 48), (84, 86, 92)][v]
    split = BODY_TOP + 0.36
    outfit(f, view, shirt, pants, split)
    trouser_legs(f, view, split, pants)
    shoes(f, view, (30, 22, 18))
    belt(f, view, split + 0.01, (44, 32, 24), (190, 170, 110))
    tie = v in (0, 3)
    if view == "s":
        panel(f, rrect(0.478, BODY_TOP + 0.06, 0.522, split - 0.005, 0.006), lighter(shirt, 1.03))   # placket
        if tie:
            tc = [(120, 30, 36), None, None, (34, 44, 80)][v]
            panel(f, poly([(0.487, BODY_TOP + 0.035), (0.513, BODY_TOP + 0.035), (0.509, BODY_TOP + 0.055),
                           (0.491, BODY_TOP + 0.055)]), tc, tex="hard")
            panel(f, poly([(0.491, BODY_TOP + 0.055), (0.509, BODY_TOP + 0.055), (0.522, BODY_TOP + 0.24),
                           (0.5, BODY_TOP + 0.27), (0.478, BODY_TOP + 0.24)]), tc, tex="hard")
        else:
            buttons(f, 0.5, BODY_TOP + 0.1, split - 0.04, 4, darker(shirt, 0.55))
            f.ink(poly([(0.46, BODY_TOP + 0.02), (0.54, BODY_TOP + 0.02), (0.5, BODY_TOP + 0.07)]), skin)
        for sx in (-1, 1):                                                              # collar points
            panel(f, poly([(0.5 + sx * 0.012, BODY_TOP + 0.03), (0.5 + sx * 0.075, BODY_TOP + 0.0),
                           (0.5 + sx * 0.06, BODY_TOP + 0.075)]), lighter(shirt, 1.05))
        # Lanyard and ID badge
        lan = (176, 40, 40)
        f.ink(line([(0.44, BODY_TOP + 0.03), (0.42, BODY_TOP + 0.16)], 0.012), lan)
        f.ink(line([(0.56, BODY_TOP + 0.03), (0.44, BODY_TOP + 0.16)], 0.012), lan)
        panel(f, rrect(0.38, BODY_TOP + 0.16, 0.47, BODY_TOP + 0.27, 0.01), (240, 240, 236), tex="hard",
              shadow=0.3)
        f.ink(rrect(0.39, BODY_TOP + 0.175, 0.42, BODY_TOP + 0.21, 0.004), (150, 160, 175))
        f.ink(line([(0.43, BODY_TOP + 0.185), (0.46, BODY_TOP + 0.185)], 0.006), (60, 60, 64))
        f.ink(line([(0.43, BODY_TOP + 0.2), (0.455, BODY_TOP + 0.2)], 0.006), (60, 60, 64))
        f.ink(rrect(0.39, BODY_TOP + 0.235, 0.46, BODY_TOP + 0.255, 0.003), (176, 40, 40))
        pocket(f, 0.6, BODY_TOP + 0.12, 0.09, 0.09, shirt, flap=False)
        f.ink(line([(0.585, BODY_TOP + 0.105), (0.585, BODY_TOP + 0.14)], 0.01), (30, 40, 110))
    elif view == "n":
        seam(f, [(0.33, BODY_TOP + 0.11), (0.67, BODY_TOP + 0.11)], darker(shirt, 0.7))
        f.ink(line([(0.4, BODY_TOP + 0.02), (0.6, BODY_TOP + 0.02)], 0.012), (176, 40, 40))
        f.part(rrect(0.4, BODY_TOP - 0.005, 0.6, BODY_TOP + 0.035, 0.012), lighter(shirt, 1.05), tex="cloth")
    else:
        panel(f, poly([(0.56, BODY_TOP + 0.0), (0.66, BODY_TOP + 0.02), (0.63, BODY_TOP + 0.08)]),
              lighter(shirt, 1.05))
        f.ink(line([(0.6, BODY_TOP + 0.04), (0.65, BODY_TOP + 0.16)], 0.012), (176, 40, 40))
        panel(f, rrect(0.61, BODY_TOP + 0.16, 0.69, BODY_TOP + 0.26, 0.01), (240, 240, 236), tex="hard",
              shadow=0.3)
    head(f, skin, view)
    hc = HAIR[[1, 0, 2, 3][v]]
    hair(f, hc, [0, 2, 4, 1][v], view)
    face(f, view, skin, hc, rng)
    eyes(f, view, glasses=v == 3)


def engineer(f, v, view, skin, rng):
    # Navy work coverall, hi-vis orange vest with silver reflective bands, yellow hard
    # hat with a brim, tool belt with pouches and a spanner, heavy boots
    navy = [(46, 58, 84), (52, 56, 62), (46, 58, 84), (60, 66, 58)][v]
    vest = (238, 118, 30)
    band = (206, 210, 212)
    split = BODY_TOP + 0.4
    yy, xx = _rows()
    bm = outfit(f, view, navy, navy, split)
    trouser_legs(f, view, split, navy)
    shoes(f, view, (34, 28, 22))
    wrinkles(f, view, split)
    # Vest over the top half
    vm = bm * (yy < split - 0.01) * (yy > BODY_TOP + 0.02)
    if view == "s":
        vm = vm * (1 - f.mask(poly([(0.44, BODY_TOP), (0.56, BODY_TOP), (0.5, BODY_TOP + 0.17)])))
    f.part(vm, vest, tex="cloth", drop=0.2)
    for y0 in (BODY_TOP + 0.16, BODY_TOP + 0.27):
        f.part(vm * (np.abs(yy - y0) < 0.017), band, outline=False, tex="hard")
    if view == "s":
        f.ink(line([(0.5, BODY_TOP + 0.17), (0.5, split - 0.01)], 0.008), darker(vest, 0.6))     # zip
        f.part(poly([(0.44, BODY_TOP), (0.56, BODY_TOP), (0.5, BODY_TOP + 0.17)]), navy, outline=False)
    # Tool belt: brown leather, two pouches and a spanner
    belt(f, view, split + 0.005, (92, 62, 34), (180, 170, 140))
    if view != "n":
        px = [0.36, 0.62] if view == "s" else [0.4]
        for x in px:
            panel(f, rrect(x - 0.045, split + 0.02, x + 0.045, split + 0.1, 0.01), (112, 76, 42), edge=(60, 40, 20))
            f.ink(line([(x - 0.01, split + 0.02), (x - 0.02, split - 0.02)], 0.012), (150, 152, 156))   # screwdriver
        sx = 0.66 if view == "s" else 0.52
        f.ink(line([(sx, split + 0.03), (sx + 0.02, split + 0.16)], 0.014), (170, 172, 178))           # spanner
        f.ink(ell(sx + 0.022, split + 0.17, 0.02), (170, 172, 178))
    # Head and a yellow hard hat with a brim and a ridge
    head(f, skin, view)
    hc = HAIR[[0, 2, 1, 3][v]]
    face(f, view, skin, hc, rng, stubble=v in (0, 3))
    if v == 1:
        beard(f, hc, view)
    eyes(f, view, glasses=v == 2)
    hat = (240, 196, 40)
    dome = f.mask(ell(HX, HY - 0.04, HR + 0.01, HR * 0.86)) * (yy < HY - 0.035)
    f.part(dome, hat, tex="hard")
    if view == "e":
        f.part(rrect(HX - HR - 0.02, HY - 0.06, HX + HR + 0.07, HY - 0.03, 0.012), darker(hat, 0.9), tex="hard")
    else:
        f.part(rrect(HX - HR - 0.03, HY - 0.06, HX + HR + 0.03, HY - 0.03, 0.012), darker(hat, 0.9), tex="hard")
    f.ink(f.mask(ell(HX, HY - 0.06, 0.02, HR * 0.8)) * (yy < HY - 0.06), darker(hat, 0.75))
    if view == "s":
        emblem(f, HX, HY - 0.12, 0.05, (60, 50, 20))


def doctor(f, v, view, skin, rng):
    # Scrubs (teal or blue), V-neck, stethoscope round the neck, ID badge, surgical cap on
    # some, a mask pulled down under the chin on others, white clogs
    scrub = [(70, 150, 150), (84, 120, 178), (70, 150, 150), (96, 140, 120)][v]
    split = BODY_TOP + 0.36
    yy, xx = _rows()
    outfit(f, view, scrub, darker(scrub, 0.9), split)
    trouser_legs(f, view, split, darker(scrub, 0.9))
    shoes(f, view, (226, 228, 226))
    wrinkles(f, view, split)
    if view == "s":
        f.ink(poly([(0.44, BODY_TOP + 0.01), (0.56, BODY_TOP + 0.01), (0.5, BODY_TOP + 0.12)]), skin)    # V-neck
        seam(f, [(0.44, BODY_TOP + 0.01), (0.5, BODY_TOP + 0.12), (0.56, BODY_TOP + 0.01)], darker(scrub, 0.6))
        pocket(f, 0.39, BODY_TOP + 0.13, 0.09, 0.08, scrub, flap=False)
        f.ink(line([(0.37, BODY_TOP + 0.115), (0.37, BODY_TOP + 0.15)], 0.009), (40, 60, 150))    # pens
        f.ink(line([(0.385, BODY_TOP + 0.115), (0.385, BODY_TOP + 0.15)], 0.009), (150, 40, 40))
        # Stethoscope: tubing round the neck, hanging down both sides, chestpiece
        tube = (56, 58, 64)
        f.ink(line([(0.43, BODY_TOP + 0.0), (0.42, BODY_TOP + 0.1), (0.45, BODY_TOP + 0.2)], 0.016), tube)
        f.ink(line([(0.57, BODY_TOP + 0.0), (0.58, BODY_TOP + 0.1), (0.56, BODY_TOP + 0.17)], 0.016), tube)
        f.ink(ell(0.56, BODY_TOP + 0.19, 0.026), (40, 42, 46))
        f.ink(ell(0.56, BODY_TOP + 0.19, 0.017), (200, 204, 210))
        # ID badge on a clip
        panel(f, rrect(0.58, BODY_TOP + 0.22, 0.66, BODY_TOP + 0.31, 0.008), (240, 240, 236), tex="hard")
        f.ink(rrect(0.59, BODY_TOP + 0.235, 0.615, BODY_TOP + 0.265, 0.004), (150, 160, 175))
        f.ink(rrect(0.59, BODY_TOP + 0.28, 0.65, BODY_TOP + 0.295, 0.003), (40, 120, 100))
    elif view == "n":
        f.ink(line([(0.42, BODY_TOP + 0.0), (0.58, BODY_TOP + 0.0)], 0.016), (56, 58, 64))
    else:
        f.ink(line([(0.58, BODY_TOP + 0.0), (0.62, BODY_TOP + 0.14)], 0.016), (56, 58, 64))
        f.ink(ell(0.62, BODY_TOP + 0.16, 0.022), (40, 42, 46))
        f.ink(ell(0.62, BODY_TOP + 0.16, 0.014), (200, 204, 210))
    head(f, skin, view)
    hc = HAIR[[2, 0, 4, 3][v]]
    face(f, view, skin, hc, rng)
    eyes(f, view, glasses=v == 3)
    if v in (0, 2):
        # Surgical cap
        cap = lighter(scrub, 1.08)
        f.part(f.mask(ell(HX, HY - 0.035, HR + 0.012, HR * 0.8)) * (yy < HY - 0.02), cap, tex="cloth")
        f.ink(f.mask(ell(HX, HY - 0.035, HR + 0.012, HR * 0.8)) * (np.abs(yy - (HY - 0.025)) < 0.006), darker(cap, 0.7))
    else:
        hair(f, hc, [0, 1, 0, 3][v], view)
    if v in (1, 2) and view != "n":
        # Mask pulled down under the chin
        mx = HX if view == "s" else HX + 0.06
        panel(f, rrect(mx - 0.08, HY + 0.11, mx + 0.08, HY + 0.17, 0.02), (180, 214, 226), tex="cloth")
        f.ink(line([(mx - 0.08, HY + 0.13), (mx - 0.14, HY + 0.05)], 0.006), (220, 230, 236))


# ---------------------------------------------------------------- MTF operatives
# One look per Mobile Task Force (original designs). Each operative is built from the
# same kit (boots, knee pads, gloved hands on the weapon, a load-bearing carrier with
# magazine pouches, radio and unit patch), and each unit swaps the suit, armour,
# head gear and weapon for its job.
MTF = {
    # Epsilon-11: slate-navy camouflage, plate carrier, ballistic helmet with a night
    # vision mount, smoked two-lens goggles, orange shoulder flash
    "mtf_e11": {"suit": (52, 60, 76), "camo": [(36, 42, 56), (74, 82, 96)], "vest": (30, 33, 40), "pad": (44, 50, 62),
                "helm": (40, 44, 52), "head": "goggles", "lens": (84, 124, 170), "patch": (230, 128, 40),
                "glove": (30, 30, 32), "gun": "mp5", "tag": "E-11", "nvg": True},
    # Eta-10: charcoal, no helmet: a sealed black hood, opaque goggles under a white band
    "mtf_eta10": {"suit": (56, 56, 60), "camo": None, "vest": (32, 32, 35), "pad": (66, 66, 70),
                  "helm": (26, 26, 28), "head": "blind", "lens": (10, 10, 12), "patch": (236, 236, 230),
                  "glove": (22, 22, 24), "gun": "mp5", "tag": "ETA-10"},
    # Beta-7: yellow encapsulating hazmat suit, black taped cuffs and boots, big face
    # window, twin-filter respirator, biohazard mark on the chest, air bottle on the back
    "mtf_b7": {"suit": (220, 188, 52), "camo": None, "vest": (44, 44, 44), "pad": (196, 166, 44),
               "helm": (220, 188, 52), "head": "hazmat", "lens": (178, 206, 212), "patch": (34, 34, 34),
               "glove": (30, 30, 30), "gun": "mp5", "tag": "B-7", "novest": True, "bottle": True},
    # Epsilon-9: aluminised proximity jacket and hood with a gold visor over tan trousers,
    # twin fuel tanks, flamethrower
    "mtf_e9": {"suit": (186, 190, 196), "legs": (160, 136, 98), "camo": None, "vest": (88, 74, 56),
               "pad": (150, 128, 94), "helm": (196, 200, 206), "head": "fire", "lens": (222, 176, 64),
               "patch": (214, 72, 30), "glove": (120, 96, 66), "gun": "flamer", "tag": "E-9", "tanks": True,
               "foil": True},
    # Nu-7: olive camouflage, heavy segmented armour, big pauldrons, neck guard, helmet with
    # a full tinted face shield, light machine gun
    "mtf_n7": {"suit": (84, 92, 62), "camo": [(62, 70, 46), (110, 110, 78)], "vest": (58, 64, 44),
               "pad": (70, 78, 52), "helm": (66, 74, 50), "head": "shield", "lens": (34, 40, 34),
               "patch": (184, 40, 34), "glove": (40, 36, 30), "gun": "lmg", "tag": "N-7", "heavy": True},
}


def _blurm(m, r):
    return np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r * S)),
                      np.float32) / 255.0


def _camo(f, m, cols, seed):
    """Blotchy two-tone camouflage inside mask m."""
    for k, c in enumerate(cols):
        n = _noise(2.2, seed + k * 5, 1.0, 1.3)
        blot = (n > 0.58 - k * 0.04).astype(np.float32) * m
        f._paint(_blurm(blot, 0.004) * m, c)


def flamer(f, x0, y0, length, angle=0.0):
    """Flamethrower wand: shrouded steel tube, valve block with two grips, igniter, hose."""
    c, s_ = np.cos(angle), np.sin(angle)

    def T(pts):
        return [(x0 + (x * c - y * s_) * length, y0 + (x * s_ + y * c) * length) for x, y in pts]
    f.ink(line(T([(0.22, 0.04), (0.04, 0.16), (-0.08, 0.06)]), 0.018), (30, 30, 32))           # hose
    panel(f, poly(T([(0.2, -0.01), (0.42, -0.01), (0.42, 0.075), (0.2, 0.075)])), (58, 58, 62), edge=(14, 14, 16),
          tex="hard", shadow=0.4)                                                                 # valve block
    panel(f, poly(T([(0.42, 0.0), (0.92, 0.0), (0.92, 0.055), (0.42, 0.055)])), (150, 152, 158), edge=(26, 26, 28),
          tex="hard", shadow=0.4)                                                                 # tube
    for k in range(5):                                                                            # heat shroud slots
        x = 0.5 + k * 0.08
        f.ink(line(T([(x, 0.012), (x + 0.03, 0.012)]), 0.006), (40, 40, 44))
    panel(f, poly(T([(0.92, -0.025), (1.0, -0.025), (1.0, 0.08), (0.92, 0.08)])), (40, 40, 42), edge=(8, 8, 8),
          tex="hard")
    f.glaze(_soft(f, ell(*T([(1.04, 0.028)])[0], 0.022), 0.012), (255, 160, 50), 0.95)          # pilot flame
    f.glaze(_soft(f, ell(*T([(1.04, 0.028)])[0], 0.01), 0.006), (255, 240, 200), 0.9)
    for gx in (0.26, 0.62):                                                                       # grips
        panel(f, poly(T([(gx, 0.055), (gx + 0.06, 0.055), (gx + 0.045, 0.2), (gx - 0.01, 0.2)])), (32, 32, 34),
              edge=(8, 8, 8), tex="hard")


def lmg(f, x0, y0, length, angle=0.0):
    """Light machine gun: skeleton stock, long receiver with a box magazine and a belt,
    carry handle, ribbed barrel, bipod folded under."""
    c, s_ = np.cos(angle), np.sin(angle)

    def T(pts):
        return [(x0 + (x * c - y * s_) * length, y0 + (x * s_ + y * c) * length) for x, y in pts]
    blk, edge = (34, 36, 32), (8, 8, 8)
    panel(f, poly(T([(0.0, 0.03), (0.24, 0.03), (0.26, 0.11), (0.06, 0.16), (0.0, 0.15)])), blk, edge=edge,
          tex="hard", shadow=0.45)                                                                 # stock
    panel(f, poly(T([(0.24, -0.01), (0.62, -0.01), (0.62, 0.09), (0.24, 0.09)])), (44, 46, 40), edge=edge,
          tex="hard", shadow=0.45)                                                                 # receiver
    panel(f, poly(T([(0.36, 0.09), (0.52, 0.09), (0.52, 0.25), (0.36, 0.25)])), (70, 74, 56), edge=edge,
          tex="hard", shadow=0.45)                                                                 # box mag
    f.ink(line(T([(0.38, 0.17), (0.5, 0.17)]), 0.006), (40, 44, 32))
    panel(f, poly(T([(0.28, 0.09), (0.33, 0.09), (0.31, 0.22), (0.26, 0.22)])), blk, edge=edge, tex="hard")  # grip
    panel(f, poly(T([(0.4, -0.06), (0.52, -0.06), (0.52, -0.01), (0.4, -0.01)])), blk, edge=edge, tex="hard")  # handle
    panel(f, poly(T([(0.62, 0.01), (0.98, 0.01), (0.98, 0.06), (0.62, 0.06)])), (52, 54, 56), edge=edge,
          tex="hard")                                                                              # barrel
    for k in range(6):
        x = 0.66 + k * 0.045
        f.ink(line(T([(x, 0.012), (x, 0.058)]), 0.006), (26, 26, 28))
    panel(f, poly(T([(0.98, 0.0), (1.04, 0.0), (1.04, 0.07), (0.98, 0.07)])), (28, 28, 30), edge=edge, tex="hard")
    f.ink(line(T([(0.8, 0.06), (0.62, 0.12)]), 0.01), blk)                                         # bipod


def _bio(f, cx, cy, r, colour):
    """Biohazard-style mark: three rings around a centre ring."""
    for k in range(3):
        a = -np.pi / 2 + k * 2 * np.pi / 3
        x, y = cx + np.cos(a) * r * 0.45, cy + np.sin(a) * r * 0.45
        f.ink(lambda d, x=x, y=y: d.ellipse([P(x - r * 0.42, y - r * 0.42), P(x + r * 0.42, y + r * 0.42)], outline=255,
                                            width=max(2, int(r * 0.16 * S))), colour)
    f.ink(lambda d: d.ellipse([P(cx - r * 0.3, cy - r * 0.3), P(cx + r * 0.3, cy + r * 0.3)], outline=255,
                              width=max(2, int(r * 0.12 * S))), colour)


def mtf_operative(cfg):
    def draw(f, v, view, skin, rng):
        suit, vest_c, pad = cfg["suit"], cfg["vest"], cfg["pad"]
        legs = cfg.get("legs", suit)
        heavy = cfg.get("heavy", False)
        glove = cfg["glove"]
        split = BODY_TOP + 0.33
        yy, xx = _rows()
        bm = body_mask(f, view)
        seed = 300 + v * 13 + len(cfg["tag"])
        # ---- Back kit drawn behind the body for the side view
        if cfg.get("tanks") and view == "e":
            panel(f, rrect(0.27, BODY_TOP + 0.02, 0.39, split + 0.1, 0.05), (196, 58, 34), edge=(60, 18, 10),
                  tex="hard", shadow=0.4)
        if cfg.get("bottle") and view == "e":
            panel(f, rrect(0.29, BODY_TOP + 0.04, 0.38, split + 0.02, 0.04), (120, 136, 150), edge=(30, 36, 40),
                  tex="hard", shadow=0.4)
        # ---- Suit: jacket over trousers, camouflage, folds
        f.part(bm, suit, tex="cloth")
        if legs != suit:
            f.part(bm * (yy > split), legs, outline=False, tex="cloth")
        if cfg.get("camo"):
            _camo(f, bm, cfg["camo"], seed)
        if cfg.get("foil"):
            # Aluminised cloth: vertical bright and dark sheen bands on the jacket
            top = bm * (yy < split)
            band = (np.sin((xx * 9.0 + _noise(1.4, seed, 1.0, 4.0) * 1.2) * np.pi) * 0.5 + 0.5)
            f.glaze(top * (band > 0.7), (250, 252, 255), 0.45)
            f.darken(top * (band < 0.2), 0.18)
            f.ink(bm * (np.abs(yy - split) < 0.012), (90, 92, 96))
        trouser_legs(f, view, split, legs)
        wrinkles(f, view, split)
        # ---- Knee pads and boots
        if view != "n":
            for x in ([0.39, 0.61] if view == "s" else [0.57]):
                kp = f.mask(rrect(x - 0.06, split + 0.13, x + 0.06, split + 0.22, 0.03))
                panel(f, kp, pad, edge=darker(pad, 0.45), tex="hard", shadow=0.35)
                f.ink(kp * (np.abs(yy - (split + 0.175)) < 0.004), darker(pad, 0.6))
        boot_c = (24, 22, 20) if not cfg.get("novest") else (20, 20, 20)
        boots = bm * (yy > BODY_BOT - 0.075)
        f.part(boots, boot_c, outline=False, tex="hard")
        f.ink(bm * (np.abs(yy - (BODY_BOT - 0.075)) < 0.004), (70, 70, 72))
        if view == "s":
            for x in (0.39, 0.61):
                for k in range(3):                              # laces
                    f.ink(line([(x - 0.025, BODY_BOT - 0.065 + k * 0.016), (x + 0.025, BODY_BOT - 0.065 + k * 0.016)],
                               0.004), (90, 88, 84))
        if cfg.get("novest"):
            # Hazmat: taped ankle seams, chest zip with storm flap, taped wrists later
            f.ink(bm * (np.abs(yy - (BODY_BOT - 0.1)) < 0.012), (26, 26, 26))
            if view == "s":
                flap = f.mask(rrect(0.485, BODY_TOP + 0.03, 0.53, split + 0.08, 0.01)) * bm
                panel(f, flap, darker(suit, 0.9), edge=darker(suit, 0.6), tex="cloth", shadow=0.25)
                _bio(f, 0.38, BODY_TOP + 0.12, 0.05, (24, 24, 24))
            f.ink(bm * (np.abs(yy - split) < 0.01), (40, 40, 40))
        # ---- Arms (sleeves), so the gloves on the weapon have something to belong to
        arms(f, view, suit, skin, hand=glove)
        if cfg.get("novest"):
            for sx in ((-1, 1) if view != "e" else (0,)):
                x = 0.5 + sx * 0.25 if view != "e" else 0.515
                f.ink(f.mask(rrect(x - 0.07, BODY_TOP + 0.4, x + 0.07, BODY_TOP + 0.43, 0.01)) * bm, (26, 26, 26))
        # ---- Carrier / armour
        if not cfg.get("novest"):
            vw = (0.23 if heavy else 0.19) if view != "e" else (0.17 if heavy else 0.15)
            vx = 0.5 if view != "e" else 0.51
            vb = split + (0.04 if heavy else 0.005)
            vest = f.mask(rrect(vx - vw, BODY_TOP + 0.015, vx + vw, vb, 0.04)) * bm
            panel(f, vest, vest_c, edge=darker(vest_c, 0.4), shadow=0.45)
            if heavy:
                # Chest plate plus segmented belly plates
                panel(f, f.mask(rrect(vx - vw + 0.03, BODY_TOP + 0.04, vx + vw - 0.03, BODY_TOP + 0.17, 0.03)) * vest,
                      lighter(vest_c, 1.12), edge=darker(vest_c, 0.4), tex="hard", shadow=0.4)
                for k in range(3):
                    y = BODY_TOP + 0.19 + k * 0.05
                    panel(f, f.mask(rrect(vx - vw + 0.04, y, vx + vw - 0.04, y + 0.042, 0.015)) * vest,
                          lighter(vest_c, 1.06), edge=darker(vest_c, 0.45), tex="hard", shadow=0.3)
                if view == "s":                                  # groin guard
                    panel(f, poly([(0.42, vb), (0.58, vb), (0.56, vb + 0.1), (0.5, vb + 0.12), (0.44, vb + 0.1)]),
                          vest_c, edge=darker(vest_c, 0.4), tex="hard", shadow=0.4)
            elif view == "s":
                # Three magazine pouches with flaps and the mag tops peeking out
                for k in range(3):
                    px = 0.5 + (k - 1) * 0.1
                    pm = f.mask(rrect(px - 0.04, BODY_TOP + 0.17, px + 0.04, BODY_TOP + 0.27, 0.012))
                    panel(f, pm, lighter(vest_c, 1.08), edge=darker(vest_c, 0.35), tex="cloth", shadow=0.35)
                    panel(f, rrect(px - 0.042, BODY_TOP + 0.16, px + 0.042, BODY_TOP + 0.195, 0.01),
                          lighter(vest_c, 1.18), edge=darker(vest_c, 0.35), tex="cloth", shadow=0.3)
                    f.ink(ell(px, BODY_TOP + 0.18, 0.008), (110, 110, 110))
                # Admin panel with the unit tag
                panel(f, rrect(0.43, BODY_TOP + 0.06, 0.57, BODY_TOP + 0.13, 0.01), lighter(vest_c, 1.12),
                      edge=darker(vest_c, 0.35), tex="cloth", shadow=0.3)
                _text(f, cfg["tag"], 0.5, BODY_TOP + 0.098, 0.04, (200, 200, 196))
            elif view == "e":
                panel(f, rrect(0.55, BODY_TOP + 0.16, 0.65, BODY_TOP + 0.27, 0.012), lighter(vest_c, 1.08),
                      edge=darker(vest_c, 0.35), tex="cloth", shadow=0.35)
            else:
                # Back: hydration pouch and a drag handle
                panel(f, rrect(0.4, BODY_TOP + 0.08, 0.6, split - 0.04, 0.03), lighter(vest_c, 1.08),
                      edge=darker(vest_c, 0.35), tex="cloth", shadow=0.35)
                f.ink(line([(0.45, BODY_TOP + 0.03), (0.5, BODY_TOP + 0.0), (0.55, BODY_TOP + 0.03)], 0.012),
                      darker(vest_c, 0.5))
            # Radio on the shoulder strap, antenna up past the shoulder
            if view != "n" and not heavy:
                rx = 0.38 if view == "s" else 0.47
                panel(f, rrect(rx - 0.025, BODY_TOP + 0.03, rx + 0.025, BODY_TOP + 0.1, 0.008), (26, 26, 28),
                      edge=(6, 6, 6), tex="hard")
                f.ink(line([(rx + 0.012, BODY_TOP + 0.03), (rx + 0.02, BODY_TOP - 0.09)], 0.006), (20, 20, 22))
        belt(f, view, split + 0.01, (24, 24, 26), (64, 66, 70))
        if view == "s":
            for x in (0.33, 0.67):                               # belt pouches
                panel(f, rrect(x - 0.035, split + 0.02, x + 0.035, split + 0.08, 0.01), darker(vest_c, 1.1) if not
                      cfg.get("novest") else (36, 36, 36), edge=(10, 10, 10), tex="cloth", shadow=0.3)
        # ---- Back kit drawn over the body for the back view
        if cfg.get("tanks") and view == "n":
            panel(f, rrect(0.36, BODY_TOP + 0.0, 0.64, BODY_TOP + 0.05, 0.015), (60, 60, 64), edge=(14, 14, 16),
                  tex="hard")                                                     # yoke
            for x in (0.42, 0.58):
                panel(f, rrect(x - 0.07, BODY_TOP + 0.04, x + 0.07, split + 0.1, 0.065), (196, 58, 34),
                      edge=(60, 18, 10), tex="hard", shadow=0.45)
                f.glaze(_soft(f, rrect(x - 0.05, BODY_TOP + 0.07, x - 0.025, split + 0.05, 0.01), 0.005),
                        (255, 220, 200), 0.45)
                f.ink(f.mask(rrect(x - 0.07, BODY_TOP + 0.2, x + 0.07, BODY_TOP + 0.215, 0.002)), (230, 230, 230))
                panel(f, ell(x, BODY_TOP + 0.035, 0.022), (180, 182, 186), edge=(30, 30, 30), tex="hard")
            f.ink(line([(0.58, split + 0.1), (0.68, split + 0.14), (0.74, split + 0.05)], 0.016), (30, 30, 32))
        if cfg.get("bottle") and view == "n":
            panel(f, rrect(0.42, BODY_TOP + 0.03, 0.58, split + 0.04, 0.07), (120, 136, 150), edge=(30, 36, 40),
                  tex="hard", shadow=0.45)
            panel(f, ell(0.5, BODY_TOP + 0.035, 0.026), (40, 40, 42), edge=(8, 8, 8), tex="hard")
            f.ink(line([(0.42, BODY_TOP + 0.08), (0.58, BODY_TOP + 0.08)], 0.008), (30, 30, 30))
        if cfg.get("tanks") and view == "s":
            for x in (0.4, 0.6):                                 # harness straps
                f.ink(line([(x, BODY_TOP + 0.01), (x, split)], 0.014), (56, 46, 34))
        # ---- Shoulders: pads or pauldrons with the unit flash
        k = 1.22 if heavy else 1.0
        if view != "e":
            for sx in (-1, 1):
                sh = poly([(0.5 + sx * 0.1, BODY_TOP - 0.015), (0.5 + sx * 0.25 * k, BODY_TOP + 0.025),
                           (0.5 + sx * 0.27 * k, BODY_TOP + 0.13 * k), (0.5 + sx * 0.17, BODY_TOP + 0.12 * k),
                           (0.5 + sx * 0.09, BODY_TOP + 0.05)])
                panel(f, sh, pad, edge=darker(pad, 0.45), tex="hard", shadow=0.45)
                if heavy:
                    f.ink(line([(0.5 + sx * 0.14, BODY_TOP + 0.07), (0.5 + sx * 0.29, BODY_TOP + 0.1)], 0.006),
                          darker(pad, 0.55))
            px = 0.5 - 0.2 * k if view == "s" else 0.5 + 0.2 * k
            panel(f, rrect(px - 0.032, BODY_TOP + 0.05, px + 0.032, BODY_TOP + 0.095, 0.01), cfg["patch"],
                  edge=darker(cfg["patch"], 0.45), tex="hard")
            f.ink(line([(px - 0.02, BODY_TOP + 0.085), (px, BODY_TOP + 0.06), (px + 0.02, BODY_TOP + 0.085)], 0.005),
                  lighter(cfg["patch"], 1.5) if sum(cfg["patch"]) < 300 else darker(cfg["patch"], 0.4))
        else:
            panel(f, ell(0.5, BODY_TOP + 0.07, 0.1 * k, 0.075 * k), pad, edge=darker(pad, 0.45), tex="hard",
                  shadow=0.45)
            panel(f, rrect(0.468, BODY_TOP + 0.05, 0.532, BODY_TOP + 0.095, 0.01), cfg["patch"],
                  edge=darker(cfg["patch"], 0.45), tex="hard")
        if heavy and view != "n":
            # Neck guard collar
            panel(f, rrect(0.4 if view == "s" else 0.43, BODY_TOP - 0.035, 0.6 if view == "s" else 0.62,
                           BODY_TOP + 0.03, 0.02), lighter(vest_c, 1.1), edge=darker(vest_c, 0.4), tex="hard",
                  shadow=0.4)
        # ---- Weapon and the gloved hands holding it
        gun = {"flamer": flamer, "lmg": lmg}.get(cfg["gun"], mp5)
        if view == "s":
            gun(f, 0.22, BODY_TOP + 0.3, 0.6 if cfg["gun"] != "mp5" else 0.56, angle=-0.28)
            _hand(f, 0.37, BODY_TOP + 0.33, glove, skin)
            _hand(f, 0.6, BODY_TOP + 0.24, glove, skin)
        elif view == "e":
            gun(f, 0.32, BODY_TOP + 0.19, 0.64 if cfg["gun"] != "mp5" else 0.6, angle=0.0)
            _hand(f, 0.53, BODY_TOP + 0.31, glove, skin)
            _hand(f, 0.74, BODY_TOP + 0.24, glove, skin)
        # ---- Head gear
        head_k = cfg["head"]
        hood = cfg["helm"]
        lens = cfg["lens"]
        cx = HX if view == "s" else HX + 0.07
        half = 0.15 if view == "s" else 0.1
        if head_k in ("hazmat", "fire"):
            # Full hood that falls onto the shoulders
            f.part(poly([(HX - HR - 0.05, HY + 0.08), (HX + HR + 0.05, HY + 0.08), (HX + HR + 0.09, BODY_TOP + 0.06),
                         (HX - HR - 0.09, BODY_TOP + 0.06)]), darker(hood, 0.92), tex="cloth")
            f.part(f.mask(ell(HX, HY + 0.005, HR + 0.04, HR + 0.035)), hood,
                   tex="cloth" if head_k == "hazmat" else "hard")
            if head_k == "fire":
                f.glaze(_soft(f, ell(HX - 0.06, HY - 0.08, 0.05, 0.03), 0.01), (255, 255, 255), 0.6)
            if view == "n":
                f.ink(f.mask(ell(HX, HY + 0.005, HR + 0.04, HR + 0.035)) * (np.abs(yy - (HY + 0.05)) < 0.005),
                      darker(hood, 0.6))
                return
            if head_k == "hazmat":
                win = f.mask(ell(cx, HY - 0.005, half * 0.95, 0.1))
                panel(f, win, lens, edge=(50, 56, 56), tex="hard", shadow=0.25)
                f.part(win * f.mask(ell(cx, HY - 0.01, half * 0.7, 0.07)), skin, outline=False, tex="skin")
                for ex_ in ((cx - 0.045, cx + 0.045) if view == "s" else (cx + 0.03,)):
                    f.ink(ell(ex_, HY - 0.025, 0.012), (30, 24, 20))
                f.glaze(win * 0.6, lens, 0.45)
                f.glaze(_soft(f, ell(cx - half * 0.45, HY - 0.06, 0.04, 0.018), 0.006), (255, 255, 255), 0.7)
                panel(f, ell(cx, HY + 0.06, 0.055, 0.042), (34, 34, 36), edge=(8, 8, 8), tex="hard")
                for gx in ((cx - 0.08, cx + 0.08) if view == "s" else (cx + 0.07,)):
                    panel(f, ell(gx, HY + 0.075, 0.04, 0.038), (70, 72, 76), edge=(10, 10, 10), tex="hard")
                    f.ink(ell(gx, HY + 0.075, 0.018), (30, 30, 32))
            else:
                panel(f, rrect(cx - half, HY - 0.065, cx + half, HY + 0.055, 0.03), lens, edge=darker(lens, 0.4),
                      tex="hard", shadow=0.35)
                f.glaze(_soft(f, rrect(cx - half + 0.015, HY - 0.055, cx + half * 0.3, HY - 0.03, 0.01), 0.005),
                        (255, 246, 210), 0.75)
            return
        if head_k == "blind":
            # Sealed hood, nothing of the face
            f.part(f.mask(ell(HX, HY, HR + 0.012)), hood, tex="cloth")
            if view == "n":
                f.ink(f.mask(ell(HX, HY, HR + 0.012)) * (np.abs(xx - HX) < 0.004), (50, 50, 54))
                f.ink(f.mask(ell(HX, HY, HR + 0.012)) * (np.abs(yy - (HY - 0.01)) < 0.02), cfg["patch"])
                return
            band = f.mask(rrect(HX - HR - 0.02, HY - 0.055, HX + HR + 0.02, HY + 0.02, 0.01)) * f.mask(
                ell(HX, HY, HR + 0.015))
            f.part(band, cfg["patch"], outline=False, tex="cloth")
            for gx in ((cx - 0.065, cx + 0.065) if view == "s" else (cx + 0.035,)):
                panel(f, ell(gx, HY - 0.015, 0.05, 0.042), lens, edge=(0, 0, 0), tex="hard")
                f.glaze(_soft(f, ell(gx - 0.015, HY - 0.032, 0.014, 0.008), 0.004), (180, 180, 190), 0.6)
            f.ink(line([(cx - 0.05, HY + 0.07), (cx + 0.05, HY + 0.07)] if view == "s" else
                       [(cx + 0.0, HY + 0.07), (cx + 0.08, HY + 0.07)], 0.006), (60, 60, 64))   # mouth seam
            return
        # Balaclava, then a ballistic helmet with a brim, rails, ear cup and mounts
        f.part(ell(HX, HY, HR), (28, 28, 30), tex="cloth")
        shell = f.mask(ell(HX, HY - 0.02, HR + 0.035, HR + 0.03)) * (yy < HY - 0.025)
        f.part(shell, hood, tex="hard")
        f.ink(shell * (np.abs(yy - (HY - 0.03)) < 0.008), darker(hood, 0.5))           # brim
        if cfg.get("camo"):
            _camo(f, shell, cfg["camo"], seed + 3)
        if view == "e":
            panel(f, ell(HX - 0.02, HY + 0.01, 0.05, 0.06), (34, 34, 36), edge=(8, 8, 8), tex="hard")  # ear cup
            f.ink(line([(HX + 0.04, HY - 0.06), (HX + 0.14, HY - 0.08)], 0.008), darker(hood, 0.55))   # rail
        elif view == "s":
            for sx in (-1, 1):
                panel(f, ell(HX + sx * (HR + 0.025), HY + 0.01, 0.03, 0.055), (34, 34, 36), edge=(8, 8, 8),
                      tex="hard")
        else:
            panel(f, rrect(HX - 0.05, HY - 0.12, HX + 0.05, HY - 0.07, 0.01), darker(hood, 0.8),
                  edge=darker(hood, 0.5), tex="cloth")                               # back patch
            f.glaze(_soft(f, ell(HX, HY - 0.155, 0.018), 0.006), (120, 255, 140), 0.8)  # IR strobe
            return
        if cfg.get("nvg"):
            # Flip-up night vision mount on the front of the helmet
            mx = HX if view == "s" else HX + 0.12
            panel(f, rrect(mx - 0.035, HY - 0.17, mx + 0.035, HY - 0.115, 0.01), (30, 30, 32), edge=(6, 6, 6),
                  tex="hard")
            for gx in ((mx - 0.03, mx + 0.03) if view == "s" else (mx + 0.01,)):
                panel(f, ell(gx, HY - 0.19, 0.022, 0.025), (24, 24, 26), edge=(6, 6, 6), tex="hard")
        if head_k == "goggles":
            for gx in ((cx - 0.06, cx + 0.06) if view == "s" else (cx + 0.04,)):
                panel(f, ell(gx, HY + 0.0, 0.055, 0.04), lens, edge=(14, 14, 16), tex="hard", shadow=0.35)
                f.glaze(_soft(f, ell(gx - 0.02, HY - 0.015, 0.018, 0.01), 0.004), (230, 240, 255), 0.6)
            if view == "s":
                f.ink(line([(cx - 0.005, HY), (cx + 0.005, HY)], 0.012), (14, 14, 16))
        elif head_k == "shield":
            # Full tinted face shield hanging from the brim
            panel(f, rrect(cx - half - 0.02, HY - 0.035, cx + half + 0.02, HY + 0.13, 0.04), lens,
                  edge=darker(lens, 0.4), tex="hard", shadow=0.4)
            f.glaze(_soft(f, rrect(cx - half, HY - 0.025, cx + half * 0.2, HY + 0.0, 0.01), 0.005),
                    (200, 220, 200), 0.5)
    draw.__name__ = "mtf_" + cfg["tag"].replace("-", "")
    return draw


ROLES = {"dclass": dclass, "researcher": researcher, "janitor": janitor, "guard": guard, "employee": employee,
         "engineer": engineer, "doctor": doctor}
ROLES.update({name: mtf_operative(cfg) for name, cfg in MTF.items()})

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if not sys.argv[1:]:
        for old in os.listdir(OUT):
            if old.endswith(".png"):
                os.remove(os.path.join(OUT, old))
    only = sys.argv[1:]
    for name, fn in ROLES.items():
        if only and name not in only:
            continue
        for v in range(VARIANTS):
            for view in ("s", "n", "e"):
                person(fn, v, view).save("%s_%d_%s" % (name, v, view))
        print("wrote", name)
