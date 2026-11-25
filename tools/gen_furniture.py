#!/usr/bin/env python3
"""Generates the furniture sprites in assets/furniture/ (and the ceiling lamp).

    python3 tools/gen_furniture.py

Each item is built from parts that have a colour/material AND a height. The
renderer then lights the height field: surface normals, soft self-shadows
(a monitor shades the desk, a backrest shades the seat), ambient occlusion in
crevices and specular highlights on shiny materials. Light comes from the
top-left; the front of each item faces the bottom of the image (rotation 0).

128 px per tile, drawn 4x larger and downsampled. Electronics get an extra
<name>_on.png with screens and LEDs lit. The drop shadow on the floor is added
in game so it always falls the right way after rotation.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

from gen_textures import noise, smoothstep

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "furniture")
TILE = 128
K = 4
T = TILE * K                 # canvas pixels per tile

LIGHT = np.array([-0.5, -0.6, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
HEIGHT_PX = 0.22             # pixels of relief per height unit, as a fraction of a tile


def blur(a, sigma):
    return ndimage.gaussian_filter(a, sigma)


class Sprite:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.H, self.W = h * T, w * T
        self.rgb = np.zeros((self.H, self.W, 3), np.float32)
        self.a = np.zeros((self.H, self.W), np.float32)
        self.hgt = np.zeros((self.H, self.W), np.float32)
        self.spec = np.zeros((self.H, self.W), np.float32)
        self.gloss = np.full((self.H, self.W), 20.0, np.float32)
        self.emit = np.zeros((self.H, self.W, 3), np.float32)   # unlit glow (screens, LEDs)

    def P(self, x, y):
        return (x * T, y * T)

    def mask(self, fn):
        img = Image.new("L", (self.W, self.H), 0)
        fn(ImageDraw.Draw(img), self.P)
        return np.asarray(img, np.float32) / 255.0

    def part(self, shape, colour, h, round=0.02, spec=0.0, gloss=20.0, alpha=1.0, dome=False, set_alpha=True,
             hfield=None):
        """Paints a shape with colour at height h. round: how far (tiles) the edges roll off.
        dome: the whole shape bulges (cushions, pillows) instead of a flat top."""
        m = shape if isinstance(shape, np.ndarray) else self.mask(shape)
        m = m * alpha
        if m.max() <= 0:
            return m
        inside = m > 0.5
        if hfield is not None:
            hv = hfield
        elif round > 0:
            d = ndimage.distance_transform_edt(inside) / (round * T)
            prof = np.sqrt(np.clip(d, 0, 1)) if not dome else np.clip(d, 0, 1) ** 0.5
            hv = h - round * (0.9 if not dome else 2.5) * (1 - prof)
        else:
            hv = np.full_like(m, h)
        c = np.asarray(colour, np.float32)
        if c.ndim == 1:
            c = c[None, None, :]
        self.rgb = self.rgb * (1 - m[..., None]) + c * m[..., None]
        self.hgt = self.hgt * (1 - m) + hv * m
        self.spec = self.spec * (1 - m) + spec * m
        self.gloss = self.gloss * (1 - m) + gloss * m
        self.emit *= (1 - m[..., None])
        if set_alpha:
            self.a = np.maximum(self.a, m)
        return m

    def bump(self, m, amount, field):
        """Adds surface relief (weave, grain, creases) inside m."""
        self.hgt += (field - 0.5) * amount * m

    def tint(self, m, mult):
        self.rgb *= (1 + (np.asarray(mult, np.float32)[None, None, :] - 1) * m[..., None])

    def mul(self, m, field):
        self.rgb *= (1 + (field[..., None] - 1) * m[..., None])

    def glow(self, m, colour, spread=0.0, strength=1.0):
        c = np.asarray(colour, np.float32)[None, None, :]
        self.emit += c * m[..., None] * strength
        if spread > 0:
            g = blur(m, spread * T)
            g = g / max(g.max(), 1e-6)
            self.emit += c * (g * strength * 0.35)[..., None] * self.a[..., None]

    # ---------------------------------------------------------------- lighting
    def render(self):
        hp = self.hgt * T * HEIGHT_PX
        gy, gx = np.gradient(hp)
        n = np.dstack([-gx, -gy, np.ones_like(hp)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        diff = np.clip(n @ LIGHT, 0, None) / LIGHT[2]
        # Soft self-shadow: march toward the light, compare heights
        lxy = LIGHT[:2] / np.linalg.norm(LIGHT[:2])
        slope = LIGHT[2] / np.linalg.norm(LIGHT[:2])
        shadow = np.zeros_like(hp)
        pad = int(T * 0.4)
        hpad = np.pad(hp, pad)
        step = max(1, int(T * 0.012))
        for k in range(1, 30):
            dx = int(round(lxy[0] * k * step))
            dy = int(round(lxy[1] * k * step))
            q = hpad[pad + dy:pad + dy + self.H, pad + dx:pad + dx + self.W]
            occl = (q - hp - k * step * slope) / (T * 0.03)
            shadow = np.maximum(shadow, np.clip(occl, 0, 1))
        shadow = blur(shadow, T * 0.006)
        # Ambient occlusion: pixels below their surroundings get darker
        ao = np.clip((blur(hp, T * 0.05) - hp) / (T * 0.04), 0, 1)
        ao = np.maximum(ao, 0.6 * np.clip((blur(hp, T * 0.015) - hp) / (T * 0.012), 0, 1))
        # Specular (Blinn-Phong, viewer straight above)
        half = LIGHT + np.array([0, 0, 1.0])
        half /= np.linalg.norm(half)
        sp = self.spec * np.clip(n @ half, 0, 1) ** self.gloss
        light = (0.32 + 0.68 * diff) * (1 - 0.55 * shadow) * (1 - 0.45 * ao)
        rgb = self.rgb * light[..., None] + sp[..., None] * (1 - 0.7 * shadow[..., None])
        return rgb + self.emit

    def save(self, name):
        os.makedirs(OUT, exist_ok=True)
        rgba = np.dstack([np.clip(self.render(), 0, 1), np.clip(self.a, 0, 1)])
        img = Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA")
        img = img.resize((self.w * TILE, self.h * TILE), Image.LANCZOS)
        img.save(os.path.join(OUT, name + ".png"))
        print("wrote", name)


# ---------------------------------------------------------------- shapes

def rrect(x0, y0, x1, y1, r=0.02):
    return lambda d, P: d.rounded_rectangle([P(x0, y0), P(x1, y1)], radius=max(0, r) * T, fill=255)


def ell(cx, cy, rx, ry=None):
    ry = rx if ry is None else ry
    return lambda d, P: d.ellipse([P(cx - rx, cy - ry), P(cx + rx, cy + ry)], fill=255)


def poly(pts):
    return lambda d, P: d.polygon([P(*p) for p in pts], fill=255)


def lines(pts, width):
    return lambda d, P: d.line([P(*p) for p in pts], fill=255, width=max(1, int(width * T)), joint="curve")


def ring(cx, cy, r0, r1):
    return lambda d, P: (d.ellipse([P(cx - r1, cy - r1), P(cx + r1, cy + r1)], fill=255),
                         d.ellipse([P(cx - r0, cy - r0), P(cx + r0, cy + r0)], fill=0))


# ---------------------------------------------------------------- materials
# Each returns an (H, W, 3) colour field for the whole sprite; parts use it where they paint.

_cache = {}


def _n(s, beta, seed, ax=1.0, ay=1.0):
    key = (s.H, s.W, beta, seed, ax, ay)
    if key not in _cache:
        _cache[key] = noise(s.H, s.W, beta, seed, ax, ay).astype(np.float32)
    return _cache[key]


def mat_wood(s, light, dark, seed, along_x=True):
    yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32)
    u = yy if along_x else xx
    warp = _n(s, 3.0, seed, *((1.0, 4.0) if along_x else (4.0, 1.0))) * T * 0.12
    rings = 0.5 + 0.5 * np.sin((u + warp) / (T * 0.035))
    fibre = _n(s, 1.0, seed + 1, *((1.0, 60.0) if along_x else (60.0, 1.0)))
    t = np.clip(0.3 * rings ** 4 + 0.7 * fibre, 0, 1)
    c = np.asarray(dark)[None, None, :] * (1 - t[..., None]) + np.asarray(light)[None, None, :] * t[..., None]
    return c * (0.92 + 0.16 * _n(s, 2.0, seed + 2))[..., None]


def mat_fabric(s, colour, seed, scale=0.012):
    yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32)
    p = T * scale
    weave = 0.5 + 0.25 * np.sin(xx / p * np.pi) * np.sin(yy / p * np.pi) + 0.25 * np.sin((xx + yy) / p * 0.5)
    fuzz = _n(s, 0.8, seed)
    v = 0.9 + 0.08 * weave + 0.05 * (fuzz - 0.5) + 0.08 * (_n(s, 2.6, seed + 1) - 0.5)
    return np.asarray(colour)[None, None, :] * v[..., None]


def weave_bump(s, scale=0.012):
    yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32)
    p = T * scale
    return 0.5 + 0.5 * np.sin(xx / p * np.pi) * np.sin(yy / p * np.pi)


def mat_leather(s, colour, seed):
    ridge = 1 - np.abs(2 * _n(s, 1.9, seed) - 1)
    crease = smoothstep(0.92, 0.99, ridge)
    grain = _n(s, 0.7, seed + 1)
    v = 0.92 + 0.06 * (_n(s, 2.6, seed + 2) - 0.5) + 0.04 * (grain - 0.5) - 0.15 * crease
    return np.asarray(colour)[None, None, :] * v[..., None], crease


def mat_metal(s, colour, seed, brushed=True, chips=0.0):
    streak = _n(s, 1.2, seed, 1.0, 40.0) if brushed else _n(s, 1.4, seed)
    v = 0.9 + 0.14 * (streak - 0.5) + 0.08 * (_n(s, 2.2, seed + 1) - 0.5)
    c = np.asarray(colour)[None, None, :] * v[..., None]
    if chips:
        ch = smoothstep(0.78, 0.84, _n(s, 2.3, seed + 2)) * chips
        c = c * (1 - ch[..., None]) + np.array([0.55, 0.56, 0.58])[None, None, :] * ch[..., None]
    sc = _scratches(s, seed + 3)
    return c * (1 + 0.25 * sc[..., None])


def mat_plastic(s, colour, seed):
    v = 0.95 + 0.06 * (_n(s, 2.4, seed) - 0.5) + 0.04 * (_n(s, 0.6, seed + 1) - 0.5)
    return np.asarray(colour)[None, None, :] * v[..., None]


def _scratches(s, seed):
    key = ("scr", s.H, s.W, seed)
    if key in _cache:
        return _cache[key]
    rng = np.random.default_rng(seed)
    img = Image.new("L", (s.W, s.H), 0)
    d = ImageDraw.Draw(img)
    for _ in range(int(40 * s.w * s.h)):
        x, y = rng.uniform(0, s.W), rng.uniform(0, s.H)
        a = rng.uniform(0, np.pi)
        ln = rng.uniform(0.02, 0.12) * T
        d.line([(x, y), (x + np.cos(a) * ln, y + np.sin(a) * ln)], fill=int(rng.uniform(60, 160)), width=2)
    out = np.asarray(img, np.float32) / 255.0
    _cache[key] = out
    return out


def grime(s, seed, amount=0.15):
    return 1 - amount * smoothstep(0.6, 0.85, _n(s, 1.8, seed))


# ---------------------------------------------------------------- small props

def paper(s, cx, cy, w, h, angle, seed, base_h, colour=(0.9, 0.89, 0.84)):
    c, sn = np.cos(angle), np.sin(angle)

    def pt(dx, dy):
        return (cx + dx * c - dy * sn, cy + dx * sn + dy * c)
    m = s.part(poly([pt(-w / 2, -h / 2), pt(w / 2, -h / 2), pt(w / 2, h / 2), pt(-w / 2, h / 2)]),
               colour, base_h + 0.006, round=0.004)
    rng = np.random.default_rng(seed)
    n_lines = int(h / 0.032) - 2
    for i in range(n_lines):
        ly = -h / 2 + 0.05 + i * 0.032
        lw = w * rng.uniform(0.45, 0.8) if i else w * 0.4
        a = pt(-w / 2 + 0.035, ly)
        b = (a[0] + lw * c, a[1] + lw * sn)
        lm = s.mask(lines([a, b], 0.007 if i else 0.011))
        s.rgb = s.rgb * (1 - 0.6 * lm[..., None]) + np.array([0.3, 0.3, 0.33]) * 0.6 * lm[..., None]
    return m


def mug(s, cx, cy, base_h, colour=(0.85, 0.84, 0.8), coffee=True):
    s.part(lines([(cx + 0.07, cy - 0.02), (cx + 0.11, cy - 0.01), (cx + 0.11, cy + 0.03), (cx + 0.07, cy + 0.04)],
                 0.018), colour, base_h + 0.07, round=0.008, spec=0.3)
    s.part(ell(cx, cy, 0.075), colour, base_h + 0.1, round=0.01, spec=0.5, gloss=40)
    if coffee:
        s.part(ell(cx, cy, 0.058), (0.16, 0.08, 0.03), base_h + 0.08, round=0.0, spec=0.6, gloss=60)


def keyboard(s, x0, y0, x1, y1, base_h, body=(0.74, 0.71, 0.62), key=(0.83, 0.81, 0.73), rows=4, cols=12):
    s.part(rrect(x0, y0, x1, y1, 0.015), mat_plastic(s, body, 5), base_h + 0.025, round=0.01, spec=0.15)
    kw = (x1 - x0 - 0.03) / cols
    kh = (y1 - y0 - 0.03) / rows
    for r in range(rows):
        for c in range(cols):
            x = x0 + 0.015 + c * kw
            y = y0 + 0.015 + r * kh
            s.part(rrect(x + 0.003, y + 0.003, x + kw - 0.003, y + kh - 0.003, 0.004), key,
                   base_h + 0.045, round=0.006, spec=0.2)


def tube_light(s, x0, y0, x1, y1, base_h, on):
    m = s.part(rrect(x0, y0, x1, y1, (y1 - y0) / 2), (0.95, 0.95, 0.92) if on else (0.6, 0.62, 0.62),
               base_h, round=(y1 - y0) / 2, dome=True, spec=0.4, gloss=30)
    if on:
        s.glow(m, (0.55, 0.5, 0.4), 0.0, 1.0)


# ---------------------------------------------------------------- items

def desk():
    s = Sprite(2, 1)
    top = s.part(rrect(0.04, 0.08, 1.96, 0.93, 0.025), mat_wood(s, (0.55, 0.4, 0.26), (0.34, 0.22, 0.13), 11),
                 0.75, round=0.025, spec=0.25, gloss=25)
    s.mul(top, grime(s, 12, 0.08))
    # Leather blotter, papers, a folder, mug, pen, desk lamp
    bl, _ = mat_leather(s, (0.14, 0.2, 0.16), 13)
    s.part(rrect(0.6, 0.36, 1.32, 0.82, 0.015), bl, 0.758, round=0.008)
    paper(s, 0.86, 0.57, 0.3, 0.38, -0.12, 1, 0.76)
    paper(s, 1.06, 0.6, 0.3, 0.38, 0.14, 2, 0.765)
    s.part(rrect(1.44, 0.18, 1.86, 0.48, 0.008), mat_plastic(s, (0.78, 0.65, 0.38), 14), 0.762, round=0.004)
    s.part(rrect(1.46, 0.2, 1.84, 0.46, 0.008), mat_plastic(s, (0.8, 0.68, 0.4), 15), 0.768, round=0.004)
    paper(s, 0.3, 0.42, 0.26, 0.34, 0.3, 3, 0.755)
    mug(s, 1.62, 0.7, 0.75)
    s.part(lines([(0.38, 0.72), (0.54, 0.8)], 0.014), (0.08, 0.1, 0.3), 0.765, round=0.006, spec=0.6, gloss=50)
    # Desk lamp: round base and an angled arm/shade
    s.part(ell(0.18, 0.2, 0.07), mat_metal(s, (0.15, 0.25, 0.2), 16, False), 0.79, round=0.02, spec=0.5)
    s.part(lines([(0.18, 0.2), (0.32, 0.12)], 0.02), (0.6, 0.6, 0.6), 0.95, round=0.01, spec=0.7, gloss=60)
    s.part(ell(0.36, 0.13, 0.07, 0.05), mat_metal(s, (0.15, 0.25, 0.2), 17, False), 1.05, round=0.03,
           spec=0.6, dome=True)
    s.save("desk")


def chair():
    s = Sprite(1, 1)
    black = (0.1, 0.1, 0.11)
    for k in range(5):
        a = -np.pi / 2 + k * 2 * np.pi / 5 + 0.31
        e = (0.5 + np.cos(a) * 0.38, 0.54 + np.sin(a) * 0.38)
        s.part(lines([(0.5, 0.54), e], 0.05), black, 0.12, round=0.02, spec=0.4, gloss=30)
        s.part(ell(e[0], e[1], 0.045), (0.06, 0.06, 0.06), 0.08, round=0.03, dome=True, spec=0.3)
    # Seat cushion (fabric with weave), slightly domed
    seat = s.part(rrect(0.23, 0.32, 0.77, 0.86, 0.12), mat_fabric(s, (0.2, 0.22, 0.27), 21), 0.5,
                  round=0.08, dome=True)
    s.bump(seat, 0.008, weave_bump(s))
    # Armrests
    for x in (0.18, 0.82):
        s.part(rrect(x - 0.045, 0.38, x + 0.045, 0.72, 0.035), mat_plastic(s, black, 22), 0.66, round=0.025,
               spec=0.35, gloss=30)
    # Backrest at the top (chair faces down): curved, padded
    back = s.mask(lambda d, P: d.chord([P(0.17, 0.08), P(0.83, 0.52)], 180, 360, fill=255))
    back *= s.mask(rrect(0.0, 0.0, 1.0, 0.31, 0.0))
    m = s.part(back, mat_fabric(s, (0.18, 0.19, 0.23), 23), 0.95, round=0.05, dome=True)
    s.bump(m, 0.008, weave_bump(s))
    s.save("chair")


def table():
    s = Sprite(2, 2)
    top = s.part(rrect(0.1, 0.1, 1.9, 1.9, 0.1), mat_plastic(s, (0.66, 0.66, 0.63), 31), 0.74, round=0.03,
                 spec=0.35, gloss=35)
    speck = (np.random.default_rng(32).random((s.H, s.W)) > 0.993).astype(np.float32)
    s.mul(top, 1 - 0.25 * blur(speck, 1.2) * 3)
    s.part(s.mask(rrect(0.1, 0.1, 1.9, 1.9, 0.1)) - s.mask(rrect(0.14, 0.14, 1.86, 1.86, 0.09)),
           mat_metal(s, (0.45, 0.46, 0.48), 33), 0.745, round=0.01, spec=0.6, gloss=50)
    for cx, cy, r in [(0.52, 0.6, 0.07), (1.42, 1.32, 0.065), (1.5, 0.4, 0.06)]:
        rm = s.mask(ring(cx, cy, r - 0.012, r))
        s.tint(rm, (0.82, 0.74, 0.62))
    # Tray with two cups, a napkin dispenser, scattered papers
    s.part(rrect(0.78, 0.78, 1.24, 1.16, 0.03), mat_plastic(s, (0.32, 0.28, 0.24), 34), 0.77, round=0.015,
           spec=0.3)
    mug(s, 0.9, 0.97, 0.76)
    mug(s, 1.1, 0.95, 0.76, (0.75, 0.2, 0.15))
    s.part(rrect(0.25, 1.4, 0.45, 1.55, 0.01), mat_metal(s, (0.7, 0.7, 0.72), 35), 0.88, round=0.01, spec=0.7)
    s.part(rrect(0.27, 1.42, 0.43, 1.53, 0.005), (0.95, 0.95, 0.93), 0.9, round=0.0)
    paper(s, 1.45, 0.75, 0.3, 0.4, 0.4, 4, 0.745)
    s.save("table")


def computer(on):
    s = Sprite(1, 1)
    top = s.part(rrect(0.03, 0.06, 0.97, 0.95, 0.02), mat_wood(s, (0.5, 0.5, 0.48), (0.38, 0.38, 0.37), 41),
                 0.75, round=0.02, spec=0.2)
    # CRT: deep beige case narrowing to the back, vents on top
    case = mat_plastic(s, (0.74, 0.71, 0.62), 42) * grime(s, 43, 0.1)[..., None]
    s.part(poly([(0.25, 0.1), (0.75, 0.1), (0.82, 0.46), (0.18, 0.46)]), case, 1.2, round=0.05, spec=0.25)
    s.part(poly([(0.3, 0.1), (0.7, 0.1), (0.73, 0.25), (0.27, 0.25)]), case, 1.26, round=0.04, spec=0.25)
    for y in (0.15, 0.18, 0.21):
        s.part(lines([(0.36, y), (0.64, y)], 0.012), (0.4, 0.38, 0.33), 1.245, round=0.0)
    s.part(rrect(0.16, 0.44, 0.84, 0.53, 0.015), mat_plastic(s, (0.6, 0.58, 0.5), 44), 1.15, round=0.02, spec=0.2)
    scr = s.part(rrect(0.22, 0.49, 0.78, 0.53, 0.006), (0.15, 0.4, 0.2) if on else (0.05, 0.07, 0.06), 1.1,
                 round=0.0, spec=0.8, gloss=80)
    if on:
        s.glow(scr, (0.2, 1.0, 0.4), 0.12, 0.9)
        glow = blur(s.mask(ell(0.5, 0.62, 0.36, 0.18)), T * 0.08)
        s.emit += np.array([0.03, 0.16, 0.06])[None, None, :] * (glow / glow.max() * top)[..., None]
    s.part(rrect(0.44, 0.53, 0.5, 0.55, 0.003), (0.2, 0.9, 0.3) if on else (0.15, 0.2, 0.15), 1.12, round=0.0)
    keyboard(s, 0.2, 0.62, 0.8, 0.83, 0.75)
    s.part(ell(0.89, 0.74, 0.04, 0.06), mat_plastic(s, (0.74, 0.71, 0.62), 45), 0.8, round=0.04, dome=True,
           spec=0.3)
    s.part(lines([(0.89, 0.68), (0.88, 0.55), (0.82, 0.47)], 0.008), (0.15, 0.15, 0.15), 0.76, round=0.004)
    s.save("computer_on" if on else "computer")


def cabinet():
    s = Sprite(1, 1)
    body = mat_metal(s, (0.44, 0.47, 0.46), 51, brushed=False, chips=0.4) * grime(s, 52, 0.12)[..., None]
    s.part(rrect(0.13, 0.07, 0.87, 0.91, 0.02), body, 1.35, round=0.02, spec=0.3, gloss=25)
    s.part(lines([(0.16, 0.3), (0.84, 0.3)], 0.006), (0.3, 0.32, 0.32), 1.348, round=0.0)
    # Front edge: drawer fronts with handles and label holders
    s.part(rrect(0.13, 0.86, 0.87, 0.93, 0.01), body * 0.8, 1.3, round=0.01, spec=0.3)
    for x in (0.3, 0.7):
        s.part(rrect(x - 0.06, 0.885, x + 0.06, 0.905, 0.006), mat_metal(s, (0.78, 0.78, 0.76), 53), 1.36,
               round=0.008, spec=0.8, gloss=60)
    paper(s, 0.5, 0.52, 0.3, 0.36, 0.2, 5, 1.35, colour=(0.85, 0.75, 0.5))
    paper(s, 0.46, 0.5, 0.28, 0.34, -0.1, 6, 1.356)
    s.save("cabinet")


def wrinkles(s, seed, scale=1.0):
    """Soft cloth folds: warped ridges running in a few directions, strongest in patches."""
    yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32) / T
    rng = np.random.default_rng(seed)
    f = np.zeros_like(xx)
    warp = (_n(s, 3.6, seed) - 0.5) * 0.8
    for k in range(3):
        a = rng.uniform(0, np.pi)
        fr = rng.uniform(4.5, 7.0) / scale
        u = xx * np.cos(a) + yy * np.sin(a) + warp * (0.6 + 0.3 * k)
        wave = 0.5 + 0.5 * np.sin(u * fr * 2 * np.pi / 6 + rng.uniform(0, 6))
        patch = smoothstep(0.3, 0.7, _n(s, 3.6, seed + 10 + k))
        f += wave ** 2 * patch
    f = blur(f, T * 0.012)
    return f / 2.0 + 0.4 * _n(s, 3.6, seed + 20)


def mat_wool(s, colour, seed):
    """Coarse wool blanket: visible twill, pilling, faded patches."""
    yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32)
    p = T * 0.008
    twill = 0.5 + 0.5 * np.sin((xx + yy) / p)
    fuzz = _n(s, 0.5, seed)
    fade = _n(s, 2.8, seed + 1)
    v = 0.9 + 0.05 * twill + 0.05 * (fuzz - 0.5) + 0.1 * (fade - 0.5)
    return np.asarray(colour)[None, None, :] * v[..., None]


def bed():
    s = Sprite(1, 2)
    yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32) / T
    # Tubular steel frame: side rails, a high head bar and a lower foot bar, corner posts
    steel = mat_metal(s, (0.34, 0.36, 0.37), 61, brushed=False, chips=0.6)
    for x in (0.1, 0.9):
        s.part(lines([(x, 0.06), (x, 1.94)], 0.04), steel, 0.42, round=0.02, dome=True, spec=0.6, gloss=40)
    s.part(lines([(0.1, 0.06), (0.9, 0.06)], 0.05), steel, 0.85, round=0.025, dome=True, spec=0.6, gloss=40)
    s.part(lines([(0.1, 1.94), (0.9, 1.94)], 0.04), steel, 0.6, round=0.02, dome=True, spec=0.6, gloss=40)
    for x, y in [(0.1, 0.06), (0.9, 0.06), (0.1, 1.94), (0.9, 1.94)]:
        s.part(ell(x, y, 0.035), steel * 0.9, 0.9 if y < 1 else 0.65, round=0.03, dome=True, spec=0.7, gloss=50)
    # Mattress: striped ticking, quilted with buttons, a few old stains
    stripes = 0.92 + 0.08 * (np.sin(xx * np.pi * 2 / 0.06) > 0.6)
    tick = mat_fabric(s, (0.78, 0.77, 0.72), 62, 0.008) * stripes[..., None]
    tick[..., 2] *= 1.0 + 0.08 * (stripes - 0.92) / 0.08
    stain = smoothstep(0.66, 0.8, _n(s, 2.6, 63))
    tick = tick * (1 - 0.2 * stain[..., None]) + np.array([0.6, 0.5, 0.3])[None, None, :] * (0.2 * stain)[..., None]
    mat = s.part(rrect(0.14, 0.1, 0.86, 1.9, 0.06), tick, 0.55, round=0.07, dome=True)
    for bx in (0.32, 0.68):
        for by in (0.3, 0.6):
            s.part(ell(bx, by, 0.014), (0.6, 0.6, 0.57), 0.545, round=0.012, set_alpha=False)
            s.bump(blur(s.mask(ell(bx, by, 0.03)), T * 0.02) * mat, -0.12, np.ones_like(xx))
    # Pillow: a soft rounded cushion (super-ellipse dome), pinched corners, a gentle crease
    pcx, pcy, prx, pry = 0.5, 0.28, 0.32, 0.15
    u = (xx - pcx) / prx
    v = (yy - pcy) / pry
    shape = np.abs(u) ** 3.6 + np.abs(v) ** 3.6
    # Stuffed pillows bulge in the middle of each edge and pinch at the corners
    shape *= 1.0 + 0.18 * (np.abs(u) * np.abs(v)) ** 2
    pmask = np.clip((1.0 - shape) * 25, 0, 1).astype(np.float32)
    puff = np.clip(1 - np.abs(u) ** 2.2, 0, 1) ** 0.6 * np.clip(1 - np.abs(v) ** 2.2, 0, 1) ** 0.6
    crease = 0.06 * np.exp(-((xx - pcx - 0.04) / 0.05) ** 2) * np.clip(1 - np.abs(v), 0, 1)
    ph = 0.56 + 0.16 * puff - crease
    cotton = np.array([0.9, 0.9, 0.87])[None, None, :] * (0.95 + 0.06 * (_n(s, 1.0, 64) - 0.5)
                                                            + 0.05 * (_n(s, 2.8, 640) - 0.5))[..., None]
    pil = s.part(pmask, cotton, 0.72, hfield=ph.astype(np.float32), spec=0.08, gloss=10)
    s.bump(pil, 0.012, wrinkles(s, 65, 0.4))
    # Seam around the edge of the case
    seam = np.clip((1.0 - shape) * 25, 0, 1) - np.clip((0.82 - shape) * 25, 0, 1)
    s.tint(np.clip(seam, 0, 1).astype(np.float32) * 0.6, (0.82, 0.82, 0.8))
    # Blanket: grey-green wool with two cream stripes near the foot, draped over the rails,
    # rumpled; the white sheet is folded back over its top edge
    edge = (_n(s, 3.0, 66) - 0.5) * 0.05
    blanket_m = s.mask(poly([(0.07, 0.66), (0.93, 0.62), (0.94, 1.93), (0.06, 1.93)]))
    side = (xx > 0.07 + edge) & (xx < 0.93 - edge)
    blanket_m *= side.astype(np.float32)
    wool = mat_wool(s, (0.36, 0.38, 0.3), 67)
    band = ((np.abs(yy - 1.7) < 0.035) | (np.abs(yy - 1.8) < 0.035)).astype(np.float32)
    wool = wool * (1 - band[..., None]) + mat_wool(s, (0.75, 0.7, 0.58), 68) * band[..., None]
    bl = s.part(blanket_m, wool, 0.63, round=0.05)
    s.bump(bl, 0.12, wrinkles(s, 69))
    sheet_m = s.mask(poly([(0.08, 0.6), (0.92, 0.56), (0.93, 0.74), (0.07, 0.78)])) * side.astype(np.float32)
    sh = s.part(sheet_m, mat_fabric(s, (0.88, 0.88, 0.85), 70, 0.007), 0.66, round=0.04, dome=True)
    s.bump(sh, 0.05, wrinkles(s, 71, 0.6))
    s.save("bed")


def locker():
    s = Sprite(1, 1)
    for i, x0 in enumerate((0.05, 0.51)):
        body = mat_metal(s, (0.3, 0.37, 0.43), 71 + i, brushed=False, chips=0.5) * grime(s, 73 + i, 0.15)[..., None]
        s.part(rrect(x0, 0.08, x0 + 0.44, 0.92, 0.015), body, 1.8, round=0.02, spec=0.35, gloss=25)
        s.part(rrect(x0, 0.84, x0 + 0.44, 0.93, 0.01), body * 0.85, 1.75, round=0.01, spec=0.3)
        for y in (0.86, 0.88, 0.9):
            s.part(lines([(x0 + 0.08, y), (x0 + 0.24, y)], 0.008), (0.1, 0.12, 0.14), 1.74, round=0.0)
        s.part(rrect(x0 + 0.3, 0.865, x0 + 0.37, 0.905, 0.006), mat_metal(s, (0.75, 0.75, 0.73), 75), 1.79,
               round=0.006, spec=0.8, gloss=60)
    s.save("locker")


def server(on):
    s = Sprite(1, 1)
    body = mat_metal(s, (0.1, 0.1, 0.11), 81, brushed=True)
    s.part(rrect(0.1, 0.04, 0.9, 0.95, 0.015), body, 2.0, round=0.015, spec=0.35, gloss=30)
    # Perforated top panel
    holes = np.zeros((s.H, s.W), np.float32)
    for r in range(10):
        for c in range(8):
            holes = np.maximum(holes, s.mask(ell(0.21 + c * 0.083, 0.13 + r * 0.068, 0.02)))
    s.part(holes, (0.02, 0.02, 0.02), 1.96, round=0.0)
    if on:
        s.glow(holes, (0.0, 0.06, 0.12), 0.0, 1.0)
    # Front bezel with status LEDs
    s.part(rrect(0.1, 0.82, 0.9, 0.95, 0.01), mat_metal(s, (0.15, 0.15, 0.16), 82), 1.97, round=0.01, spec=0.4)
    rng = np.random.default_rng(83)
    for i in range(11):
        x = 0.16 + i * 0.062
        col = np.array([0.08, 0.1, 0.08])
        if on and rng.random() > 0.2:
            col = np.array([(0.2, 1.0, 0.35), (1.0, 0.65, 0.1), (0.2, 1.0, 0.35), (0.3, 0.6, 1.0)][rng.integers(4)])
        led = s.part(ell(x, 0.885, 0.016), col * (0.4 if on else 1.0), 1.99, round=0.01, dome=True, spec=0.8)
        if on:
            s.glow(led, col, 0.03, 1.0)
    s.save("server_on" if on else "server")


def plant():
    s = Sprite(1, 1)
    pot = mat_plastic(s, (0.55, 0.3, 0.19), 91) * grime(s, 92, 0.15)[..., None]
    s.part(ell(0.5, 0.5, 0.27), pot, 0.45, round=0.03, spec=0.2)
    s.part(ell(0.5, 0.5, 0.22), pot * 0.8, 0.43, round=0.0)
    soil = s.part(ell(0.5, 0.5, 0.21), (0.17, 0.12, 0.08), 0.38, round=0.0)
    s.mul(soil, 0.8 + 0.4 * _n(s, 0.8, 93))
    rng = np.random.default_rng(94)
    leaves = []
    for i in range(22):
        a = rng.uniform(0, 2 * np.pi)
        ln = rng.uniform(0.2, 0.44)
        leaves.append((ln, a, rng.uniform(0.75, 1.2), rng.uniform(0.5, 1.0)))
    for ln, a, g, hh in sorted(leaves, key=lambda t: t[3]):
        c, sn = np.cos(a), np.sin(a)
        mid = 0.5 + ln * 0.55
        wdt = ln * 0.16
        pts = [(0.5 + c * 0.03, 0.5 + sn * 0.03), (0.5 + c * ln * 0.55 - sn * wdt, 0.5 + sn * ln * 0.55 + c * wdt),
               (0.5 + c * ln, 0.5 + sn * ln), (0.5 + c * ln * 0.55 + sn * wdt, 0.5 + sn * ln * 0.55 - c * wdt)]
        m = s.part(poly(pts), (0.15 * g, 0.38 * g, 0.13 * g), 0.5 + hh * 0.4, round=0.03, dome=True, spec=0.35,
                   gloss=25)
        s.part(lines([(0.5, 0.5), (0.5 + c * ln * 0.92, 0.5 + sn * ln * 0.92)], 0.007),
               (0.3 * g, 0.5 * g, 0.22 * g), 0.52 + hh * 0.4, round=0.0, set_alpha=False)
    s.save("plant")


def vending(on):
    s = Sprite(1, 1)
    body = mat_metal(s, (0.45, 0.08, 0.07), 101, brushed=False, chips=0.3) * grime(s, 102, 0.12)[..., None]
    s.part(rrect(0.07, 0.05, 0.93, 0.86, 0.02), body, 1.85, round=0.02, spec=0.4, gloss=30)
    s.part(rrect(0.13, 0.1, 0.87, 0.22, 0.01), (0.1, 0.1, 0.11), 1.86, round=0.008)
    for y in (0.38, 0.48, 0.58, 0.68):
        s.part(lines([(0.18, y), (0.82, y)], 0.012), (0.3, 0.05, 0.05), 1.84, round=0.0)
    # Front glass panel along the bottom edge, lit when on
    front = s.part(rrect(0.07, 0.84, 0.93, 0.95, 0.01), (0.7, 0.8, 0.9) if on else (0.15, 0.17, 0.19), 1.6,
                   round=0.01, spec=0.9, gloss=80)
    if on:
        s.glow(front, (0.55, 0.75, 1.0), 0.06, 0.8)
        g = blur(front, T * 0.07)
        g = g / g.max() * (1 - s.a)
        s.rgb = s.rgb * (1 - g[..., None] * 0.6) + np.array([0.6, 0.8, 1.0])[None, None, :] * (g * 0.6)[..., None]
        s.a = np.maximum(s.a, g * 0.5)
    s.save("vending_on" if on else "vending")


def lab_bench():
    s = Sprite(2, 1)
    epoxy = mat_plastic(s, (0.08, 0.08, 0.09), 111)
    top = s.part(rrect(0.03, 0.06, 1.97, 0.94, 0.02), epoxy, 0.9, round=0.02, spec=0.5, gloss=50)
    s.mul(top, grime(s, 112, 0.1))
    # Steel sink with a tap
    st = mat_metal(s, (0.66, 0.67, 0.69), 113)
    s.part(rrect(1.44, 0.24, 1.86, 0.76, 0.04), st, 0.91, round=0.015, spec=0.7, gloss=60)
    s.part(rrect(1.5, 0.3, 1.8, 0.7, 0.035), st * 0.85, 0.7, round=0.04, spec=0.7, gloss=60)
    s.part(ell(1.65, 0.56, 0.025), (0.1, 0.1, 0.1), 0.69, round=0.0)
    s.part(lines([(1.65, 0.14), (1.65, 0.38)], 0.025), st, 1.2, round=0.012, spec=0.9, gloss=80)
    # Microscope
    wh = mat_plastic(s, (0.88, 0.88, 0.86), 114)
    s.part(rrect(0.18, 0.24, 0.52, 0.68, 0.06), wh, 1.0, round=0.04, spec=0.4)
    s.part(lines([(0.35, 0.62), (0.35, 0.36)], 0.07), (0.75, 0.75, 0.75), 1.3, round=0.03, spec=0.5)
    s.part(ell(0.35, 0.36, 0.06), (0.15, 0.15, 0.17), 1.45, round=0.03, dome=True, spec=0.6)
    s.part(ell(0.35, 0.36, 0.028), (0.03, 0.03, 0.05), 1.46, round=0.0, spec=1.0, gloss=100)
    # Glassware: beakers with coloured liquid and glints
    for cx, cy, r, col in [(0.74, 0.34, 0.08, (0.25, 0.55, 0.9)), (0.95, 0.62, 0.06, (0.35, 0.85, 0.4)),
                           (1.12, 0.3, 0.07, (0.95, 0.55, 0.15))]:
        s.part(ell(cx, cy, r), (0.75, 0.82, 0.86), 1.05, round=0.01, spec=0.9, gloss=90, alpha=0.7)
        s.part(ell(cx, cy, r * 0.78), col, 1.0, round=0.0, spec=0.8, gloss=80, alpha=0.85)
        s.part(ell(cx - r * 0.4, cy - r * 0.4, r * 0.18), (1, 1, 1), 1.06, round=0.0, alpha=0.8)
    # Test tube rack
    s.part(rrect(0.63, 0.72, 1.27, 0.86, 0.01), wh, 1.02, round=0.01, spec=0.3)
    for i in range(7):
        col = [(0.85, 0.2, 0.2), (0.2, 0.5, 0.9), (0.3, 0.8, 0.3)][i % 3]
        s.part(ell(0.69 + i * 0.087, 0.79, 0.026), col, 1.1, round=0.02, dome=True, spec=0.8, gloss=70)
    paper(s, 1.3, 0.52, 0.2, 0.28, -0.2, 7, 0.9)
    s.save("lab_bench")


def crate():
    s = Sprite(1, 1)
    wood = mat_wood(s, (0.66, 0.53, 0.35), (0.45, 0.33, 0.2), 121)
    s.part(rrect(0.09, 0.09, 0.91, 0.91, 0.01), wood, 0.7, round=0.01)
    for i in range(1, 5):
        s.part(lines([(0.09, 0.09 + i * 0.164), (0.91, 0.09 + i * 0.164)], 0.008), (0.22, 0.15, 0.08), 0.69,
               round=0.0)
    s.part(s.mask(rrect(0.09, 0.09, 0.91, 0.91, 0.01)) - s.mask(rrect(0.18, 0.18, 0.82, 0.82, 0.01)),
           mat_wood(s, (0.7, 0.57, 0.38), (0.5, 0.37, 0.22), 122, False), 0.74, round=0.015)
    for a, b in [((0.14, 0.14), (0.86, 0.86)), ((0.86, 0.14), (0.14, 0.86))]:
        s.part(lines([a, b], 0.075), mat_wood(s, (0.7, 0.57, 0.38), (0.5, 0.37, 0.22), 123), 0.76, round=0.015)
    # Stencilled lot number and nails
    s.part(rrect(0.6, 0.22, 0.78, 0.3, 0.0), (0.12, 0.1, 0.08), 0.701, round=0.0, alpha=0.5, set_alpha=False)
    for x, y in [(0.13, 0.13), (0.87, 0.13), (0.13, 0.87), (0.87, 0.87), (0.5, 0.5)]:
        s.part(ell(x, y, 0.012), (0.25, 0.25, 0.25), 0.77, round=0.01, dome=True, spec=0.6)
    s.save("crate")


def sofa():
    s = Sprite(2, 1)
    lc, crease = mat_leather(s, (0.36, 0.2, 0.12), 131)
    dark = lc * 0.82
    s.part(rrect(0.04, 0.07, 1.96, 0.93, 0.08), dark, 0.4, round=0.05)
    back = s.part(rrect(0.07, 0.08, 1.93, 0.36, 0.08), dark, 0.88, round=0.08, dome=True, spec=0.35, gloss=25)
    for x0 in (0.04, 1.76):
        arm = s.part(rrect(x0, 0.11, x0 + 0.2, 0.91, 0.08), dark, 0.68, round=0.07, dome=True, spec=0.35, gloss=25)
    for x0 in (0.26, 1.0):
        c = s.part(rrect(x0, 0.35, x0 + 0.74, 0.89, 0.07), lc, 0.5, round=0.09, dome=True, spec=0.35, gloss=25)
    whole = s.a > 0.5
    s.bump(whole.astype(np.float32), -0.015, crease)
    s.save("sofa")


def toilet():
    s = Sprite(1, 1)
    st = mat_metal(s, (0.72, 0.74, 0.76), 141)
    s.part(rrect(0.24, 0.06, 0.76, 0.32, 0.04), st, 0.78, round=0.03, spec=0.8, gloss=60)
    s.part(ell(0.5, 0.19, 0.035), (0.85, 0.85, 0.86), 0.8, round=0.02, dome=True, spec=0.9, gloss=80)
    s.part(ell(0.5, 0.6, 0.22, 0.28), st, 0.42, round=0.06, spec=0.8, gloss=60)
    s.part(ell(0.5, 0.63, 0.15, 0.2), st * 0.85, 0.32, round=0.06, spec=0.8, gloss=60)
    s.part(ell(0.5, 0.66, 0.1, 0.13), (0.4, 0.52, 0.58), 0.22, round=0.0, spec=1.0, gloss=120)
    s.save("toilet")


def shelf():
    s = Sprite(2, 1)
    frame = mat_metal(s, (0.36, 0.38, 0.4), 151, brushed=False, chips=0.3)
    s.part(rrect(0.04, 0.16, 1.96, 0.84, 0.01), frame * 0.7, 1.75, round=0.005, spec=0.3)
    rng = np.random.default_rng(152)
    x = 0.08
    while x < 1.86:
        w = min(rng.uniform(0.24, 0.46), 1.92 - x)
        y0 = rng.uniform(0.2, 0.28)
        y1 = 0.8 - rng.uniform(0, 0.08)
        kind = rng.integers(3)
        hh = 1.8 + rng.uniform(0.05, 0.35)
        if kind < 2:     # cardboard box with tape
            c = [(0.62, 0.48, 0.3), (0.55, 0.42, 0.26)][kind]
            cb = mat_plastic(s, c, 153 + int(x * 100)) * grime(s, 160 + int(x * 10), 0.15)[..., None]
            s.part(rrect(x, y0, x + w - 0.03, y1, 0.01), cb, hh, round=0.015)
            s.part(rrect(x, (y0 + y1) / 2 - 0.02, x + w - 0.03, (y0 + y1) / 2 + 0.02, 0.0),
                   (0.75, 0.68, 0.5), hh + 0.004, round=0.0, spec=0.5, gloss=40)
        else:            # grey archive box with a label
            s.part(rrect(x, y0, x + w - 0.03, y1, 0.01), mat_plastic(s, (0.7, 0.7, 0.67), 170), hh, round=0.015)
            s.part(rrect(x + 0.05, y0 + 0.06, x + w - 0.08, y0 + 0.16, 0.0), (0.92, 0.91, 0.86), hh + 0.004,
                   round=0.0)
        x += w
    for xx in (0.04, 1.0, 1.96):
        s.part(rrect(xx - 0.03, 0.14, xx + 0.03, 0.86, 0.005), frame, 2.25, round=0.01, spec=0.5)
    s.save("shelf")


def med_bed():
    s = Sprite(1, 2)
    wh = mat_plastic(s, (0.84, 0.85, 0.86), 161)
    s.part(rrect(0.1, 0.08, 0.9, 1.92, 0.04), wh, 0.6, round=0.03, spec=0.4)
    for x in (0.08, 0.86):
        s.part(rrect(x, 0.7, x + 0.06, 1.45, 0.02), mat_metal(s, (0.62, 0.64, 0.67), 162), 0.85, round=0.02,
               spec=0.8, gloss=60)
    s.part(rrect(0.16, 0.13, 0.84, 1.87, 0.05), mat_fabric(s, (0.62, 0.74, 0.7), 163, 0.01), 0.68, round=0.05,
           dome=True)
    pil = s.part(rrect(0.22, 0.18, 0.78, 0.46, 0.1), mat_fabric(s, (0.94, 0.95, 0.95), 164, 0.008), 0.8,
                 round=0.1, dome=True)
    sh = s.part(poly([(0.15, 0.62), (0.85, 0.59), (0.87, 1.88), (0.13, 1.88)]),
                mat_fabric(s, (0.52, 0.68, 0.62), 165, 0.012), 0.74, round=0.04)
    s.bump(sh, 0.04, _n(s, 3.0, 166, 1.0, 4.0))
    # IV stand: pole, hanging bag with fluid
    s.part(ell(0.88, 0.1, 0.035), mat_metal(s, (0.7, 0.72, 0.74), 167), 1.9, round=0.02, dome=True, spec=0.9)
    s.part(rrect(0.8, 0.03, 0.96, 0.24, 0.035), (0.85, 0.92, 0.96), 1.8, round=0.04, dome=True, spec=0.9,
           gloss=70, alpha=0.85)
    s.save("med_bed")


def console(on):
    s = Sprite(2, 1)
    body = mat_metal(s, (0.16, 0.17, 0.18), 171, brushed=False)
    top = s.part(rrect(0.03, 0.1, 1.97, 0.95, 0.02), body, 0.8, round=0.02, spec=0.3)
    for i, cx in enumerate((0.45, 1.0, 1.55)):
        s.part(poly([(cx - 0.22, 0.12), (cx + 0.22, 0.12), (cx + 0.26, 0.43), (cx - 0.26, 0.43)]),
               mat_metal(s, (0.09, 0.09, 0.1), 172 + i, False), 1.25, round=0.04, spec=0.3)
        scr = s.part(rrect(cx - 0.24, 0.4, cx + 0.24, 0.45, 0.005),
                     (0.3, 0.42, 0.5) if on else (0.05, 0.06, 0.07), 1.2, round=0.0, spec=0.9, gloss=90)
        if on:
            s.glow(scr, (0.45, 0.65, 0.85), 0.1, 0.8)
            g = blur(s.mask(ell(cx, 0.56, 0.24, 0.12)), T * 0.07)
            s.emit += np.array([0.04, 0.07, 0.1])[None, None, :] * (g / g.max() * top)[..., None]
    # Button panel
    s.part(rrect(0.13, 0.58, 0.77, 0.88, 0.01), mat_metal(s, (0.24, 0.25, 0.26), 175), 0.82, round=0.01, spec=0.3)
    rng = np.random.default_rng(176)
    for r in range(3):
        for c in range(8):
            col = np.array([(0.75, 0.15, 0.1), (0.2, 0.65, 0.25), (0.85, 0.7, 0.15), (0.65, 0.65, 0.65)][rng.integers(4)])
            b = s.part(rrect(0.17 + c * 0.072, 0.61 + r * 0.085, 0.225 + c * 0.072, 0.665 + r * 0.085, 0.008),
                       col * (1.0 if on else 0.45), 0.86, round=0.012, dome=True, spec=0.6, gloss=50)
            if on and rng.random() > 0.6:
                s.glow(b, col * 0.6, 0.0, 1.0)
    keyboard(s, 0.86, 0.6, 1.42, 0.86, 0.8, body=(0.2, 0.2, 0.21), key=(0.3, 0.3, 0.31), cols=11)
    # Phone handset and a microphone
    s.part(rrect(1.54, 0.6, 1.86, 0.86, 0.04), mat_plastic(s, (0.12, 0.12, 0.12), 177), 0.88, round=0.03,
           spec=0.4)
    s.part(rrect(1.56, 0.62, 1.84, 0.68, 0.03), mat_plastic(s, (0.15, 0.15, 0.15), 178), 0.96, round=0.03,
           dome=True, spec=0.5)
    s.part(lines([(1.9, 0.5), (1.82, 0.2)], 0.012), (0.2, 0.2, 0.2), 1.0, round=0.006, spec=0.5)
    s.part(ell(1.81, 0.18, 0.03), (0.1, 0.1, 0.1), 1.1, round=0.02, dome=True, spec=0.5)
    s.save("console_on" if on else "console")


def cooler():
    s = Sprite(1, 1)
    s.part(rrect(0.2, 0.16, 0.8, 0.84, 0.05), mat_plastic(s, (0.88, 0.88, 0.86), 181), 1.0, round=0.04, spec=0.4)
    s.part(ell(0.5, 0.47, 0.23), (0.45, 0.66, 0.85), 1.5, round=0.18, dome=True, spec=0.9, gloss=60, alpha=0.9)
    s.part(ell(0.5, 0.47, 0.08), (0.35, 0.55, 0.78), 1.52, round=0.04, dome=True, spec=0.9, gloss=60)
    s.part(rrect(0.36, 0.76, 0.44, 0.83, 0.01), (0.2, 0.35, 0.75), 1.02, round=0.01, spec=0.6)
    s.part(rrect(0.56, 0.76, 0.64, 0.83, 0.01), (0.75, 0.2, 0.15), 1.02, round=0.01, spec=0.6)
    s.save("cooler")


def barrel():
    s = Sprite(1, 1)
    yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32)
    paint = mat_metal(s, (0.78, 0.6, 0.1), 191, brushed=False, chips=0.6)
    rust = smoothstep(0.62, 0.85, _n(s, 2.0, 192))
    paint = paint * (1 - 0.6 * rust[..., None]) + np.array([0.35, 0.16, 0.06])[None, None, :] * (0.6 * rust)[..., None]
    s.part(ell(0.5, 0.5, 0.39), paint, 0.92, round=0.05, spec=0.4, gloss=30)
    ang = np.arctan2(yy - s.H / 2, xx - s.W / 2)
    band = s.mask(ring(0.5, 0.5, 0.3, 0.38)) * (np.sin(ang * 12) > 0)
    s.part(band, (0.07, 0.07, 0.07), 0.95, round=0.0, spec=0.3)
    for r0, r1, h in [(0.27, 0.3, 0.97), (0.17, 0.19, 0.94)]:
        s.part(ring(0.5, 0.5, r0, r1), paint * 0.85, h, round=0.01, spec=0.4)
    s.part(ell(0.63, 0.38, 0.045), mat_metal(s, (0.35, 0.35, 0.36), 193), 0.98, round=0.02, dome=True, spec=0.7)
    s.part(ell(0.38, 0.62, 0.03), (0.2, 0.2, 0.2), 0.95, round=0.015, dome=True, spec=0.5)
    s.save("barrel")


def box106():
    """SCP-106 containment box seen from above: a heavy sealed vault suspended in a
    frame of hangers, layered shielding plates, hazard border, status lights."""
    s = Sprite(2, 2)
    frame = mat_metal(s, (0.3, 0.32, 0.33), 221, brushed=False, chips=0.4)
    # Support frame with four corner posts and hanger cables
    s.part(rrect(0.05, 0.05, 1.95, 1.95, 0.04), frame * 0.7, 0.3, round=0.02, spec=0.3)
    yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32) / T
    stripes = (((xx + yy) / 0.14) % 2 < 1).astype(np.float32)
    border = s.mask(rrect(0.05, 0.05, 1.95, 1.95, 0.04)) - s.mask(rrect(0.17, 0.17, 1.83, 1.83, 0.03))
    s.part(border, np.where(stripes[..., None] > 0.5, np.array([0.75, 0.6, 0.1]), np.array([0.07, 0.07, 0.07])),
           0.32, round=0.0, spec=0.2)
    for x, y in [(0.12, 0.12), (1.88, 0.12), (0.12, 1.88), (1.88, 1.88)]:
        s.part(rrect(x - 0.08, y - 0.08, x + 0.08, y + 0.08, 0.02), frame, 1.6, round=0.03, spec=0.5)
        s.part(lines([(x, y), (1.0 + (x - 1.0) * 0.55, 1.0 + (y - 1.0) * 0.55)], 0.025), (0.55, 0.56, 0.58), 1.5,
               round=0.01, spec=0.8, gloss=60)
    # The vault: three nested layers of shielding
    s.part(rrect(0.42, 0.42, 1.58, 1.58, 0.05), mat_metal(s, (0.22, 0.23, 0.25), 222), 1.2, round=0.04, spec=0.5)
    s.part(rrect(0.52, 0.52, 1.48, 1.48, 0.04), mat_metal(s, (0.38, 0.4, 0.42), 223), 1.3, round=0.03, spec=0.6)
    s.part(rrect(0.64, 0.64, 1.36, 1.36, 0.03), mat_metal(s, (0.18, 0.19, 0.2), 224), 1.38, round=0.03, spec=0.5)
    for x in (0.7, 1.0, 1.3):
        s.part(lines([(x, 0.66), (x, 1.34)], 0.015), (0.3, 0.31, 0.33), 1.4, round=0.005, spec=0.6)
    for x, y in [(0.47, 0.47), (1.53, 0.47), (0.47, 1.53), (1.53, 1.53)]:
        s.part(ell(x, y, 0.03), (0.55, 0.55, 0.55), 1.33, round=0.02, dome=True, spec=0.9)
    # Status lights and a warning plate
    s.part(rrect(0.8, 1.42, 1.2, 1.5, 0.01), (0.85, 0.8, 0.7), 1.32, round=0.0)
    s.part(lines([(0.84, 1.46), (1.16, 1.46)], 0.012), (0.6, 0.1, 0.08), 1.33, round=0.0)
    for i, c in enumerate([(0.9, 0.15, 0.1), (0.2, 0.9, 0.3), (0.95, 0.7, 0.1)]):
        m = s.part(ell(0.62 + i * 0.08, 0.57, 0.022), c, 1.34, round=0.02, dome=True, spec=0.9)
        s.glow(m, c, 0.02, 0.7)
    s.save("box106")


def ceiling_lamp(on):
    """Two-tube fluorescent fitting: white steel housing, end caps, prismatic diffuser.
    The lit diffuser glows brightest over the tubes; dead insects collect inside."""
    s = Sprite(1, 1)
    yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32) / T
    x0, y0, x1, y1 = 0.11, 0.27, 0.89, 0.73
    housing = mat_metal(s, (0.8, 0.8, 0.78), 201, brushed=False) * grime(s, 202, 0.12)[..., None]
    s.part(rrect(x0, y0, x1, y1, 0.03), housing, 0.3, round=0.03, spec=0.5, gloss=40)
    # Prismatic lens: tiny pyramids
    p = 0.012
    prism = (np.abs(np.sin(xx / p * np.pi)) + np.abs(np.sin(yy / p * np.pi))) / 2
    tubes = np.exp(-((yy - 0.41) / 0.04) ** 2) + np.exp(-((yy - 0.59) / 0.04) ** 2)
    ends = smoothstep(0.0, 0.07, np.minimum(xx - (x0 + 0.06), (x1 - 0.06) - xx))
    if on:
        lens_col = np.array([0.8, 0.83, 0.86])[None, None, :] * (0.75 + 0.25 * tubes * ends)[..., None]
        lens_col[..., 0] *= 1.0 + 0.04 * (1 - ends)        # ends yellow slightly with age
    else:
        lens_col = np.array([0.55, 0.57, 0.58])[None, None, :] * (0.9 + 0.12 * tubes)[..., None]
    lens = s.part(rrect(x0 + 0.04, y0 + 0.04, x1 - 0.04, y1 - 0.04, 0.012), lens_col, 0.26, round=0.0,
                  spec=0.6, gloss=30)
    s.bump(lens, 0.03, prism)
    # Dead insects and dust in the lens
    rng = np.random.default_rng(203)
    bugs = np.zeros_like(xx)
    for _ in range(4):
        bx, by = rng.uniform(x0 + 0.08, x1 - 0.08), rng.uniform(y0 + 0.08, y1 - 0.08)
        bugs = np.maximum(bugs, 0.6 * s.mask(ell(bx, by, rng.uniform(0.005, 0.009), rng.uniform(0.003, 0.006))))
    bugs = blur(bugs, T * 0.002)
    dust = smoothstep(0.62, 0.8, _n(s, 2.0, 204)) * smoothstep(0.1, 0.0, np.minimum(np.minimum(
        xx - x0 - 0.04, x1 - 0.04 - xx), np.minimum(yy - y0 - 0.04, y1 - 0.04 - yy)) - 0.01)
    s.rgb *= (1 - lens[..., None] * (0.8 * bugs + 0.25 * dust)[..., None])
    if on:
        e = lens * (0.15 + 0.85 * tubes * ends) * (1 - 0.9 * bugs) * (1 - 0.3 * dust)
        s.emit += np.array([0.95, 0.92, 0.8])[None, None, :] * (e * 0.6)[..., None]
    # End caps with screws
    for cx in (x0 + 0.035, x1 - 0.035):
        s.part(rrect(cx - 0.03, y0 + 0.02, cx + 0.03, y1 - 0.02, 0.01), housing * 0.92, 0.33, round=0.01,
               spec=0.5)
        for cy in (y0 + 0.08, y1 - 0.08):
            s.part(ell(cx, cy, 0.01), (0.55, 0.55, 0.55), 0.34, round=0.008, dome=True, spec=0.8)
    s.save("lamp_on" if on else "lamp_off")


def wall_lamp(on):
    """Caged bulkhead light seen from the front, mounted on a wall face: cast-metal oval
    body, a frosted glass globe and a heavy wire guard."""
    s = Sprite(1, 1)
    cx, cy = 0.5, 0.5
    body = mat_metal(s, (0.2, 0.22, 0.2), 211, brushed=False, chips=0.5) * grime(s, 212, 0.2)[..., None]
    s.part(ell(cx, cy, 0.3, 0.22), body, 0.3, round=0.06, spec=0.4, gloss=30)
    for sx in (-0.25, 0.25):
        s.part(ell(cx + sx, cy, 0.022), (0.5, 0.5, 0.48), 0.34, round=0.015, dome=True, spec=0.8)
    glass_col = (1.0, 0.86, 0.6) if on else (0.6, 0.6, 0.57)
    glass = s.part(ell(cx, cy, 0.19, 0.14), glass_col, 0.52, round=0.12, dome=True, spec=0.9, gloss=60)
    frost = 0.9 + 0.1 * _n(s, 0.8, 213)
    s.mul(glass, frost)
    if on:
        d = np.sqrt(((np.mgrid[0:s.H, 0:s.W][1] / T - cx) / 0.19) ** 2 + ((np.mgrid[0:s.H, 0:s.W][0] / T - cy) / 0.14) ** 2)
        hot = np.clip(1 - d, 0, 1) ** 1.5
        s.emit += np.array([1.0, 0.82, 0.55])[None, None, :] * (glass * (0.35 + 0.8 * hot))[..., None]
    # Wire guard: a ring and three bars
    guard = mat_metal(s, (0.16, 0.17, 0.16), 214)
    rim = s.mask(lambda d, P: d.ellipse([P(cx - 0.2, cy - 0.15), P(cx + 0.2, cy + 0.15)], outline=255,
                                         width=int(0.018 * T)))
    s.part(rim, guard, 0.58, round=0.01, dome=True, spec=0.6)
    for dy in (-0.07, 0.0, 0.07):
        half = 0.2 * np.sqrt(max(0.0, 1 - (dy / 0.15) ** 2))
        s.part(lines([(cx - half, cy + dy), (cx + half, cy + dy)], 0.014), guard, 0.62, round=0.008, dome=True,
               spec=0.6)
    s.part(lines([(cx, cy - 0.15), (cx, cy + 0.15)], 0.014), guard, 0.63, round=0.008, dome=True, spec=0.6)
    s.save("wall_lamp_on" if on else "wall_lamp_off")


def glow_textures():
    """Additive light halos drawn around lit lamps in game."""
    out = os.path.join(os.path.dirname(__file__), "..", "assets", "textures")
    n = 256
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / (n - 1) * 2 - 1
    d = np.sqrt(xx ** 2 + yy ** 2)
    round_ = np.clip(1 - d, 0, 1) ** 2.2
    Image.fromarray((round_ * 255).astype(np.uint8), "L").convert("RGBA").save(os.path.join(out, "glow_round.png"))
    # Fan of light spreading down from the top-centre (wall lights)
    yy2 = (np.mgrid[0:n, 0:n][0].astype(np.float32)) / (n - 1)
    xx2 = (np.mgrid[0:n, 0:n][1].astype(np.float32)) / (n - 1) * 2 - 1
    r = np.sqrt(xx2 ** 2 + yy2 ** 2)
    ang = np.abs(np.arctan2(xx2, yy2 + 1e-3))
    fan = np.clip(1 - r, 0, 1) ** 1.8 * smoothstep(1.35, 0.6, ang)
    Image.fromarray((fan * 255).astype(np.uint8), "L").convert("RGBA").save(os.path.join(out, "glow_fan.png"))
    for name, a in (("glow_round.png", round_), ("glow_fan.png", fan)):
        img = Image.new("RGBA", (n, n), (255, 255, 255, 0))
        img.putalpha(Image.fromarray((a * 255).astype(np.uint8), "L"))
        img.save(os.path.join(out, name))
    print("wrote glow textures")


if __name__ == "__main__":
    if len(__import__("sys").argv) > 1 and __import__("sys").argv[1] == "box106":
        box106()
        raise SystemExit
    for fn in [box106, desk, chair, table, cabinet, bed, locker, plant, lab_bench, crate, sofa, toilet, shelf, med_bed,
               cooler, barrel]:
        fn()
        _cache.clear()
    glow_textures()
    for fn in [computer, server, vending, console, ceiling_lamp, wall_lamp]:
        fn(False)
        fn(True)
        _cache.clear()
