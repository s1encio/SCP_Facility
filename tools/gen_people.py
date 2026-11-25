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
    """Painted, near-photographic face inside the outlined head: rounded skin
    shading, eye sockets, eyes with iris and catchlight, brows, a nose made of
    light and shadow, lips, ear and jaw shading."""
    yy, xx = _rows()
    head_m = f.mask(ell(HX, HY, HR))
    lip = tuple(int(c * 0.72 + r * 0.28) for c, r in zip(skin, (175, 85, 80)))
    eye_c = EYE_COLOURS[rng.integers(len(EYE_COLOURS))] if sum(skin) > 450 else EYE_COLOURS[(rng.integers(2) * 4)]

    tone = float(np.clip(sum(skin) / 600.0, 0.45, 1.0))       # darker skin: gentler shadows

    def dk(m, a):
        f.darken(m * head_m, a * (0.45 + 0.55 * tone))

    def gl(m, c, a):
        f.glaze(m * head_m, c, a)
    # Form: a sphere lit from the upper left, darker toward the jaw and the far side
    d = np.sqrt(((xx - HX + 0.045) / HR) ** 2 + ((yy - HY + 0.05) / HR) ** 2)
    dk(np.clip(d - 0.5, 0, 1) * 1.1, 0.4)
    gl(_soft(f, ell(HX - 0.05, HY - 0.06, 0.07, 0.05), 0.03), lighter(skin, 1.12 + 0.25 * (1 - tone)), 0.35)
    # Sheen on forehead, nose and cheekbones (reads strongly on darker skin)
    for c in ((HX - 0.04, HY - 0.07, 0.035, 0.02), (HX - 0.005, HY + 0.05, 0.01, 0.02),
              (HX - 0.075, HY + 0.045, 0.02, 0.012)):
        gl(_soft(f, ell(*c), 0.01), lighter(skin, 1.35), 0.18 + 0.25 * (1 - tone))
    # Skin texture: faint mottling
    f.darken(head_m * (_noise(0.4, 21) - 0.5).clip(0, 1) * 0.6, 0.12)
    if view == "n":
        dk(_soft(f, ell(HX, HY + HR, HR * 0.8, 0.05), 0.02), 0.25)
        return
    if view == "s":
        ey = HY + 0.01
        ex = (HX - 0.062, HX + 0.062)
        for x in ex:
            dk(_soft(f, ell(x, ey - 0.006, 0.044, 0.03), 0.016), 0.28)                       # socket
        for x in (HX - 0.088, HX + 0.088):
            gl(_soft(f, ell(x, HY + 0.065, 0.038, 0.028), 0.02), (214, 120, 110), 0.14)       # cheeks
        dk(_soft(f, ell(HX - 0.1, HY + 0.1, 0.03, 0.05), 0.02), 0.12)                          # cheekbone shade
        dk(_soft(f, ell(HX + 0.1, HY + 0.1, 0.035, 0.05), 0.02), 0.22)
        # Nose: lit bridge, shaded side, shadow beneath, nostrils
        gl(_soft(f, line([(HX - 0.006, HY + 0.0), (HX - 0.006, HY + 0.065)], 0.01), 0.006), lighter(skin, 1.2), 0.45)
        dk(_soft(f, ell(HX + 0.017, HY + 0.045, 0.011, 0.034), 0.01), 0.28)
        dk(_soft(f, ell(HX + 0.003, HY + 0.088, 0.03, 0.011), 0.008), 0.35)
        gl(_soft(f, ell(HX - 0.004, HY + 0.07, 0.011, 0.009), 0.006), lighter(skin, 1.22), 0.4)
        for sx in (-1, 1):
            dk(_soft(f, ell(HX + sx * 0.014, HY + 0.081, 0.008, 0.005), 0.003), 0.6)
        # Mouth: upper lip in shadow, fuller lit lower lip, the line between, shadow under
        gl(_soft(f, ell(HX, HY + 0.114, 0.033, 0.008), 0.004), darker(lip, 0.85), 0.75)
        gl(_soft(f, ell(HX, HY + 0.125, 0.029, 0.01), 0.004), lip, 0.7)
        gl(_soft(f, ell(HX - 0.008, HY + 0.123, 0.01, 0.004), 0.003), lighter(lip, 1.25), 0.5)
        dk(_soft(f, line([(HX - 0.034, HY + 0.118), (HX, HY + 0.12), (HX + 0.034, HY + 0.118)], 0.005), 0.002), 0.6)
        dk(_soft(f, ell(HX, HY + 0.142, 0.025, 0.008), 0.006), 0.25)
        dk(_soft(f, ell(HX, HY + 0.17, 0.07, 0.025), 0.015), 0.25)                             # under the chin
        # Eyes
        for x in ex:
            sclera = f.mask(ell(x, ey, 0.026, 0.0125)) * head_m
            f._paint(sclera, (226, 222, 214))
            f.darken(sclera * _soft(f, ell(x, ey - 0.012, 0.03, 0.01), 0.006), 0.35)          # lid shadow
            ix = x + 0.002
            iris = f.mask(ell(ix, ey + 0.001, 0.0115)) * sclera
            f._paint(iris, eye_c)
            f.darken(iris * f.mask(ring_mask(ix, ey + 0.001, 0.008, 0.0115)), 0.35)
            f._paint(f.mask(ell(ix, ey + 0.001, 0.0052)) * sclera, (12, 10, 10))
            f._paint(f.mask(ell(ix - 0.004, ey - 0.004, 0.0025)) * sclera, (250, 250, 250))
            gl(_soft(f, line([(x - 0.03, ey + 0.002), (x - 0.012, ey - 0.012), (x + 0.012, ey - 0.013),
                              (x + 0.03, ey + 0.001)], 0.006), 0.002), (40, 28, 24), 0.85)  # lash line
            dk(_soft(f, line([(x - 0.026, ey - 0.02), (x, ey - 0.027), (x + 0.026, ey - 0.02)], 0.004), 0.004), 0.25)
            dk(_soft(f, line([(x - 0.022, ey + 0.014), (x + 0.022, ey + 0.014)], 0.003), 0.004), 0.15)
        # Brows: feathered strokes
        for x, sx in zip(ex, (-1, 1)):
            m = _soft(f, line([(x - 0.034, ey - 0.03 + (0.004 if sx < 0 else 0)), (x - 0.005 * sx, ey - 0.042),
                               (x + 0.033, ey - 0.033 + (0.004 if sx > 0 else 0))], 0.011), 0.004)
            gl(m * (0.75 + 0.5 * _noise(0.6, 22)), darker(hair_c, 0.9), 0.85)
        if stubble:
            jaw = f.mask(ell(HX, HY + 0.07, HR * 0.95, HR * 0.75)) * (yy > HY + 0.06)
            jaw *= 1 - f.mask(ell(HX, HY + 0.12, 0.04, 0.02))
            gl(_soft(f, jaw, 0.01) * (_noise(0.3, 23) > 0.55), darker(hair_c, 0.8), 0.45)
    elif view == "e":
        ey = HY + 0.01
        x = HX + 0.105
        dk(_soft(f, ell(x, ey - 0.005, 0.03, 0.028), 0.014), 0.25)
        sclera = f.mask(ell(x + 0.005, ey, 0.014, 0.011)) * head_m
        f._paint(sclera, (226, 222, 214))
        f._paint(f.mask(ell(x + 0.012, ey + 0.001, 0.008, 0.0105)) * sclera, eye_c)
        f._paint(f.mask(ell(x + 0.014, ey + 0.001, 0.004, 0.006)) * sclera, (12, 10, 10))
        gl(_soft(f, line([(x - 0.01, ey - 0.008), (x + 0.02, ey - 0.012)], 0.006), 0.002), (40, 28, 24), 0.85)
        gl(_soft(f, line([(x - 0.02, ey - 0.034), (x + 0.025, ey - 0.03)], 0.011), 0.004) *
           (0.75 + 0.5 * _noise(0.6, 22)), darker(hair_c, 0.9), 0.85)
        # Mouth at the front of the face
        gl(_soft(f, ell(HX + 0.135, HY + 0.12, 0.02, 0.009), 0.004), lip, 0.7)
        dk(_soft(f, line([(HX + 0.11, HY + 0.118), (HX + 0.155, HY + 0.118)], 0.005), 0.002), 0.5)
        # Ear: shaded shell with an inner fold
        ear = f.mask(ell(HX - 0.03, HY + 0.02, 0.03, 0.044)) * head_m
        gl(ear, darker(skin, 0.92), 0.6)
        dk(_soft(f, ring_mask(HX - 0.03, HY + 0.02, 0.02, 0.032), 0.004) * ear, 0.35)
        gl(_soft(f, ell(HX - 0.04, HY + 0.005, 0.01, 0.02), 0.004), lighter(skin, 1.15), 0.3)
        dk(_soft(f, ell(HX + 0.02, HY + 0.15, 0.08, 0.03), 0.015), 0.3)                        # jaw shadow
        if stubble:
            jaw = f.mask(ell(HX + 0.05, HY + 0.08, 0.11, 0.07)) * (yy > HY + 0.07)
            gl(_soft(f, jaw, 0.01) * (_noise(0.3, 23) > 0.55), darker(hair_c, 0.8), 0.45)


def ring_mask(cx, cy, r0, r1):
    return lambda d: (d.ellipse([P(cx - r1, cy - r1), P(cx + r1, cy + r1)], fill=255),
                      d.ellipse([P(cx - r0, cy - r0), P(cx + r0, cy + r0)], fill=0))


def nose_profile(f, skin):
    """Side view: the nose sticks out past the head outline."""
    f.part(poly([(HX + HR * 0.86, HY - 0.0), (HX + HR + 0.03, HY + 0.07), (HX + HR + 0.012, HY + 0.085),
                 (HX + HR * 0.86, HY + 0.085)]), skin, tex="skin", drop=0)
    f.part(f.mask(ell(HX + HR * 0.75, HY + 0.045, 0.035, 0.05)), skin, outline=False, tex="skin")


def eyes(f, view, glasses=False):
    """Thin wire-frame glasses (the eyes themselves are painted by face())."""
    if not glasses:
        return
    frame = (40, 36, 34)
    if view == "s":
        for sx in (-1, 1):
            cx = HX + sx * 0.062
            lens = f.mask(lambda d, cx=cx: d.rounded_rectangle([P(cx - 0.042, HY - 0.018), P(cx + 0.042, HY + 0.04)],
                                                               radius=0.016 * S, fill=255))
            f.glaze(lens, (200, 220, 235), 0.12)
            f.glaze(_soft(f, line([(cx - 0.03, HY + 0.03), (cx - 0.01, HY - 0.01)], 0.008), 0.003) * lens,
                    (255, 255, 255), 0.35)
            f.ink(lambda d, cx=cx: d.rounded_rectangle([P(cx - 0.042, HY - 0.018), P(cx + 0.042, HY + 0.04)],
                                                       radius=0.016 * S, outline=255, width=int(0.007 * S)), frame)
        f.ink(line([(HX - 0.02, HY - 0.002), (HX, HY - 0.008), (HX + 0.02, HY - 0.002)], 0.006), frame)
    elif view == "e":
        f.ink(lambda d: d.rounded_rectangle([P(HX + 0.1, HY - 0.018), P(HX + 0.135, HY + 0.04)],
                                            radius=0.01 * S, outline=255, width=int(0.007 * S)), frame)
        f.ink(line([(HX + 0.1, HY + 0.0), (HX - 0.03, HY - 0.005)], 0.006), frame)


def beard(f, colour, view):
    """Full beard: soft-edged and stippled like real facial hair."""
    head_m = f.mask(ell(HX, HY, HR))
    yy, xx = _rows()
    if view == "s":
        m = f.mask(lambda d: d.chord([P(HX - HR, HY - HR * 0.55), P(HX + HR, HY + HR)], 15, 165, fill=255))
        m *= 1 - f.mask(ell(HX, HY + 0.122, 0.034, 0.013))
    elif view == "e":
        m = f.mask(ell(HX + 0.05, HY + 0.095, 0.115, 0.075)) * (yy > HY + 0.04)
    else:
        return
    m = _soft(f, m * head_m, 0.006) * head_m
    tex = 0.7 + 0.3 * _noise(0.3, 24) + 0.15 * (_noise(1.0, 25, 1.0, 6.0) - 0.5)
    f.glaze(m * np.clip(tex, 0, 1), colour, 0.92)
    f.darken(m * _soft(f, ell(HX + 0.04, HY + 0.14, 0.1, 0.05), 0.02), 0.25)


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
    arms(f, view, shirt, skin, short=True)
    sleeve_hems(f, view, shirt)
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
    if view == "e":
        nose_profile(f, skin)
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
    arms(f, view, jacket, skin)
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
    if view == "e":
        nose_profile(f, skin)
    face(f, view, skin, HAIR[[0, 3, 0, 2][v]], rng, stubble=v == 1)
    hair(f, HAIR[[0, 3, 0, 2][v]], [1, 3, 4, 2][v], view)
    if v in (0, 1) and view != "n":
        moustache(f, HAIR[[0, 3][v]], view)
    eyes(f, view, glasses=v in (0, 1, 3))


def moustache(f, colour, view):
    if view == "s":
        m = f.mask(poly([(HX - 0.045, HY + 0.112), (HX - 0.03, HY + 0.095), (HX, HY + 0.098), (HX + 0.03, HY + 0.095),
                         (HX + 0.045, HY + 0.112), (HX + 0.02, HY + 0.106), (HX, HY + 0.108),
                         (HX - 0.02, HY + 0.106)]))
    else:
        m = f.mask(poly([(HX + 0.1, HY + 0.1), (HX + 0.16, HY + 0.095), (HX + 0.165, HY + 0.112),
                         (HX + 0.12, HY + 0.11)]))
    m = _soft(f, m, 0.004)
    f.glaze(m * np.clip(0.75 + 0.35 * (_noise(1.0, 26, 1.0, 5.0) - 0.5), 0, 1), colour, 0.95)


def janitor(f, v, view, skin, rng):
    # Light blue work shirt (collar, placket, pocket with emblem), matching trousers,
    # work belt, dark work shoes
    shirt = (126, 174, 216)
    pants = (104, 150, 196)
    split = BODY_TOP + 0.38
    outfit(f, view, shirt, pants, split)
    trouser_legs(f, view, split, pants)
    shoes(f, view, (34, 30, 28))
    arms(f, view, shirt, skin, short=True)
    sleeve_hems(f, view, shirt)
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
    if view == "e":
        nose_profile(f, skin)
    face(f, view, skin, HAIR[[0, 1, 0, 3][v]], rng, stubble=v in (1, 3))
    hair(f, HAIR[[0, 1, 0, 3][v]], [0, 1, 3, 0][v], view)
    if v == 2:
        beard(f, HAIR[1], view)
    eyes(f, view)


def guard(f, v, view, skin, rng):
    # Tactical: grey fatigues with thigh pockets and knee pads, black plate carrier with
    # webbing straps and shoulder armour, belt with pouches, boots, rifle across the chest,
    # black helmet with a green visor over a balaclava
    grey = (118, 120, 122)
    black = (40, 42, 46)
    split = BODY_TOP + 0.4
    bm = body_mask(f, view)
    f.part(bm, grey, tex="cloth")
    yy, xx = _rows()
    trouser_legs(f, view, split, grey)
    if view != "n":
        kx = [0.38, 0.62] if view == "s" else [0.56]
        for x in kx:
            panel(f, rrect(x - 0.06, split + 0.18, x + 0.06, split + 0.25, 0.025), (58, 60, 64), tex="hard")
            pocket(f, x - (0.01 if view == "s" else 0), split + 0.06, 0.09, 0.08, darker(grey, 0.92))
    shoes(f, view, (20, 20, 22))
    f.part(bm * (yy > BODY_BOT - 0.05), (24, 24, 26), outline=False, tex="hard")              # boot tops
    # Plate carrier
    vest_w = 0.165 if view != "e" else 0.15
    vest = bm * (yy < split - 0.01) * (yy > BODY_TOP + 0.02) * (np.abs(xx - 0.5) < vest_w + (yy - BODY_TOP) * 0.1)
    panel(f, vest, black, edge=(14, 14, 16), shadow=0.4)
    for k in range(3):                                                                       # webbing straps
        y = BODY_TOP + 0.17 + k * 0.06
        f.ink(vest * (np.abs(yy - y) < 0.009), (26, 27, 30))
        f.ink(vest * (np.abs(yy - (y - 0.01)) < 0.003), (62, 64, 68))
    arms(f, view, grey, skin, hand=(26, 26, 28))
    if view != "e":
        for sx in (-1, 1):
            panel(f, ell(0.5 + sx * 0.175, BODY_TOP + 0.09, 0.075, 0.055), (32, 33, 36), tex="hard", shadow=0.4)
    else:
        panel(f, ell(0.52, BODY_TOP + 0.09, 0.07, 0.055), (32, 33, 36), tex="hard", shadow=0.4)
    if view == "s":
        panel(f, rrect(0.36, BODY_TOP + 0.06, 0.46, BODY_TOP + 0.1, 0.006), (210, 210, 200), tex="hard")  # ID patch
    elif view == "n":
        panel(f, rrect(0.36, BODY_TOP + 0.08, 0.64, BODY_TOP + 0.13, 0.008), (210, 210, 200), tex="hard")
    # Belt with pouches
    belt(f, view, split, (22, 22, 24), (90, 92, 96))
    if view != "e":
        for x in (0.32, 0.68):
            panel(f, rrect(x - 0.04, split - 0.005, x + 0.04, split + 0.06, 0.01), (34, 36, 38))
    # Rifle: stock, body, magazine, barrel
    gun = (24, 24, 27)
    if view == "s":
        body_pts = [(0.27, BODY_TOP + 0.31), (0.3, BODY_TOP + 0.26), (0.72, BODY_TOP + 0.16), (0.75, BODY_TOP + 0.21)]
        panel(f, poly(body_pts), gun, edge=(10, 10, 12), tex="hard", shadow=0.45)
        panel(f, poly([(0.47, BODY_TOP + 0.235), (0.53, BODY_TOP + 0.22), (0.55, BODY_TOP + 0.3),
                       (0.5, BODY_TOP + 0.31)]), (34, 34, 38), tex="hard")                       # magazine
        f.ink(line([(0.74, BODY_TOP + 0.18), (0.82, BODY_TOP + 0.16)], 0.014), gun)             # barrel
        f.ink(line([(0.36, BODY_TOP + 0.255), (0.62, BODY_TOP + 0.195)], 0.006), (70, 72, 78))   # rail glint
    elif view == "e":
        panel(f, rrect(0.4, BODY_TOP + 0.16, 0.82, BODY_TOP + 0.235, 0.014), gun, edge=(10, 10, 12), tex="hard",
              shadow=0.45)
        panel(f, rrect(0.57, BODY_TOP + 0.225, 0.62, BODY_TOP + 0.32, 0.01), (34, 34, 38), tex="hard")
        f.ink(line([(0.82, BODY_TOP + 0.19), (0.92, BODY_TOP + 0.19)], 0.014), gun)
        f.ink(line([(0.44, BODY_TOP + 0.17), (0.78, BODY_TOP + 0.17)], 0.006), (70, 72, 78))
    # Head: balaclava, helmet, visor
    f.part(ell(HX, HY, HR), (22, 22, 25), tex="cloth")
    hm = f.mask(ell(HX, HY, HR + 0.03))
    f.part(hm * (yy < HY - 0.02), (36, 38, 42), tex="hard")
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
