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


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    wall_cap()
    wall_face()
    concrete_floor()
    tile_floor()
    steel_floor()
    door_metal()
