#!/usr/bin/env python3
"""Generates the material textures in assets/textures/.

Everything is procedural (seamless FFT noise + height maps with baked lighting),
so the textures are original and can be regenerated or tweaked here.

    python3 tools/gen_textures.py

Light comes from the top-left, matching the in-game shadows.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "textures")
LIGHT = np.array([-0.5, -0.6, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)


# ---------------------------------------------------------------- helpers

def noise(h, w, beta=2.0, seed=0, ax=1.0, ay=1.0, fmin=0.0):
    """Seamless (periodic) 1/f^beta noise in 0..1. ax/ay stretch features:
    ay > 1 gives vertical streaks, ax > 1 horizontal ones."""
    rng = np.random.default_rng(seed)
    spec = np.fft.fft2(rng.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None] * ay
    fx = np.fft.fftfreq(w)[None, :] * ax
    f = np.sqrt(fx ** 2 + fy ** 2)
    f[0, 0] = 1.0
    spec *= 1.0 / f ** (beta / 2.0)
    spec[f < fmin] = 0
    spec[0, 0] = 0
    n = np.real(np.fft.ifft2(spec))
    return (n - n.min()) / (n.max() - n.min())


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def shade(height, strength, wrap=True):
    """Lambert lighting from a height map, normalised so flat ground = 1.0."""
    if wrap:
        gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5
        gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5
    else:
        gy, gx = np.gradient(height)
    n = np.stack([-gx * strength, -gy * strength, np.ones_like(height)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    d = np.clip(n @ LIGHT, 0.0, 1.0)
    return d / LIGHT[2]


def scratches(h, w, count, seed, length=(6, 40), width=1, angle=None, alpha=1.0):
    """Thin random line segments, returned as a 0..1 mask (wraps around edges)."""
    rng = np.random.default_rng(seed)
    img = Image.new("L", (w * 3, h * 3), 0)
    d = ImageDraw.Draw(img)
    for _ in range(count):
        x, y = rng.uniform(w, 2 * w), rng.uniform(h, 2 * h)
        a = rng.uniform(0, np.pi) if angle is None else angle + rng.normal(0, 0.15)
        ln = rng.uniform(*length)
        d.line([(x, y), (x + np.cos(a) * ln, y + np.sin(a) * ln)],
               fill=int(255 * alpha * rng.uniform(0.4, 1.0)), width=width)
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    big = np.asarray(img, dtype=np.float32) / 255.0
    # Fold the 3x3 canvas back so lines crossing an edge wrap around
    out = np.zeros((h, w), np.float32)
    for i in range(3):
        for j in range(3):
            out = np.maximum(out, big[i * h:(i + 1) * h, j * w:(j + 1) * w])
    return out


def save(name, rgb):
    rgb = np.clip(rgb, 0.0, 1.0)
    Image.fromarray((rgb * 255 + 0.5).astype(np.uint8), "RGB").save(os.path.join(OUT, name))
    print("wrote", name, rgb.shape[1], "x", rgb.shape[0])


def col(c):
    return np.array(c, dtype=np.float32)[None, None, :]


# ---------------------------------------------------------------- materials

def wall_cap():
    """Top of a wall, 1 tile. Grey so the game can tint it per wall type."""
    s = 128
    h = 0.6 * noise(s, s, 2.2, 1) + 0.25 * noise(s, s, 1.0, 2)
    pits = smoothstep(0.82, 0.9, noise(s, s, 0.3, 3))
    h -= pits * 0.4
    a = 0.88 + 0.22 * noise(s, s, 2.6, 4)
    a *= 0.95 + 0.1 * noise(s, s, 0.8, 5)
    a -= 0.1 * smoothstep(0.65, 0.85, noise(s, s, 2.0, 6))
    a -= pits * 0.15
    rgb = col([0.5, 0.5, 0.5]) * a[..., None] * shade(h, 2.5)[..., None]
    save("wall_cap.png", rgb)


def wall_face():
    """South-facing wall face, 2 tiles wide (repeats horizontally).
    Top to bottom: painted plaster, bolted metal rail, dark skirting."""
    w, h = 256, 160
    v = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    x = np.ones((h, 1)) * np.arange(w)[None, :]
    rail_top, rail_bot = 0.56, 0.65

    # Painted plaster
    plaster_h = 0.5 * noise(h, w, 2.4, 10) + 0.15 * noise(h, w, 0.9, 11)
    paint = col([0.79, 0.77, 0.72]) * (0.94 + 0.08 * noise(h, w, 2.8, 12))[..., None]
    paint *= (0.97 + 0.05 * noise(h, w, 0.7, 13))[..., None]
    # Water streaks running down from the top
    streak = noise(h, w, 1.8, 14, ax=1.0, ay=14.0)
    streak_m = smoothstep(0.55, 0.8, streak) * (0.4 + 0.6 * v / rail_top)
    paint = paint * (1 - 0.22 * streak_m[..., None]) + col([0.05, 0.04, 0.0]) * streak_m[..., None] * 0.3
    # Grime collecting under the cap and above the rail
    paint *= (1 - 0.28 * np.exp(-v / 0.05))[..., None]
    paint *= (1 - 0.18 * np.exp(-np.abs(rail_top - v) / 0.05))[..., None]
    paint -= 0.06 * smoothstep(0.6, 0.85, noise(h, w, 2.2, 15))[..., None]
    # Chipped paint showing grey concrete underneath
    chip_n = noise(h, w, 1.7, 16) * 0.75 + noise(h, w, 0.6, 17) * 0.25
    chips = smoothstep(0.79, 0.81, chip_n)
    chip_edge = smoothstep(0.75, 0.79, chip_n) - chips
    concrete = col([0.46, 0.46, 0.45]) * (0.85 + 0.25 * noise(h, w, 1.0, 18))[..., None]
    paint = paint * (1 - chips[..., None]) + concrete * chips[..., None]
    paint *= (1 - 0.25 * chip_edge)[..., None]
    plaster_h = plaster_h - chips * 0.35
    paint *= shade(plaster_h, 3.0)[..., None]

    # Metal rail: rounded profile, brushed, bolts every 64px
    rv = np.clip((v - rail_top) / (rail_bot - rail_top), 0, 1)
    brushed = noise(h, w, 1.5, 20, ax=16.0, ay=1.0)
    rail = col([0.44, 0.45, 0.47]) * (0.85 + 0.25 * brushed)[..., None]
    profile = 0.55 + 0.75 * np.cos((rv - 0.25) * np.pi * 0.9).clip(0, 1)
    rail *= profile[..., None]
    rail_px = (rail_bot - rail_top) * h
    bx = (x % 64) - 32
    by = (rv - 0.5) * rail_px
    r = np.sqrt(bx ** 2 + by ** 2)
    bolt = smoothstep(4.5, 3.5, r)
    bolt_h = np.sqrt(np.clip(1 - (r / 4.0) ** 2, 0, 1))
    bolt_shade = 0.6 + 0.8 * np.clip((-bx * 0.5 - by * 0.6) / 4.0 + bolt_h * 0.6, 0, 1)
    rail = rail * (1 - bolt[..., None]) + col([0.5, 0.5, 0.52]) * (bolt * bolt_shade)[..., None]
    rust = smoothstep(0.6, 0.85, noise(h, w, 1.5, 21)) * smoothstep(10, 3, r + np.abs(by) * 0.3)
    rail = rail * (1 - 0.5 * rust[..., None]) + col([0.35, 0.2, 0.1]) * (0.5 * rust)[..., None]
    rail *= (1 - 0.6 * (smoothstep(0.12, 0.0, rv) + smoothstep(0.88, 1.0, rv)))[..., None]

    # Skirting: dark painted metal with scuffs and floor dirt
    sv = np.clip((v - rail_bot) / (1 - rail_bot), 0, 1)
    skirt = col([0.2, 0.2, 0.21]) * (0.9 + 0.15 * noise(h, w, 2.0, 30))[..., None]
    scuff = smoothstep(0.7, 0.9, noise(h, w, 1.2, 31, ax=10.0, ay=1.0))
    skirt += col([0.08, 0.08, 0.08]) * scuff[..., None]
    skirt += col([0.18, 0.18, 0.18]) * (scratches(h, w, 30, 32, (5, 25), 1, angle=0.0, alpha=0.6) * (sv > 0.05))[..., None]
    skirt *= (1 - 0.35 * smoothstep(0.6, 1.0, sv))[..., None]
    skirt = skirt * (1 - 0.3 * smoothstep(0.75, 1.0, sv)[..., None]) + col([0.08, 0.06, 0.04]) * (0.3 * smoothstep(0.75, 1.0, sv))[..., None]
    skirt *= (1 + 0.35 * smoothstep(0.06, 0.0, sv))[..., None]   # lit top lip
    joint = (np.abs((x % 128) - 64) < 0.8) & (sv > 0)
    skirt[joint] *= 0.5

    rgb = np.where((v < rail_top)[..., None], paint, np.where((v < rail_bot)[..., None], rail, skirt))
    rgb *= (0.97 + 0.05 * noise(h, w, 0.5, 40))[..., None]
    save("wall_face.png", rgb)
    return rgb


FACE_W, FACE_H = 256, 160


def _face_grids():
    v = np.linspace(0, 1, FACE_H)[:, None] * np.ones((1, FACE_W))
    x = np.ones((FACE_H, 1)) * np.arange(FACE_W)[None, :]
    return v, x


def _skirting(v, x, top, seed, base=0.2):
    """Dark base strip used under several wall types."""
    sv = np.clip((v - top) / (1 - top), 0, 1)
    sk = col([base, base, base + 0.01]) * (0.9 + 0.15 * noise(FACE_H, FACE_W, 2.0, seed))[..., None]
    sk += col([0.07, 0.07, 0.07]) * smoothstep(0.7, 0.9, noise(FACE_H, FACE_W, 1.2, seed + 1, ax=10.0))[..., None]
    sk *= (1 - 0.35 * smoothstep(0.6, 1.0, sv))[..., None]
    sk *= (1 + 0.35 * smoothstep(0.08, 0.0, sv))[..., None]
    return sk


def face_reinforced(concrete_face):
    """Dark grey paint with a hazard band above the skirting."""
    v, x = _face_grids()
    lum = concrete_face.mean(-1, keepdims=True)
    rgb = (concrete_face * 0.3 + lum * 0.7) * col([0.58, 0.6, 0.64])
    band = (v > 0.5) & (v < 0.6)
    stripe = (((x + v * FACE_H) // 14) % 2) == 0
    hz = np.where(stripe[..., None], col([0.66, 0.5, 0.1]), col([0.06, 0.06, 0.06])) * (0.8 + 0.3 * noise(FACE_H, FACE_W, 2.0, 700))[..., None]
    rgb[band] = hz[band]
    return rgb


def face_brick():
    v, x = _face_grids()
    top = 0.82
    bh, bw = 13.0, 42.0
    row = np.floor(v * FACE_H / bh)
    bx = (x + (row % 2) * bw / 2) % bw
    by = (v * FACE_H) % bh
    mortar = (bx < 3) | (by < 2.5)
    rng = np.random.default_rng(710)
    tint = rng.uniform(0.82, 1.12, (int(FACE_H / bh) + 2, int(FACE_W / bw) + 2))
    t = tint[row.astype(int), ((x + (row % 2) * bw / 2) // bw).astype(int) % tint.shape[1]]
    brick = col([0.5, 0.27, 0.2]) * (t * (0.85 + 0.25 * noise(FACE_H, FACE_W, 1.4, 711)))[..., None]
    brick -= col([0.06, 0.05, 0.04]) * smoothstep(0.6, 0.85, noise(FACE_H, FACE_W, 2.0, 712))[..., None]
    h = np.where(mortar, 0.0, 1.0) * smoothstep(0, 1.5, np.minimum(bx - 3, by - 2.5).clip(0)) + 0.1 * noise(FACE_H, FACE_W, 0.8, 713)
    rgb = np.where(mortar[..., None], col([0.42, 0.4, 0.37]), brick)
    rgb *= shade(h, 2.0, wrap=False)[..., None]
    rgb *= (1 - 0.25 * np.exp(-v / 0.06))[..., None]
    sk = _skirting(v, x, top, 714, 0.16)
    return np.where((v < top)[..., None], rgb, sk)


def face_tiled():
    v, x = _face_grids()
    top = 0.78
    ts = 26.0
    tx, ty = x % ts, (v * FACE_H) % ts
    grout = (tx < 2) | (ty < 2)
    d = np.minimum(np.minimum(tx - 2, ts - tx), np.minimum(ty - 2, ts - ty)).clip(0)
    h = smoothstep(0, 3, d)
    rng = np.random.default_rng(720)
    tint = rng.uniform(0.95, 1.02, (int(FACE_H / ts) + 2, int(FACE_W / ts) + 2))
    t = tint[(v * FACE_H // ts).astype(int), (x // ts).astype(int)]
    tile = col([0.86, 0.88, 0.88]) * t[..., None]
    tile -= col([0.06, 0.06, 0.05]) * smoothstep(0.6, 0.85, noise(FACE_H, FACE_W, 2.0, 721))[..., None]
    rgb = np.where(grout[..., None], col([0.55, 0.55, 0.52]), tile)
    rgb *= shade(h, 1.2, wrap=False)[..., None]
    rgb *= (1 - 0.22 * np.exp(-v / 0.06))[..., None]
    # Grimy band of darker tiles at the bottom
    sk = np.where(grout[..., None], col([0.18, 0.18, 0.18]), col([0.32, 0.33, 0.34]) * t[..., None]) * shade(h, 1.2, wrap=False)[..., None]
    sk *= (1 - 0.35 * smoothstep(top + 0.12, 1.0, v))[..., None]
    return np.where((v < top)[..., None], rgb, sk)


def face_steel():
    v, x = _face_grids()
    top = 0.84
    pw = 64.0
    px = x % pw
    seam = (px < 2) | (px > pw - 2)
    rib = (np.abs(v - 0.28) < 0.025) | (np.abs(v - 0.62) < 0.025)
    h = np.where(seam, 0.0, 0.6) + np.where(rib, 0.5, 0.0) + 0.05 * noise(FACE_H, FACE_W, 1.0, 730)
    for ry in (0.1, 0.45, 0.75):
        for rx in (6.0, pw - 6.0):
            r = np.hypot(px - rx, (v - ry) * FACE_H)
            h = np.maximum(h, np.where(r < 3, 0.9 + np.sqrt(np.clip(1 - (r / 3) ** 2, 0, 1)) * 0.4, 0))
    steel = col([0.36, 0.38, 0.41]) * (0.85 + 0.25 * noise(FACE_H, FACE_W, 2.2, 731))[..., None]
    steel += col([0.1, 0.1, 0.1]) * scratches(FACE_H, FACE_W, 50, 732, (5, 25), 1, alpha=0.5)[..., None]
    rust = smoothstep(0.7, 0.9, noise(FACE_H, FACE_W, 2.0, 733)) * (v[..., ] > 0.5)
    steel = steel * (1 - 0.4 * rust[..., None]) + col([0.3, 0.17, 0.08]) * (0.4 * rust)[..., None]
    rgb = steel * shade(h, 2.5, wrap=False)[..., None]
    rgb *= (1 - 0.25 * np.exp(-v / 0.06))[..., None]
    sk = _skirting(v, x, top, 734, 0.14)
    return np.where((v < top)[..., None], rgb, sk)


def face_glass():
    """Observation window: dark metal sill and lintel, glass with reflections."""
    v, x = _face_grids()
    lintel, sill = 0.14, 0.78
    frame = col([0.2, 0.21, 0.22]) * (0.85 + 0.25 * noise(FACE_H, FACE_W, 2.0, 740))[..., None]
    mull = ((x % 128) < 5) | ((x % 128) > 123)
    glass = col([0.12, 0.17, 0.2]) * (0.9 + 0.15 * noise(FACE_H, FACE_W, 1.5, 741))[..., None]
    refl = smoothstep(6, 0, np.abs(((x - v * FACE_H * 0.8) % 90) - 20)) * 0.25
    refl += smoothstep(3, 0, np.abs(((x - v * FACE_H * 0.8) % 90) - 34)) * 0.12
    glass += col([0.6, 0.7, 0.75]) * refl[..., None]
    glass += col([0.05, 0.06, 0.07]) * scratches(FACE_H, FACE_W, 15, 742, (8, 30), 1, alpha=0.4)[..., None]
    in_glass = (v > lintel) & (v < sill) & ~mull
    rgb = np.where(in_glass[..., None], glass, frame)
    edge = (np.abs(v - lintel) < 0.015) | (np.abs(v - sill) < 0.015)
    rgb[edge] *= 0.4
    rgb[(v > sill) & (v < sill + 0.03)] *= 1.4   # lit sill edge
    sk = _skirting(v, x, 0.84, 743, 0.15)
    return np.where((v < 0.84)[..., None], rgb, sk)


def face_lcz():
    """Light-zone panel wall: big off-white enamel panels, a black band at hip
    height and a grey base. Clean, clinical, a little scuffed."""
    v, x = _face_grids()
    top = 0.8
    pw = 128.0
    px = x % pw
    seam = smoothstep(2.2, 0.8, np.minimum(px, pw - px))
    h = 1.0 - seam + 0.03 * noise(FACE_H, FACE_W, 1.2, 800)
    panel = col([0.8, 0.8, 0.77]) * (0.95 + 0.06 * noise(FACE_H, FACE_W, 2.6, 801))[..., None]
    panel -= col([0.05, 0.05, 0.04]) * smoothstep(0.65, 0.9, noise(FACE_H, FACE_W, 2.0, 802))[..., None]
    # Faint vertical grime runs from the ceiling
    streak = smoothstep(0.6, 0.85, noise(FACE_H, FACE_W, 1.8, 803, ay=12.0)) * (1 - v)
    panel *= (1 - 0.12 * streak)[..., None]
    # Black band with a thin light pinstripe above it
    band = (v > 0.47) & (v < 0.56)
    pin = (v > 0.445) & (v < 0.455)
    rgb = panel * np.clip(shade(h, 1.5, wrap=False), 0.6, 1.08)[..., None]
    rgb *= (1 - 0.55 * seam)[..., None]
    rgb[band] = (col([0.06, 0.06, 0.065]) * (0.9 + 0.2 * noise(FACE_H, FACE_W, 2.0, 804))[..., None])[band]
    rgb[pin] *= 0.55
    # Scuffs where carts hit the lower panel
    scuff = scratches(FACE_H, FACE_W, 25, 805, (6, 22), 1, angle=0.0, alpha=0.7) * (v > 0.6)
    rgb *= (1 - 0.25 * scuff)[..., None]
    rgb *= (1 - 0.22 * np.exp(-v / 0.05))[..., None]
    sk = _skirting(v, x, top, 806, 0.34)
    return np.where((v < top)[..., None], rgb, sk)


def face_hcz():
    """Heavy-zone wall: dark stained concrete with two pipes running along it,
    clamped every half-tile, rust drips running down beneath them."""
    v, x = _face_grids()
    top = 0.86
    conc = col([0.27, 0.27, 0.26]) * (0.8 + 0.3 * noise(FACE_H, FACE_W, 2.4, 810))[..., None]
    conc *= (0.9 + 0.15 * noise(FACE_H, FACE_W, 0.8, 811))[..., None]
    h = 0.4 * noise(FACE_H, FACE_W, 2.4, 812)
    # Formwork lines
    form = (np.abs((v * FACE_H) % 40 - 20) > 19.2)
    conc[form] *= 0.7
    rgb = conc * shade(h, 2.0, wrap=False)[..., None]
    # Rust/water drips below the pipes
    drip = smoothstep(0.65, 0.85, noise(FACE_H, FACE_W, 1.6, 813, ay=20.0)) * (v > 0.36)
    drip *= smoothstep(1.0, 0.4, v)
    rgb = rgb * (1 - 0.35 * drip[..., None]) + col([0.25, 0.12, 0.05]) * (0.35 * drip)[..., None]
    # Pipes: (centre v, radius px, colour)
    for cv, rad, pc in ((0.2, 7.0, [0.32, 0.33, 0.3]), (0.33, 4.5, [0.35, 0.22, 0.12])):
        d = (v - cv) * FACE_H
        inside = np.abs(d) < rad
        prof = np.sqrt(np.clip(1 - (d / rad) ** 2, 0, 1))
        light = 0.35 + 0.9 * np.clip(prof * 0.8 - d / rad * 0.45, 0, 1.2)
        pipe = col(pc) * (0.85 + 0.25 * noise(FACE_H, FACE_W, 1.5, 814, ax=14.0))[..., None] * light[..., None]
        rust = smoothstep(0.7, 0.9, noise(FACE_H, FACE_W, 2.0, 815))
        pipe = pipe * (1 - 0.5 * rust[..., None]) + col([0.3, 0.14, 0.06]) * (0.5 * rust)[..., None]
        # Shadow cast on the wall just below the pipe
        sh = smoothstep(rad + 6, rad, d) * (d > 0)
        rgb *= (1 - 0.45 * sh)[..., None]
        # Clamp every 64px
        clamp = (np.abs((x % 64) - 32) < 3) & (np.abs(d) < rad + 2)
        pipe[clamp] = (col([0.16, 0.16, 0.16]) * light[..., None])[clamp]
        rgb = np.where(inside[..., None] | clamp[..., None], pipe, rgb)
    rgb *= (1 - 0.3 * np.exp(-v / 0.06))[..., None]
    sk = _skirting(v, x, top, 816, 0.1)
    return np.where((v < top)[..., None], rgb, sk)


def face_office():
    """Office wall: faded beige wallpaper with thin stripes over dark wood wainscoting."""
    v, x = _face_grids()
    rail, top = 0.52, 0.9
    stripe = 0.5 + 0.5 * np.cos(x / 16.0 * np.pi * 2)
    paper = col([0.62, 0.57, 0.46]) * (0.93 + 0.04 * stripe + 0.08 * noise(FACE_H, FACE_W, 2.6, 820))[..., None]
    stain = smoothstep(0.62, 0.85, noise(FACE_H, FACE_W, 1.6, 821))
    paper = paper * (1 - 0.2 * stain[..., None]) + col([0.3, 0.24, 0.12]) * (0.12 * stain)[..., None]
    paper *= (1 - 0.3 * np.exp(-v / 0.06))[..., None]
    # Wainscot: vertical boards with grain
    bw = 32.0
    bx = x % bw
    grain = noise(FACE_H, FACE_W, 1.4, 822, ax=1.0, ay=18.0)
    wood = col([0.3, 0.18, 0.1]) * (0.75 + 0.45 * grain)[..., None]
    rng = np.random.default_rng(823)
    tint = rng.uniform(0.85, 1.1, int(FACE_W / bw) + 1)
    wood *= tint[(x // bw).astype(int)][..., None]
    h = 1.0 - smoothstep(1.6, 0.4, np.minimum(bx, bw - bx))
    wood *= shade(h, 2.0, wrap=False)[..., None]
    # Chair rail moulding
    rv = (v - rail) * FACE_H
    moulding = np.abs(rv) < 3.5
    mlight = 0.6 + 0.6 * np.clip(-rv / 3.5 + 0.3, 0, 1)
    rgb = np.where((v < rail)[..., None], paper, wood)
    rgb[moulding] = (col([0.36, 0.22, 0.12]) * mlight[..., None])[moulding]
    rgb[(rv > 3.5) & (rv < 6)] *= 0.6
    sk = _skirting(v, x, top, 824, 0.09)
    return np.where((v < top)[..., None], rgb, sk)


def face_lab():
    """LCZ lab wall: washable white upper wall, grey lower half, a blue guide stripe."""
    v, x = _face_grids()
    split, top = 0.5, 0.88
    upper = col([0.83, 0.84, 0.84]) * (0.95 + 0.06 * noise(FACE_H, FACE_W, 2.4, 830))[..., None]
    lower = col([0.5, 0.52, 0.53]) * (0.9 + 0.12 * noise(FACE_H, FACE_W, 2.0, 831))[..., None]
    # Panel joints every 96px on the lower half
    joint = smoothstep(1.6, 0.4, np.minimum(x % 96, 96 - x % 96))
    lower *= (1 - 0.35 * joint)[..., None]
    rgb = np.where((v < split)[..., None], upper, lower)
    stripe = (v > split - 0.07) & (v < split - 0.02)
    rgb[stripe] = (col([0.12, 0.3, 0.55]) * (0.92 + 0.1 * noise(FACE_H, FACE_W, 2.0, 832))[..., None])[stripe]
    rgb[(v > split - 0.005) & (v < split + 0.01)] *= 0.55
    grime = smoothstep(0.62, 0.85, noise(FACE_H, FACE_W, 1.6, 833, ay=8.0)) * (v > split)
    rgb *= (1 - 0.18 * grime)[..., None]
    rgb *= (1 - 0.25 * np.exp(-v / 0.05))[..., None]
    sk = _skirting(v, x, top, 834, 0.18)
    return np.where((v < top)[..., None], rgb, sk)


def face_blast():
    """HCZ blast wall: bolted dark armour plates over a yellow/black hazard kickplate."""
    v, x = _face_grids()
    top = 0.8
    pw, ph = 128.0, 0.4
    px, pv = x % pw, (v % ph) / ph
    seam = smoothstep(2.0, 0.5, np.minimum(px, pw - px)) + smoothstep(0.02, 0.005, np.minimum(pv, 1 - pv))
    seam = np.clip(seam, 0, 1)
    h = 1.0 - seam + 0.08 * noise(FACE_H, FACE_W, 2.2, 840)
    plate = col([0.2, 0.21, 0.22]) * (0.85 + 0.25 * noise(FACE_H, FACE_W, 2.0, 841))[..., None]
    rust = smoothstep(0.66, 0.86, noise(FACE_H, FACE_W, 2.0, 842)) * (0.5 + 0.5 * v)
    plate = plate * (1 - 0.4 * rust[..., None]) + col([0.28, 0.13, 0.06]) * (0.4 * rust)[..., None]
    plate += col([0.1, 0.1, 0.1]) * scratches(FACE_H, FACE_W, 40, 843, (5, 25), 1, alpha=0.6)[..., None]
    rgb = plate * shade(h, 2.0, wrap=False)[..., None]
    # Bolts along each plate edge
    bx = (x % 32) - 16
    for bv in (0.05, 0.35, 0.45, 0.75):
        d = np.sqrt(bx ** 2 + ((v - bv) * FACE_H) ** 2)
        bolt = d < 4.0
        rgb[bolt] = (col([0.36, 0.37, 0.38]) * (1.2 - d / 6.0)[..., None])[bolt]
    # Hazard kickplate
    kick = (v > top - 0.12) & (v < top)
    diag = ((x + v * FACE_H) // 22) % 2 == 0
    haz = np.where(diag[..., None], col([0.72, 0.56, 0.1]), col([0.06, 0.06, 0.06]))
    haz *= (0.8 + 0.3 * noise(FACE_H, FACE_W, 2.0, 844))[..., None]
    wear = smoothstep(0.7, 0.9, noise(FACE_H, FACE_W, 2.4, 845))
    haz = haz * (1 - 0.5 * wear[..., None]) + col([0.25, 0.25, 0.25]) * (0.5 * wear)[..., None]
    rgb = np.where(kick[..., None], haz, rgb)
    rgb *= (1 - 0.3 * np.exp(-v / 0.06))[..., None]
    sk = _skirting(v, x, top, 846, 0.1)
    return np.where((v < top)[..., None], rgb, sk)


def face_entrance():
    """EZ wall: warm plaster, a wooden rail with a recessed light strip, dark base."""
    v, x = _face_grids()
    rail, top = 0.58, 0.9
    plaster = col([0.72, 0.68, 0.61]) * (0.93 + 0.08 * noise(FACE_H, FACE_W, 2.6, 850))[..., None]
    plaster *= (0.97 + 0.04 * noise(FACE_H, FACE_W, 0.8, 851))[..., None]
    plaster *= (1 - 0.3 * np.exp(-v / 0.06))[..., None]
    lower = col([0.6, 0.56, 0.5]) * (0.92 + 0.08 * noise(FACE_H, FACE_W, 2.2, 852))[..., None]
    joint = smoothstep(1.4, 0.3, np.minimum(x % 128, 128 - x % 128))
    lower *= (1 - 0.25 * joint)[..., None]
    rgb = np.where((v < rail)[..., None], plaster, lower)
    rv = (v - rail) * FACE_H
    grain = noise(FACE_H, FACE_W, 1.4, 853, ax=1.0, ay=18.0)
    wood = col([0.42, 0.27, 0.15]) * (0.8 + 0.4 * grain)[..., None]
    band = (rv > -7) & (rv < 5)
    light = 0.7 + 0.5 * np.clip(-rv / 7.0, 0, 1)
    rgb[band] = (wood * light[..., None])[band]
    glow = (rv > -11) & (rv <= -7)
    rgb[glow] = col([0.95, 0.88, 0.7])
    above = (rv > -26) & (rv <= -11)
    rgb[above] = rgb[above] * (1 + 0.35 * np.clip((rv[above] + 26) / 15.0, 0, 1))[..., None]
    rgb[(rv >= 5) & (rv < 8)] *= 0.6
    sk = _skirting(v, x, top, 854, 0.12)
    return np.where((v < top)[..., None], rgb, sk)


def wall_faces_atlas(concrete_face):
    """All wall faces stacked vertically, in Defs.Wall order (CONCRETE=1 first row)."""
    rows = [concrete_face, face_reinforced(concrete_face), face_brick(), face_tiled(), face_steel(), face_glass(),
            face_lcz(), face_hcz(), face_office(), face_lab(), face_blast(), face_entrance()]
    save("wall_faces.png", np.concatenate(rows, axis=0))


def concrete_floor():
    """Polished concrete, 4x4 tiles, with a saw-cut joint along the texture edge."""
    s = 512
    a = 0.86 + 0.2 * noise(s, s, 2.6, 50)
    a *= 0.93 + 0.12 * noise(s, s, 1.8, 51)
    a *= 0.96 + 0.08 * noise(s, s, 0.4, 52)
    rng = np.random.default_rng(53)
    speck = rng.random((s, s))
    a += np.where(speck > 0.985, 0.08, 0) - np.where(speck < 0.012, 0.07, 0)
    ridge = 1 - np.abs(2 * noise(s, s, 2.0, 54) - 1)
    cracks = smoothstep(0.975, 0.995, ridge) * smoothstep(0.55, 0.75, noise(s, s, 2.0, 55))
    a -= 0.25 * cracks
    stain = smoothstep(0.66, 0.86, noise(s, s, 2.3, 56))
    rgb = col([0.5, 0.5, 0.5]) * a[..., None]
    rgb = rgb * (1 - 0.18 * stain[..., None]) + col([0.04, 0.035, 0.02]) * stain[..., None]
    rgb += col([0.06, 0.06, 0.06]) * scratches(s, s, 220, 57, (8, 60), 1, alpha=0.5)[..., None]
    rgb *= (1 - 0.1 * smoothstep(0.7, 0.9, noise(s, s, 1.2, 58, ax=6.0)))[..., None]
    # Saw-cut joints at the texture border (every 4 tiles)
    yy, xx = np.mgrid[0:s, 0:s]
    jd = np.minimum(np.minimum(xx, s - 1 - xx), np.minimum(yy, s - 1 - yy))
    rgb *= (1 - 0.3 * (jd < 1.5))[..., None]
    rgb *= (1 + 0.08 * ((jd >= 1.5) & (jd < 3)))[..., None]
    save("floor_concrete.png", rgb)


def tile_floor():
    """Glazed white ceramic, 2x2 game tiles = 4x4 ceramic tiles of 64px."""
    s, cell, grout = 256, 64, 3.0
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    lx, ly = xx % cell, yy % cell
    d = np.minimum(np.minimum(lx, cell - 1 - lx), np.minimum(ly, cell - 1 - ly))
    in_tile = smoothstep(grout - 0.5, grout + 0.5, d)
    height = smoothstep(grout - 0.5, grout + 2.5, d) * 1.0 + 0.04 * noise(s, s, 2.0, 60)
    rng = np.random.default_rng(61)
    tint = rng.uniform(0.95, 1.02, (s // cell, s // cell))
    t = tint[(yy // cell).astype(int), (xx // cell).astype(int)]
    ceramic = col([0.86, 0.88, 0.88]) * (t * (0.97 + 0.04 * noise(s, s, 1.2, 62)))[..., None]
    ceramic -= col([0.05, 0.05, 0.045]) * smoothstep(0.65, 0.9, noise(s, s, 2.4, 63))[..., None]
    ceramic *= (1 - 0.1 * smoothstep(grout + 8, grout, d))[..., None]       # grime near grout
    gloss = smoothstep(0.55, 0.85, noise(s, s, 3.0, 64)) * 0.06
    groutc = col([0.42, 0.41, 0.38]) * (0.8 + 0.3 * noise(s, s, 1.0, 65))[..., None]
    rgb = ceramic * in_tile[..., None] + groutc * (1 - in_tile[..., None])
    rgb *= shade(height, 0.4)[..., None]
    rgb += gloss[..., None] * in_tile[..., None]
    cr = scratches(s, s, 6, 66, (10, 30), 1, alpha=0.8) * in_tile
    rgb *= (1 - 0.3 * cr)[..., None]
    save("floor_tile.png", rgb)


def steel_floor():
    """Diamond tread plate, 2x2 game tiles (128px each) with weld seams between plates."""
    s, plate = 256, 128
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    c = 16.0
    cx, cy = np.floor(xx / c), np.floor(yy / c)
    u, v = (xx % c) - c / 2, (yy % c) - c / 2
    flip = ((cx + cy) % 2) == 1
    ru = np.where(flip, (u + v), (u - v)) * 0.7071
    rv = np.where(flip, (u - v), (u + v)) * 0.7071
    bump = np.sqrt(np.clip(1 - (ru / 6.5) ** 2 - (rv / 1.6) ** 2, 0, 1))
    height = bump * 1.0 + 0.05 * noise(s, s, 1.5, 70)
    # Weld beads between plates
    pd = np.minimum(np.minimum(xx % plate, plate - 1 - xx % plate), np.minimum(yy % plate, plate - 1 - yy % plate))
    bead = smoothstep(3.0, 0.0, pd) * (0.7 + 0.5 * noise(s, s, 0.8, 71))
    height = np.maximum(height * smoothstep(2.0, 6.0, pd), bead * 0.8)
    a = 0.88 + 0.2 * noise(s, s, 2.4, 72)
    rgb = col([0.42, 0.45, 0.49]) * a[..., None]
    rgb *= shade(height, 2.2)[..., None]
    rgb *= (1 - 0.25 * (1 - bump) * smoothstep(0.5, 0.8, noise(s, s, 2.0, 73)))[..., None]  # dirt between bumps
    rust = smoothstep(0.72, 0.9, noise(s, s, 2.2, 74))
    rgb = rgb * (1 - 0.4 * rust[..., None]) + col([0.3, 0.18, 0.1]) * (0.4 * rust)[..., None]
    rgb += col([0.12, 0.12, 0.13]) * scratches(s, s, 160, 75, (6, 40), 1, alpha=0.7)[..., None]
    rgb *= (1 - 0.45 * smoothstep(3.0, 0.5, pd) * (bead < 0.3))[..., None]
    save("floor_steel.png", rgb)


def grating_floor():
    """Open steel grating over a dark void, 2x2 game tiles with a frame per tile."""
    s, plate = 256, 128
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    pitch = 10.0
    bar_x = np.abs((xx % pitch) - pitch / 2) > pitch / 2 - 2.0     # load bars
    bar_y = np.abs((yy % (pitch * 3)) - pitch * 1.5) > pitch * 1.5 - 1.5   # cross rods
    pd = np.minimum(np.minimum(xx % plate, plate - 1 - xx % plate), np.minimum(yy % plate, plate - 1 - yy % plate))
    frame = pd < 5
    metal = bar_x | bar_y | frame
    h = np.where(frame, 1.0, np.where(bar_x, 0.8, np.where(bar_y, 0.6, 0.0)))
    a = 0.85 + 0.25 * noise(s, s, 2.2, 90)
    steel = col([0.34, 0.35, 0.36]) * a[..., None]
    rust = smoothstep(0.68, 0.88, noise(s, s, 2.0, 91))
    steel = steel * (1 - 0.45 * rust[..., None]) + col([0.3, 0.16, 0.07]) * (0.45 * rust)[..., None]
    steel += col([0.1, 0.1, 0.1]) * scratches(s, s, 80, 92, (6, 30), 1, alpha=0.6)[..., None]
    # Void below: near black, with a hint of pipes/cables far down
    void = col([0.03, 0.03, 0.03]) + col([0.05, 0.045, 0.04]) * smoothstep(0.55, 0.8, noise(s, s, 1.6, 93, ax=8.0))[..., None]
    rgb = np.where(metal[..., None], steel * shade(h, 1.5)[..., None], void)
    # Bars shadow the void next to them
    rgb *= (1 - 0.3 * frame * (pd > 3.5))[..., None]
    save("floor_grating.png", rgb)


def carpet_floor():
    """Worn blue-grey office carpet tiles (50cm squares, laid quarter-turned)."""
    s, cell = 256, 64
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    turn = ((xx // cell + yy // cell) % 2) == 1
    pile_h = noise(s, s, 1.0, 100, ax=1.0, ay=10.0)
    pile_v = noise(s, s, 1.0, 101, ax=10.0, ay=1.0)
    pile = np.where(turn, pile_v, pile_h)
    fibre = noise(s, s, 0.6, 102)
    rgb = col([0.25, 0.28, 0.33]) * (0.8 + 0.25 * pile + 0.15 * fibre)[..., None]
    # Small fleck pattern
    rng = np.random.default_rng(103)
    fl = rng.random((s, s)) > 0.985
    rgb[fl] *= 1.35
    # Seams between carpet tiles
    d = np.minimum(np.minimum(xx % cell, cell - 1 - xx % cell), np.minimum(yy % cell, cell - 1 - yy % cell))
    rgb *= (1 - 0.18 * (d < 1.0))[..., None]
    # Traffic wear and coffee stains
    wear = smoothstep(0.5, 0.85, noise(s, s, 1.2, 104))
    rgb = rgb * (1 + 0.15 * wear[..., None])
    stain = smoothstep(0.78, 0.86, noise(s, s, 2.4, 105))
    rgb = rgb * (1 - 0.35 * stain[..., None]) + col([0.12, 0.08, 0.04]) * (0.2 * stain)[..., None]
    save("floor_carpet.png", rgb)


def terrazzo_floor():
    """EZ terrazzo: polished cement with marble chips, brass divider strips per 2 tiles."""
    s = 256
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    rgb = col([0.66, 0.64, 0.6]) * (0.94 + 0.08 * noise(s, s, 2.0, 160))[..., None]
    rng = np.random.default_rng(161)
    img = Image.new("RGB", (s * 2, s * 2), (0, 0, 0))
    d = ImageDraw.Draw(img)
    chips = [(200, 196, 186), (120, 112, 100), (70, 68, 66), (170, 140, 110), (230, 228, 220)]
    for _ in range(800):
        x, y = rng.uniform(0, s * 2, 2)
        r = rng.uniform(1.2, 4.5)
        pts = [(x + np.cos(a) * r * rng.uniform(0.6, 1.2), y + np.sin(a) * r * rng.uniform(0.6, 1.2))
               for a in np.linspace(0, 2 * np.pi, 6, endpoint=False)]
        c = chips[rng.integers(len(chips))]
        for ox in (-s * 2, 0, s * 2):
            for oy in (-s * 2, 0, s * 2):
                d.polygon([(px + ox, py + oy) for px, py in pts], fill=c)
    chip = np.asarray(img.resize((s, s), Image.LANCZOS), np.float32) / 255.0
    has = chip.sum(-1) > 0.05
    rgb = np.where(has[..., None], chip * 0.5 + rgb * 0.5, rgb)
    strip = (np.minimum(xx % 128, 127 - xx % 128) < 1.2) | (np.minimum(yy % 128, 127 - yy % 128) < 1.2)
    rgb[strip] = col([0.62, 0.5, 0.28])
    # Polished: soft broad reflection
    rgb *= (0.95 + 0.1 * noise(s, s, 3.0, 162))[..., None]
    save("floor_terrazzo.png", rgb)


def vinyl_floor():
    """LCZ vinyl: large off-white/grey sheet tiles, alternating, with scuffs."""
    s, cell = 256, 64
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    chk = ((xx // cell + yy // cell) % 2).astype(np.float32)
    rgb = np.where(chk[..., None] > 0.5, col([0.74, 0.75, 0.74]), col([0.62, 0.63, 0.63]))
    rgb = rgb * (0.95 + 0.07 * noise(s, s, 2.2, 170))[..., None]
    fleck = np.random.default_rng(171).random((s, s))
    rgb *= (0.97 + 0.05 * fleck)[..., None]
    d = np.minimum(np.minimum(xx % cell, cell - 1 - xx % cell), np.minimum(yy % cell, cell - 1 - yy % cell))
    rgb *= (1 - 0.15 * (d < 0.8))[..., None]
    rgb *= (1 - 0.35 * scratches(s, s, 60, 172, (8, 40), 1, alpha=0.5))[..., None]
    scuff = smoothstep(0.7, 0.9, noise(s, s, 2.0, 173))
    rgb *= (1 - 0.12 * scuff)[..., None]
    save("floor_vinyl.png", rgb)


def hazard_floor():
    """HCZ floor: dark worn concrete with oil stains, cracks and a drain grate per 2x2."""
    s = 256
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    h = 0.5 * noise(s, s, 2.3, 180)
    rgb = col([0.3, 0.3, 0.29]) * (0.8 + 0.35 * noise(s, s, 2.0, 181))[..., None]
    oil = smoothstep(0.66, 0.82, noise(s, s, 2.2, 182))
    rgb *= (1 - 0.45 * oil)[..., None]
    rust = smoothstep(0.75, 0.9, noise(s, s, 1.8, 183))
    rgb = rgb * (1 - 0.3 * rust[..., None]) + col([0.25, 0.12, 0.05]) * (0.3 * rust)[..., None]
    ridge = 1 - np.abs(2 * noise(s, s, 1.9, 184) - 1)
    crack = smoothstep(0.975, 0.995, ridge)
    rgb *= (1 - 0.6 * crack)[..., None]
    h -= crack * 0.3
    # Saw-cut expansion joints per game tile
    joint = (np.minimum(xx % 128, 127 - xx % 128) < 1.0) | (np.minimum(yy % 128, 127 - yy % 128) < 1.0)
    rgb[joint] *= 0.5
    # Drain grate centred in one tile of the 2x2
    gx, gy = np.abs(xx - 64), np.abs(yy - 64)
    grate = (gx < 14) & (gy < 14)
    slots = grate & ((xx % 4) < 2) & (gx < 12) & (gy < 12)
    rgb[grate] = col([0.2, 0.2, 0.2])
    rgb[slots] = col([0.03, 0.03, 0.03])
    rgb *= shade(h, 2.5)[..., None]
    save("floor_hazard.png", rgb)


def door_metal():
    """Neutral worn gunmetal used for door leaves (tinted in game)."""
    w, h = 128, 128
    a = 0.85 + 0.25 * noise(h, w, 2.2, 80)
    a *= 0.95 + 0.1 * noise(h, w, 1.2, 81, ax=1.0, ay=6.0)
    rgb = col([0.5, 0.5, 0.5]) * a[..., None]
    rgb += col([0.25, 0.25, 0.26]) * scratches(h, w, 90, 82, (4, 30), 1, alpha=0.6)[..., None]
    grime = smoothstep(0.6, 0.85, noise(h, w, 2.0, 83))
    rgb *= (1 - 0.35 * grime)[..., None]
    save("door_metal.png", rgb)


# ---------------------------------------------------------------- doors (front views)

DOOR_W, DOOR_H = 256, 256   # one tile wide, full wall height


def _rect(x0, y0, x1, y1, soft=0.8):
    """Soft rectangle mask plus distance-to-edge (px) inside it."""
    yy, xx = np.mgrid[0:DOOR_H, 0:DOOR_W].astype(np.float32)
    d = np.minimum(np.minimum(xx - x0, x1 - xx), np.minimum(yy - y0, y1 - yy))
    return smoothstep(-soft, soft, d), d


def _segment(p0, p1, width):
    yy, xx = np.mgrid[0:DOOR_H, 0:DOOR_W].astype(np.float32)
    p0, p1 = np.array(p0, np.float32), np.array(p1, np.float32)
    d = p1 - p0
    t = np.clip(((xx - p0[0]) * d[0] + (yy - p0[1]) * d[1]) / (d @ d), 0, 1)
    dist = np.hypot(xx - (p0[0] + t * d[0]), yy - (p0[1] + t * d[1]))
    return smoothstep(width / 2 + 0.7, width / 2 - 0.7, dist)


def _paint(alb, h, mask, colour, height=None):
    m = mask[..., None]
    alb[:] = alb * (1 - m) + np.asarray(colour, np.float32) * m if np.ndim(colour) == 1 else alb * (1 - m) + colour * m
    if height is not None:
        h[:] = h * (1 - mask) + height * mask


def door_front(kind):
    """Plain industrial sliding doors, front view: flat dark metal in a simple frame."""
    W, H = DOOR_W, DOOR_H
    seed = {"standard": 100, "security": 200, "gate": 300}[kind]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    grain = noise(H, W, 2.4, seed)
    fine = noise(H, W, 0.9, seed + 1)
    alb = np.zeros((H, W, 3), np.float32)
    h = np.zeros((H, W), np.float32)

    frame_w = {"standard": 12, "security": 18, "gate": 20}[kind]
    # Frame: dark metal, gently bevelled
    frame_m, fd = _rect(0, -10, W, H + 10)
    _paint(alb, h, frame_m, col([0.16, 0.16, 0.165]) * (0.85 + 0.25 * grain)[..., None], 0.7 + 0.3 * smoothstep(0, 5, fd))
    # Narrow shadow gap, then the door slab
    gap_m, _ = _rect(frame_w, frame_w, W - frame_w, H + 10)
    _paint(alb, h, gap_m, col([0.03, 0.03, 0.03]), 0.0)
    lx0, lx1, ly0 = frame_w + 2, W - frame_w - 2, frame_w + 2
    leaf_m, ld = _rect(lx0, ly0, lx1, H + 10)
    tone = {"standard": 0.2, "security": 0.18, "gate": 0.13}[kind]
    slab = col([tone, tone, tone * 1.03]) * (0.86 + 0.22 * grain + 0.06 * (fine - 0.5))[..., None]
    _paint(alb, h, leaf_m, slab, 0.45)

    if kind in ("standard", "security"):
        # Thin vertical strips along both edges of the slab
        for sx in (lx0 + 3, lx1 - 8):
            strip, _ = _rect(sx, ly0 + 2, sx + 5, H)
            _paint(alb, h, strip, col([0.15, 0.15, 0.155]) * (0.9 + 0.2 * grain)[..., None], 0.55)
        if kind == "security":
            # Heavier look: a second inner frame line
            inner, idd = _rect(frame_w - 8, frame_w - 8, W - frame_w + 8, H + 10)
            ring = inner * (1 - smoothstep(0.5, 2.0, idd))
            _paint(alb, h, ring, col([0.08, 0.08, 0.085]), 0.65)
    else:
        # Heavy gate: red band under the header, double leaves, angled red trim
        hb, _ = _rect(frame_w - 4, frame_w - 12, W - frame_w + 4, frame_w - 5)
        _paint(alb, h, hb, col([0.4, 0.07, 0.06]) * (0.8 + 0.3 * fine)[..., None], 0.85)
        seam, _ = _rect(W / 2 - 3, ly0, W / 2 + 3, H + 10)
        _paint(alb, h, seam, col([0.01, 0.01, 0.01]), 0.05)
        mid = (ly0 + H) / 2
        red = col([0.36, 0.07, 0.06]) * (0.8 + 0.3 * fine)[..., None]
        for side in (-1, 1):
            outer = lx0 + 14 if side < 0 else lx1 - 14
            inner = W / 2 - 12 if side < 0 else W / 2 + 12
            m = np.maximum(_segment((outer, ly0 + 14), (inner, mid), 6),
                           _segment((inner, mid), (outer, H - 10), 6))
            _paint(alb, h, m, red, 0.55)

    # Light wear only: faint scratches, grime near the floor, darker under the header
    alb += col([0.08, 0.08, 0.085]) * (scratches(H, W, 40, seed + 3, (4, 24), 1, alpha=0.5) * leaf_m)[..., None]
    alb *= (1 - 0.3 * smoothstep(H * 0.7, H, yy) * smoothstep(0.45, 0.75, noise(H, W, 1.6, seed + 4)))[..., None]
    alb *= (1 - 0.25 * smoothstep(frame_w + 16, 0, yy))[..., None]
    rgb = alb * shade(h, 3.5, wrap=False)[..., None]
    rgb *= (1 - 0.3 * smoothstep(H * 0.9, H, yy))[..., None]
    save("door_%s.png" % kind, rgb)


def gate_front():
    """Large containment gate, 3 tiles wide and 1.7 tiles tall (towers above the wall top).
    Heavy surround, header beam with a red band, dark double leaves with angled red trim."""
    W, H = 600, 340
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    def rect(x0, y0, x1, y1, soft=0.8):
        d = np.minimum(np.minimum(xx - x0, x1 - xx), np.minimum(yy - y0, y1 - yy))
        return smoothstep(-soft, soft, d), d

    def seg(p0, p1, width):
        p0, p1 = np.array(p0, np.float32), np.array(p1, np.float32)
        d = p1 - p0
        t = np.clip(((xx - p0[0]) * d[0] + (yy - p0[1]) * d[1]) / (d @ d), 0, 1)
        dist = np.hypot(xx - (p0[0] + t * d[0]), yy - (p0[1] + t * d[1]))
        return smoothstep(width / 2 + 0.8, width / 2 - 0.8, dist)

    def paint(mask, colour, height):
        alb[:] = alb * (1 - mask[..., None]) + colour * mask[..., None]
        h[:] = h * (1 - mask) + height * mask

    grain = noise(H, W, 2.4, 500)
    fine = noise(H, W, 0.9, 501)
    alb = np.zeros((H, W, 3), np.float32)
    h = np.zeros((H, W), np.float32)

    # Surround: heavy grey-brown metal
    m, d = rect(0, 0, W, H + 20)
    paint(m, col([0.2, 0.195, 0.19]) * (0.8 + 0.3 * grain)[..., None], 0.7 + 0.3 * smoothstep(0, 6, d))
    # Header beam across the top
    hb, hd = rect(4, 6, W - 4, 60)
    paint(hb, col([0.26, 0.255, 0.25]) * (0.8 + 0.3 * grain)[..., None], 1.0 + 0.2 * smoothstep(0, 4, hd))
    # Pillars with grooves
    for px in (10, W - 56):
        pm, pd = rect(px, 60, px + 46, H + 20)
        paint(pm, col([0.18, 0.175, 0.17]) * (0.8 + 0.3 * grain)[..., None], 0.85 + 0.15 * smoothstep(0, 4, pd))
        for gx in (px + 12, px + 30):
            g, _ = rect(gx, 66, gx + 3, H + 20)
            paint(g * pm, col([0.06, 0.06, 0.06]), 0.6)
    # Opening and recessed red band below the header
    op, _ = rect(56, 60, W - 56, H + 20)
    paint(op, col([0.03, 0.03, 0.03]), 0.0)
    rb, _ = rect(56, 64, W - 56, 84)
    paint(rb, col([0.42, 0.07, 0.06]) * (0.75 + 0.35 * fine)[..., None], 0.3)
    # Double leaves
    lx0, lx1, ly0 = 68, W - 68, 90
    for x0, x1 in ((lx0, W / 2 - 3), (W / 2 + 3, lx1)):
        lm, ld = rect(x0, ly0, x1, H + 20)
        paint(lm, col([0.12, 0.12, 0.125]) * (0.8 + 0.3 * grain)[..., None], 0.5 + 0.1 * smoothstep(0, 4, ld))
        # Inset panel outline
        pm, pd = rect(x0 + 10, ly0 + 10, x1 - 10, H - 14)
        paint(pm * (1 - smoothstep(1.0, 2.5, pd)), col([0.06, 0.06, 0.065]), 0.4)
    # Angled red trim pointing at the seam
    mid = (ly0 + H) / 2
    red = col([0.4, 0.07, 0.06]) * (0.75 + 0.35 * fine)[..., None]
    for side in (-1, 1):
        outer = lx0 + 22 if side < 0 else lx1 - 22
        inner = W / 2 - 18 if side < 0 else W / 2 + 18
        tm = np.maximum(seg((outer, ly0 + 26), (inner, mid), 12), seg((inner, mid), (outer, H - 22), 12))
        paint(tm, red, 0.62)
    # Threshold
    th, _ = rect(56, H - 12, W - 56, H + 20)
    paint(th, col([0.3, 0.3, 0.3]) * (0.8 + 0.3 * noise(H, W, 1.0, 502, ax=10))[..., None], 0.55)

    alb += col([0.07, 0.07, 0.07]) * scratches(H, W, 80, 503, (5, 35), 1, alpha=0.5)[..., None]
    alb *= (1 - 0.3 * smoothstep(H * 0.7, H, yy) * smoothstep(0.45, 0.75, noise(H, W, 1.6, 504)))[..., None]
    rgb = alb * shade(h, 3.5, wrap=False)[..., None]
    rgb *= (1 - 0.3 * smoothstep(H * 0.92, H, yy))[..., None]
    save("door_gate.png", rgb)


def keycard_reader():
    """Wall-mounted keycard reader: card slot, status LEDs, small screen."""
    w, h = 48, 72
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    height = smoothstep(0, 4, d)
    alb = np.zeros((h, w, 3), np.float32) + col([0.16, 0.16, 0.165]) * (0.85 + 0.3 * noise(h, w, 2.0, 410))[..., None]
    scr = (xx > 9) & (xx < 39) & (yy > 8) & (yy < 24)
    alb[scr] = [0.18, 0.24, 0.2]
    height[scr] = 0.6
    # Card slot: a dark horizontal slit with a metal rim
    rim = (xx > 7) & (xx < 41) & (yy > 32) & (yy < 42)
    slot = (xx > 10) & (xx < 38) & (yy > 35) & (yy < 39)
    alb[rim] = [0.35, 0.35, 0.36]
    height[rim] = 0.9
    alb[slot] = [0.02, 0.02, 0.02]
    height[slot] = 0.2
    # Status LEDs: red and green
    for cx, colour in ((17, [0.8, 0.12, 0.1]), (31, [0.15, 0.6, 0.25])):
        r = np.hypot(xx - cx, yy - 54)
        led = r < 3.5
        alb[led] = colour
        height = np.where(led, 0.9 + np.sqrt(np.clip(1 - (r / 3.5) ** 2, 0, 1)) * 0.4, height)
    # Yellow clearance label
    lab = (xx > 12) & (xx < 36) & (yy > 62) & (yy < 66)
    alb[lab] = [0.65, 0.5, 0.1]
    rgb = alb * shade(height, 3.0, wrap=False)[..., None]
    img = Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
    img.putalpha(Image.fromarray(np.where(d >= 0, 255, 0).astype(np.uint8)))
    img.save(os.path.join(OUT, "door_reader.png"))
    print("wrote door_reader.png", w, "x", h)


def lift_platform():
    """2x2-tile freight lift seen from above: heavy frame, hazard band, steel grating,
    guide rails on two sides."""
    s = 256
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    d = np.minimum(np.minimum(xx, s - 1 - xx), np.minimum(yy, s - 1 - yy))
    grain = noise(s, s, 2.3, 600)
    h = np.zeros((s, s), np.float32)
    alb = np.zeros((s, s, 3), np.float32)
    # Frame
    frame = d < 14
    alb[frame] = (col([0.2, 0.205, 0.21]) * (0.85 + 0.25 * grain)[..., None])[frame]
    h[frame] = (0.8 + 0.2 * smoothstep(0, 4, d))[frame]
    # Hazard band
    band = (d >= 14) & (d < 26)
    stripe = (((xx + yy) // 12) % 2) == 0
    hz = np.where(stripe[..., None], col([0.75, 0.57, 0.1]), col([0.06, 0.06, 0.06])) * (0.8 + 0.3 * grain)[..., None]
    alb[band] = hz[band]
    h[band] = 0.55
    # Shaft gap, then grating
    gap = (d >= 26) & (d < 30)
    alb[gap] = 0.02
    h[gap] = 0.0
    inner = d >= 30
    bars = (np.abs(((xx - 30) % 10) - 5) < 2.2) | (np.abs(((yy - 30) % 30) - 15) < 2.0)
    grate = np.where(bars[..., None], col([0.38, 0.39, 0.41]), col([0.04, 0.04, 0.045]))
    grate *= (0.8 + 0.3 * grain)[..., None]
    alb[inner] = grate[inner]
    h[inner] = np.where(bars, 0.5, 0.05)[inner]
    # Guide rails left and right
    for rx in (34, s - 44):
        rail = inner & (xx >= rx) & (xx < rx + 10)
        alb[rail] = (col([0.46, 0.47, 0.49]) * (0.85 + 0.2 * noise(s, s, 1.0, 601, ax=1, ay=10))[..., None])[rail]
        h[rail] = 0.85
    rgb = alb * shade(h, 3.0, wrap=False)[..., None]
    rgb += col([0.08, 0.08, 0.08]) * (scratches(s, s, 60, 602, (5, 30), 1, alpha=0.5) * (bars | ~inner))[..., None]
    save("lift_platform.png", rgb)


def freight_platform():
    """3x3-tile freight lift: heavy frame, wide hazard band, thick deck plates, corner posts."""
    s = 384
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    d = np.minimum(np.minimum(xx, s - 1 - xx), np.minimum(yy, s - 1 - yy))
    grain = noise(s, s, 2.3, 620)
    h = np.zeros((s, s), np.float32)
    alb = np.zeros((s, s, 3), np.float32)
    frame = d < 18
    alb[frame] = (col([0.19, 0.19, 0.2]) * (0.85 + 0.25 * grain)[..., None])[frame]
    h[frame] = (0.8 + 0.2 * smoothstep(0, 5, d))[frame]
    band = (d >= 18) & (d < 40)
    stripe = (((xx + yy) // 18) % 2) == 0
    hz = np.where(stripe[..., None], col([0.78, 0.6, 0.1]), col([0.06, 0.06, 0.06])) * (0.8 + 0.3 * grain)[..., None]
    alb[band] = hz[band]
    h[band] = 0.55
    gap = (d >= 40) & (d < 45)
    alb[gap] = 0.02
    deck = d >= 45
    # Deck: wide plates with diamond tread
    c = 18.0
    u, v = (xx % c) - c / 2, (yy % c) - c / 2
    flip = (((xx // c) + (yy // c)) % 2) == 1
    ru = np.where(flip, (u + v), (u - v)) * 0.7071
    rv = np.where(flip, (u - v), (u + v)) * 0.7071
    bump = np.sqrt(np.clip(1 - (ru / 7) ** 2 - (rv / 1.8) ** 2, 0, 1))
    plate = ((xx - 45) % 98 < 3) | ((yy - 45) % 98 < 3)
    deck_h = np.where(plate, 0.0, 0.4 + bump * 0.5)
    alb[deck] = (col([0.4, 0.42, 0.45]) * (0.82 + 0.25 * grain)[..., None])[deck]
    alb[deck & plate] = 0.08
    h[deck] = deck_h[deck]
    # Corner guide posts
    for cx in (60, s - 60):
        for cy in (60, s - 60):
            r = np.hypot(xx - cx, yy - cy)
            post = r < 11
            alb[post] = [0.32, 0.33, 0.35]
            h[post] = (1.2 + np.sqrt(np.clip(1 - (r / 11) ** 2, 0, 1)))[post]
    rgb = alb * shade(h, 3.0, wrap=False)[..., None]
    rgb += col([0.08, 0.08, 0.08]) * scratches(s, s, 120, 621, (6, 40), 1, alpha=0.5)[..., None]
    save("lift_freight.png", rgb)


# Generator layout (pixels in the 256x256 texture). The game draws the spinning fan, the
# exhaust rain flap and smoke at these spots, so keep scripts/world_view.gd in sync.
GEN_FAN = (70, 128, 44)        # centre x, centre y, radius
GEN_EXHAUST = (204, 52, 11)    # centre x, centre y, bore radius


def _hv_sign(size):
    """ISO-style high-voltage warning sign: yellow triangle, black border, zig-zag arrow bolt.
    Returns an RGBA PIL image `size` px wide, drawn at 4x and downsampled."""
    k = 4
    W = size * k
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    h = W * 0.866
    top, bl, br = (W / 2, W * 0.04), (W * 0.02, W * 0.04 + h), (W * 0.98, W * 0.04 + h)
    d.polygon([top, bl, br], fill=(20, 20, 20, 255))
    # Rounded corners: trace the outline with a thick round-jointed line
    d.line([top, bl, br, top], fill=(20, 20, 20, 255), width=int(W * 0.05), joint="curve")
    inset = W * 0.11
    cx, cy = W / 2, W * 0.04 + h * 0.62
    tri = [(cx + (px - cx) * 0.74, cy + (py - cy) * 0.74) for (px, py) in (top, bl, br)]
    d.polygon(tri, fill=(232, 182, 28, 255))
    # Zig-zag bolt ending in an arrowhead
    def p(x, y):
        return (W * x, W * y)
    bw = int(W * 0.065)
    d.line([p(0.58, 0.34), p(0.44, 0.58), p(0.57, 0.58), p(0.45, 0.80)], fill=(20, 20, 20, 255), width=bw,
           joint="curve")
    d.polygon([p(0.37, 0.90), p(0.38, 0.74), p(0.52, 0.80)], fill=(20, 20, 20, 255))
    return img.resize((size, size), Image.LANCZOS)


def generator_top():
    """2x2-tile diesel generator seen from above, light from the top-left.

    Drawn at 4x resolution and downsampled. Steel base skid, weathered olive housing with
    rust streaks, roof access panels, a recessed radiator with louvred fins around a round
    fan opening (the fan is animated in game), a muffler drum, a flanged exhaust stack
    (its rain flap and the smoke are animated in game), a control panel, a high-voltage
    sign and a cable gland."""
    F = 4
    S = 256 * F
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / F      # work in 256-space coordinates
    grain = noise(S, S, 2.4, 650)
    fine = noise(S, S, 0.8, 651)
    h = np.zeros((S, S), np.float32)
    alb = np.zeros((S, S, 3), np.float32)
    alpha = np.zeros((S, S), np.float32)
    aa = 1.0 / F    # one output pixel, for anti-aliased edges

    def rrect(x0, y0, x1, y1, r):
        cx = np.clip(xx, x0 + r, x1 - r)
        cy = np.clip(yy, y0 + r, y1 - r)
        d = r - np.hypot(xx - cx, yy - cy)
        return smoothstep(-aa, aa, d), d

    def disc(cx, cy, r):
        d = r - np.hypot(xx - cx, yy - cy)
        return smoothstep(-aa, aa, d), d

    def put(m, colour, height=None):
        alb[:] = alb * (1 - m[..., None]) + np.asarray(colour, np.float32) * m[..., None]
        if height is not None:
            h[:] = h * (1 - m) + height * m

    # --- Base skid
    skid, sd = rrect(4, 8, 252, 252, 6)
    put(skid, col([0.16, 0.16, 0.17]) * (0.85 + 0.25 * grain)[..., None], 0.25 + 0.1 * smoothstep(0, 3, sd))
    alpha = np.maximum(alpha, skid)
    for fx, fy in ((14, 16), (242, 16), (14, 244), (242, 244)):
        m, d = disc(fx, fy, 5)
        put(m, col([0.3, 0.3, 0.31]), 0.45 + 0.2 * np.sqrt(np.clip(d / 5, 0, 1)))

    # --- Housing
    body, bd = rrect(12, 18, 242, 242, 12)
    olive = col([0.28, 0.31, 0.24]) * (0.82 + 0.22 * grain + 0.06 * (fine - 0.5))[..., None]
    put(body, olive, 0.75 + 0.25 * smoothstep(0, 7, bd))
    # Roof access panels
    for x0, x1 in ((120, 182), (186, 236)):
        pm, pd = rrect(x0, 82, x1, 144, 4)
        seam = pm * (1 - smoothstep(1.2, 2.0, pd))
        put(seam, col([0.07, 0.08, 0.06]), 0.6)
        for rx in (x0 + 6, x1 - 6):
            for ry in (88, 138):
                m, d = disc(rx, ry, 2.4)
                put(m, col([0.42, 0.43, 0.38]), 1.05 + 0.12 * np.sqrt(np.clip(d / 2.4, 0, 1)))
    for k in range(7):
        vy = 152 + k * 6
        vm, _ = rrect(122, vy, 144, vy + 3, 1.2)
        put(vm, col([0.04, 0.04, 0.04]), 0.55)

    # --- Radiator bay and fan opening
    fx, fy, fr = GEN_FAN
    bay, _ = rrect(22, 30, 116, 226, 6)
    louvre = smoothstep(3.2, 3.8, (yy - 30) % 7)
    put(bay, col([0.12, 0.13, 0.12]) * (1 - louvre[..., None]) + col([0.27, 0.29, 0.25]) * louvre[..., None],
        0.38 + 0.08 * louvre)
    rfan = np.hypot(xx - fx, yy - fy)
    ring = smoothstep(fr - aa, fr + aa, rfan) * (1 - smoothstep(fr + 6 - aa, fr + 6 + aa, rfan))
    put(ring, col([0.22, 0.23, 0.22]), 0.62 + 0.1 * np.cos(np.clip((rfan - fr) / 6, 0, 1) * np.pi))
    cav, _ = disc(fx, fy, fr)
    put(cav, col([0.03, 0.03, 0.035]), 0.05)
    hub, _ = disc(fx, fy, 9)
    put(hub, col([0.25, 0.25, 0.26]), 0.3)

    # --- Muffler drum with straps
    mx0, mx1, my0, my1 = 124, 222, 30, 72
    drum, _ = rrect(mx0, my0, mx1, my1, 18)
    t = np.clip((yy - my0) / (my1 - my0), 0, 1)
    drum_h = 0.9 + 0.5 * np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1))
    put(drum, col([0.37, 0.36, 0.34]) * (0.8 + 0.3 * noise(S, S, 1.0, 652, ax=8))[..., None], drum_h)
    for sx in (mx0 + 22, mx1 - 40):
        strap = drum * (1 - smoothstep(2.5, 3.2, np.abs(xx - sx)))
        put(strap, col([0.15, 0.15, 0.16]), drum_h + 0.05)
    heat = drum * smoothstep(0.3, 0.9, noise(S, S, 2.0, 653))
    alb[:] = alb * (1 - 0.3 * heat[..., None]) + col([0.28, 0.16, 0.08]) * (0.3 * heat)[..., None]

    # --- Exhaust stack: square flange with bolts, round pipe, dark sooty bore
    ex, ey, er = GEN_EXHAUST
    rex = np.hypot(xx - ex, yy - ey)
    soot = smoothstep(er + 30, er + 2, rex) * (0.55 + 0.45 * noise(S, S, 1.6, 654))
    alb[:] *= (1 - 0.6 * soot)[..., None]
    fl, fd = rrect(ex - 19, ey - 19, ex + 19, ey + 19, 4)
    put(fl, col([0.2, 0.2, 0.21]) * (0.8 + 0.3 * grain)[..., None], 1.5 + 0.15 * smoothstep(0, 3, fd))
    for bx, by in ((-14, -14), (14, -14), (-14, 14), (14, 14)):
        m, d = disc(ex + bx, ey + by, 2.6)
        put(m, col([0.45, 0.45, 0.46]), 1.75 + 0.1 * np.sqrt(np.clip(d / 2.6, 0, 1)))
    outer_r = er + 6
    wall = smoothstep(er - aa, er + aa, rex) * (1 - smoothstep(outer_r - aa, outer_r + aa, rex))
    # Cylindrical metal: lit on the top-left of the rim, heat-blued near the lip
    nx = (xx - ex) / np.maximum(rex, 1e-3)
    ny = (yy - ey) / np.maximum(rex, 1e-3)
    lit = np.clip(-(nx * 0.6 + ny * 0.8), -1, 1)
    metal = col([0.5, 0.49, 0.47]) * (0.55 + 0.45 * lit)[..., None]
    lip = smoothstep(er + 2.5, er, rex)
    metal = metal * (1 - lip[..., None] * 0.5) + col([0.32, 0.26, 0.4]) * (lip * 0.5)[..., None]
    put(wall, metal, 2.2)
    bore = smoothstep(er + aa, er - aa, rex)
    depth = np.clip(rex / er, 0, 1)
    put(bore, col([0.015, 0.012, 0.01]) + col([0.08, 0.06, 0.05]) * (depth ** 3)[..., None], 0.6)

    # --- Control panel
    cp, cpd = rrect(150, 152, 232, 230, 4)
    put(cp, col([0.1, 0.1, 0.11]) * (0.9 + 0.2 * grain)[..., None], 0.95 + 0.08 * smoothstep(0, 3, cpd))
    for gx, ang in ((166, -0.6), (192, 0.4), (218, 1.1)):
        m, _ = disc(gx, 172, 10)
        put(m, col([0.2, 0.2, 0.21]), 1.0)
        m, _ = disc(gx, 172, 8)
        put(m, col([0.8, 0.78, 0.72]), 0.96)
        dx, dy = np.sin(ang), -np.cos(ang)
        along = (xx - gx) * dx + (yy - 172) * dy
        across = np.abs((xx - gx) * dy - (yy - 172) * dx)
        needle = smoothstep(0.9, 0.5, across) * (along > -1) * (along < 7)
        put(needle, col([0.72, 0.1, 0.08]))
    scr, _ = rrect(158, 188, 206, 204, 2)
    put(scr, col([0.14, 0.24, 0.18]) + col([0.06, 0.12, 0.08]) * (((yy - 188) % 4) < 1)[..., None], 0.9)
    for k, colour in enumerate(([0.2, 0.75, 0.3], [0.85, 0.6, 0.1], [0.8, 0.12, 0.1])):
        m, _ = disc(216, 190 + k * 6, 2.6)
        put(m, col(colour), 1.05)
    hz = cp * (yy > 218) * (yy < 226)
    stripe = smoothstep(2.6, 3.4, (xx + yy) % 6) * (1 - smoothstep(5.4, 6.0, (xx + yy) % 6))
    put(hz, col([0.82, 0.62, 0.1]) * (1 - stripe[..., None]) + col([0.05, 0.05, 0.05]) * stripe[..., None])

    # --- Fuel cap and cable gland
    m, d = disc(130, 214, 7)
    put(m, col([0.5, 0.11, 0.08]), 1.0 + 0.15 * np.sqrt(np.clip(d / 7, 0, 1)))
    for k, cy in enumerate((116, 124, 132)):
        cab = (xx > 234) * smoothstep(3.4, 2.8, np.abs(yy - cy))
        put(cab, col([0.04, 0.04, 0.045]) if k != 1 else col([0.45, 0.08, 0.06]),
            0.5 + 0.3 * np.sqrt(np.clip(1 - ((yy - cy) / 3.2) ** 2, 0, 1)))
        alpha = np.maximum(alpha, cab)
    gland, _ = rrect(230, 108, 242, 140, 3)
    put(gland, col([0.25, 0.25, 0.26]), 0.85)

    # --- Weathering: rust streaks running from rivets and edges, scratches, oil, grime
    streak = noise(S, S, 1.6, 657, ax=1.0, ay=14.0)
    rust_src = np.zeros((S, S), np.float32)
    for x0, x1 in ((120, 182), (186, 236)):
        for rx in (x0 + 6, x1 - 6):
            rust_src = np.maximum(rust_src, smoothstep(14, 0, np.abs(xx - rx) * 4 + np.maximum(0, -(yy - 88)) * 4)
                                  * smoothstep(40, 0, yy - 88) * (yy > 88))
    rust_src = np.maximum(rust_src, smoothstep(22, 18, yy) * body)
    rust = np.clip(rust_src * smoothstep(0.35, 0.7, streak) * 1.4
                   + smoothstep(0.7, 0.9, noise(S, S, 2.0, 658)) * 0.8
                   + smoothstep(0.62, 0.8, streak) * smoothstep(30, 60, yy) * 0.45, 0, 1) * body
    rust_col = col([0.38, 0.17, 0.06]) * (0.7 + 0.5 * noise(S, S, 0.9, 660))[..., None]
    alb[:] = alb * (1 - 0.7 * rust[..., None]) + rust_col * (0.7 * rust)[..., None]
    # Dark grime collecting along panel seams and edges
    edge_grime = smoothstep(10, 0, bd) * body * (0.6 + 0.4 * noise(S, S, 1.4, 661))
    alb[:] *= (1 - 0.35 * edge_grime)[..., None]
    alb += col([0.1, 0.1, 0.09]) * (scratches(S, S, 120, 655, (4 * F, 26 * F), 2, alpha=0.5) * body)[..., None]
    oil = smoothstep(0.68, 0.85, noise(S, S, 2.2, 656)) * body
    alb[:] *= (1 - 0.35 * oil)[..., None]
    alb[:] *= (1 - 0.25 * smoothstep(150, 240, yy) * body)[..., None]

    # --- Lighting with ambient occlusion
    blurred = np.asarray(Image.fromarray((np.clip(h, 0, 2) * 120).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(5 * F)), dtype=np.float32) / 120.0
    ao = np.clip(1.0 - (blurred - h) * 1.2, 0.45, 1.0)
    rgb = alb * shade(h * F, 4.0, wrap=False)[..., None] * ao[..., None]

    # --- High-voltage sign on the left roof panel
    sign = np.asarray(_hv_sign(38 * F), dtype=np.float32) / 255.0
    sx0, sy0 = int(132 * F), int(92 * F)
    region = rgb[sy0:sy0 + sign.shape[0], sx0:sx0 + sign.shape[1]]
    sa = sign[..., 3:4]
    worn = (0.85 + 0.15 * noise(sign.shape[0], sign.shape[1], 1.0, 659))[..., None]
    region[:] = region * (1 - sa) + sign[..., :3] * worn * 0.92 * sa

    # --- Soft drop shadow, then downsample to 256x256
    sh = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4 * F)),
                    dtype=np.float32) / 255.0
    sh = np.roll(np.roll(sh, 5 * F, 0), 4 * F, 1)
    a = np.maximum(alpha, sh * 0.55)
    rgb = rgb * alpha[..., None]
    big = Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
    big.putalpha(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)))
    big.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT, "generator.png"))
    print("wrote generator.png 256 x 256")


MEGA_FANS = [(92, 262, 46), (206, 262, 46)]
MEGA_EXHAUSTS = [(330, 62, 14), (330, 122, 14)]


def mega_generator_top():
    """3x3-tile gas turbine plant seen from above (the Mega Generator).

    Steel skid with a hazard-striped edge, slate-blue housing, a long ribbed turbine
    casing with an intake bell, two radiator bays with round fan openings (fans are
    animated in game), two exhaust stacks (animated smoke), a control cabinet with a
    screen and lamps, a high-voltage sign. 384 x 384 (128 px per tile)."""
    F = 3
    N = 384
    S = N * F
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / F
    grain = noise(S, S, 2.4, 950)
    fine = noise(S, S, 0.8, 951)
    h = np.zeros((S, S), np.float32)
    alb = np.zeros((S, S, 3), np.float32)
    alpha = np.zeros((S, S), np.float32)
    aa = 1.0 / F

    def rrect(x0, y0, x1, y1, r):
        cx = np.clip(xx, x0 + r, x1 - r)
        cy = np.clip(yy, y0 + r, y1 - r)
        d = r - np.hypot(xx - cx, yy - cy)
        return smoothstep(-aa, aa, d), d

    def disc(cx, cy, r):
        d = r - np.hypot(xx - cx, yy - cy)
        return smoothstep(-aa, aa, d), d

    def put(m, colour, height=None):
        alb[:] = alb * (1 - m[..., None]) + np.asarray(colour, np.float32) * m[..., None]
        if height is not None:
            h[:] = h * (1 - m) + height * m

    # Skid with a hazard-striped rim
    skid, sd = rrect(4, 8, 380, 380, 8)
    stripe = smoothstep(4.6, 5.4, (xx + yy) % 10) * (1 - smoothstep(9.4, 10.0, (xx + yy) % 10))
    haz = col([0.85, 0.66, 0.12]) * (1 - stripe[..., None]) + col([0.06, 0.06, 0.06]) * stripe[..., None]
    put(skid, haz * (0.85 + 0.2 * grain)[..., None], 0.25 + 0.1 * smoothstep(0, 3, sd))
    alpha = np.maximum(alpha, skid)
    for fx, fy in ((16, 20), (368, 20), (16, 368), (368, 368)):
        m, d = disc(fx, fy, 6)
        put(m, col([0.3, 0.3, 0.31]), 0.45 + 0.2 * np.sqrt(np.clip(d / 6, 0, 1)))
    # Housing
    body, bd = rrect(18, 26, 366, 362, 14)
    slate = col([0.21, 0.26, 0.31]) * (0.82 + 0.22 * grain + 0.06 * (fine - 0.5))[..., None]
    put(body, slate, 0.75 + 0.25 * smoothstep(0, 8, bd))
    # Turbine casing: a long cylinder with rib bands and an intake bell
    t0, t1, ty0, ty1 = 56, 300, 48, 140
    cas, _ = rrect(t0, ty0, t1, ty1, 40)
    v = np.clip((yy - ty0) / (ty1 - ty0), 0, 1)
    cyl = np.sqrt(np.clip(1 - (2 * v - 1) ** 2, 0, 1))
    metal = col([0.56, 0.58, 0.6]) * (0.75 + 0.3 * noise(S, S, 1.0, 952, ax=10))[..., None]
    put(cas, metal, 1.0 + 0.7 * cyl)
    for rx in range(70, 290, 26):
        rib = cas * (1 - smoothstep(2.2, 3.2, np.abs(xx - rx)))
        put(rib, col([0.34, 0.35, 0.37]), 1.05 + 0.72 * cyl)
    bell, bdl = disc(64, 94, 44)
    put(bell, col([0.42, 0.44, 0.46]), 1.2 + 0.4 * np.sqrt(np.clip(bdl / 44, 0, 1)))
    inlet, _ = disc(64, 94, 30)
    put(inlet, col([0.05, 0.05, 0.06]), 0.5)
    for k in range(8):
        ang = k * np.pi / 4
        vane = inlet * smoothstep(1.6, 0.8, np.abs((xx - 64) * np.sin(ang) - (yy - 94) * np.cos(ang)))
        put(vane, col([0.3, 0.31, 0.33]), 0.7)
    # Radiator bays with fan openings
    for fx, fy, fr in MEGA_FANS:
        bay, _ = rrect(fx - 54, fy - 70, fx + 54, fy + 74, 6)
        louvre = smoothstep(3.2, 3.8, (yy - (fy - 70)) % 7)
        put(bay, col([0.1, 0.12, 0.13]) * (1 - louvre[..., None]) + col([0.25, 0.29, 0.32]) * louvre[..., None],
            0.38 + 0.08 * louvre)
        rfan = np.hypot(xx - fx, yy - fy)
        ring = smoothstep(fr - aa, fr + aa, rfan) * (1 - smoothstep(fr + 6 - aa, fr + 6 + aa, rfan))
        put(ring, col([0.22, 0.24, 0.26]), 0.62 + 0.1 * np.cos(np.clip((rfan - fr) / 6, 0, 1) * np.pi))
        cav, _ = disc(fx, fy, fr)
        put(cav, col([0.03, 0.03, 0.035]), 0.05)
        hub, _ = disc(fx, fy, 9)
        put(hub, col([0.25, 0.25, 0.26]), 0.3)
    # Exhaust stacks
    for ex, ey, er in MEGA_EXHAUSTS:
        rex = np.hypot(xx - ex, yy - ey)
        soot = smoothstep(er + 30, er + 2, rex) * (0.55 + 0.45 * noise(S, S, 1.6, 954 + ey))
        alb[:] *= (1 - 0.55 * soot)[..., None]
        fl, fd = rrect(ex - 21, ey - 21, ex + 21, ey + 21, 4)
        put(fl, col([0.2, 0.2, 0.21]) * (0.8 + 0.3 * grain)[..., None], 1.5 + 0.15 * smoothstep(0, 3, fd))
        wall = smoothstep(er - aa, er + aa, rex) * (1 - smoothstep(er + 6 - aa, er + 6 + aa, rex))
        nx = (xx - ex) / np.maximum(rex, 1e-3)
        ny = (yy - ey) / np.maximum(rex, 1e-3)
        lit = np.clip(-(nx * 0.6 + ny * 0.8), -1, 1)
        put(wall, col([0.5, 0.49, 0.47]) * (0.55 + 0.45 * lit)[..., None], 2.4)
        bore = smoothstep(er + aa, er - aa, rex)
        put(bore, col([0.015, 0.012, 0.01]) + col([0.08, 0.06, 0.05]) * (np.clip(rex / er, 0, 1) ** 3)[..., None], 0.6)
    # Control cabinet
    cp, cpd = rrect(280, 196, 356, 340, 4)
    put(cp, col([0.1, 0.1, 0.11]) * (0.9 + 0.2 * grain)[..., None], 0.95 + 0.08 * smoothstep(0, 3, cpd))
    scr, _ = rrect(290, 210, 346, 250, 2)
    put(scr, col([0.12, 0.22, 0.2]) + col([0.06, 0.12, 0.08]) * (((yy - 210) % 4) < 1)[..., None], 0.9)
    for k, colour in enumerate(([0.2, 0.75, 0.3], [0.85, 0.6, 0.1], [0.8, 0.12, 0.1])):
        m, _ = disc(298 + k * 14, 268, 4)
        put(m, col(colour), 1.05)
    for gx in (300, 336):
        m, _ = disc(gx, 300, 11)
        put(m, col([0.2, 0.2, 0.21]), 1.0)
        m, _ = disc(gx, 300, 9)
        put(m, col([0.8, 0.78, 0.72]), 0.96)
    hz = cp * (yy > 326) * (yy < 336)
    put(hz, haz)
    # Roof hatches and a nameplate
    for x0 in (196,):
        pm, pd = rrect(x0, 156, x0 + 64, 184, 4)
        put(pm * (1 - smoothstep(1.2, 2.0, pd)), col([0.07, 0.08, 0.09]), 0.6)
    plate, _ = rrect(300, 160, 356, 182, 2)
    put(plate, col([0.75, 0.68, 0.42]), 1.0)
    for k in range(4):
        m, _ = rrect(306 + k * 12, 166, 314 + k * 12, 176, 1)
        put(m, col([0.15, 0.13, 0.08]), 1.01)
    # Weathering
    edge_grime = smoothstep(12, 0, bd) * body * (0.6 + 0.4 * noise(S, S, 1.4, 961))
    alb[:] *= (1 - 0.35 * edge_grime)[..., None]
    streak = noise(S, S, 1.6, 957, ax=1.0, ay=14.0)
    alb[:] *= (1 - 0.18 * smoothstep(0.6, 0.8, streak) * body)[..., None]
    oil = smoothstep(0.7, 0.86, noise(S, S, 2.2, 956)) * body
    alb[:] *= (1 - 0.3 * oil)[..., None]
    # Lighting with ambient occlusion
    blurred = np.asarray(Image.fromarray((np.clip(h, 0, 2) * 120).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(5 * F)), dtype=np.float32) / 120.0
    ao = np.clip(1.0 - (blurred - h) * 1.2, 0.45, 1.0)
    rgb = alb * shade(h * F, 4.0, wrap=False)[..., None] * ao[..., None]
    sign = np.asarray(_hv_sign(38 * F), dtype=np.float32) / 255.0
    sx0, sy0 = int(140 * F), int(150 * F)
    region = rgb[sy0:sy0 + sign.shape[0], sx0:sx0 + sign.shape[1]]
    sa = sign[..., 3:4]
    region[:] = region * (1 - sa) + sign[..., :3] * 0.9 * sa
    sh = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4 * F)),
                    dtype=np.float32) / 255.0
    sh = np.roll(np.roll(sh, 5 * F, 0), 4 * F, 1)
    a = np.maximum(alpha, sh * 0.55)
    rgb = rgb * alpha[..., None]
    big = Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
    big.putalpha(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)))
    big.resize((N, N), Image.LANCZOS).save(os.path.join(OUT, "mega_generator.png"))
    print("wrote mega_generator.png 384 x 384")


def smoke_puff():
    """Soft, billowy smoke puff sprite (white; tinted and faded in game)."""
    s = 128
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    r = np.hypot(xx - s / 2, yy - s / 2) / (s / 2)
    clouds = 0.55 * noise(s, s, 2.2, 670) + 0.45 * noise(s, s, 1.4, 671)
    a = np.clip((1 - r) * 1.6 - 0.25 + (clouds - 0.5) * 1.2, 0, 1) * smoothstep(1.0, 0.7, r)
    shade_ = 0.75 + 0.25 * np.clip(-(xx - s / 2) / s - (yy - s / 2) / s + clouds * 0.6, -1, 1)
    rgb = np.ones((s, s, 3), np.float32) * shade_[..., None]
    img = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), "RGB")
    img.putalpha(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.5)))
    img.save(os.path.join(OUT, "smoke.png"))
    print("wrote smoke.png", s, "x", s)


def button_panel():
    """Wall-mounted door control box: small screen and a red push button."""
    w, h = 48, 68
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    height = smoothstep(0, 4, d)
    alb = np.zeros((h, w, 3), np.float32) + col([0.14, 0.14, 0.15]) * (0.85 + 0.3 * noise(h, w, 2.0, 400))[..., None]
    scr = (xx > 10) & (xx < 38) & (yy > 9) & (yy < 27)
    alb[scr] = [0.2, 0.27, 0.22]
    height[scr] = 0.6
    r = np.hypot(xx - 24, yy - 46)
    btn = r < 10
    alb[btn] = [0.55, 0.08, 0.07]
    height = np.where(btn, 0.9 + np.sqrt(np.clip(1 - (r / 10) ** 2, 0, 1)) * 0.6, height)
    rim = (r >= 10) & (r < 12.5)
    alb[rim] = [0.06, 0.06, 0.06]
    rgb = alb * shade(height, 3.0, wrap=False)[..., None]
    a = np.where(d >= 0, 255, 0).astype(np.uint8)
    img = Image.fromarray((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
    img.putalpha(Image.fromarray(a))
    img.save(os.path.join(OUT, "door_panel.png"))
    print("wrote door_panel.png", w, "x", h)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    wall_cap()
    wall_faces_atlas(wall_face())
    concrete_floor()
    tile_floor()
    steel_floor()
    grating_floor()
    carpet_floor()
    terrazzo_floor()
    vinyl_floor()
    hazard_floor()
    door_metal()
    for kind in ("standard", "security"):
        door_front(kind)
    gate_front()
    keycard_reader()
    lift_platform()
    freight_platform()
    generator_top()
    mega_generator_top()
    smoke_puff()
    button_panel()
