#!/usr/bin/env python3
"""Blood decals for the floor, in assets/fx/.

    python3 tools/gen_blood.py

blood_pool_N   a pool under someone who is bleeding out
blood_splat_N  where someone was shot or killed: an impact splash, spines ending in
               beads, flung droplets with tails, a fine mist
blood_drop_N   drips from someone walking while bleeding

Every decal is a thickness field. Thin blood is translucent and brighter red, thick
blood is opaque and nearly black-maroon; edges dry first into a darker brown ring
(the "coffee ring"); clots darken patches; the wet surface gives a soft sheen with a
few sharp glints. Light from the top-left like the rest of the game.
"""
import os

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "fx")
LIGHT = np.array([-0.5, -0.65, 0.58])
LIGHT /= np.linalg.norm(LIGHT)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def vnoise(n, scale, rng):
    small = rng.random((max(2, int(n / scale)) + 2,) * 2).astype(np.float32)
    return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32) / 255.0


def fbm(n, rng, scales=(64, 24, 9, 4), gain=0.55):
    out = np.zeros((n, n), np.float32)
    amp, tot = 1.0, 0.0
    for s in scales:
        out += vnoise(n, s * n / 384, rng) * amp
        tot += amp
        amp *= gain
    return out / tot


def warp_coords(n, rng, amount):
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    wx = (fbm(n, rng, (48, 16)) - 0.5) * amount
    wy = (fbm(n, rng, (48, 16)) - 0.5) * amount
    return xx + wx, yy + wy


def shade(h, rng, sheen=1.0):
    """h: blood thickness (0 = none, ~1 = deep). Returns RGBA uint8."""
    n = h.shape[0]
    h = np.clip(h, 0, 1.2)
    present = smooth(0.0, 0.035, h)
    # Thin films let the floor through; thick blood is opaque
    alpha = present * np.clip(0.55 + h * 1.4, 0, 0.97)
    thick = smooth(0.0, 0.55, h)
    hue = fbm(n, rng, (30, 10))[..., None]
    fresh = np.array([0.46, 0.035, 0.03]) * (1 - hue) + np.array([0.56, 0.08, 0.05]) * hue
    deep = np.array([0.17, 0.012, 0.012])
    col = fresh * (1 - thick[..., None]) + deep * thick[..., None]
    # Drying rim (coffee ring) and dry, browner patches
    rim = smooth(0.12, 0.0, h) * present
    dry = smooth(0.55, 0.8, fbm(n, rng, (40, 14, 6))) * present
    brown = np.array([0.24, 0.06, 0.03])
    col = col * (1 - 0.55 * rim[..., None]) + brown * (0.55 * rim)[..., None]
    col = col * (1 - 0.3 * dry[..., None]) + brown * (0.3 * dry)[..., None]
    # Clots: darker specks inside thick blood
    clot = smooth(0.72, 0.86, fbm(n, rng, (10, 4))) * thick
    col = col * (1 - 0.45 * clot[..., None])
    # Surface: soft wet sheen from the thickness slope, plus small sharp glints
    gy, gx = np.gradient(h * n * 0.035)
    nn = np.dstack([-gx, -gy, np.ones_like(h)])
    nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    diff = np.clip(nn @ LIGHT, 0, None)
    half = LIGHT + np.array([0, 0, 1.0])
    half /= np.linalg.norm(half)
    ndh = np.clip(nn @ half, 0, 1)
    wet = present * (1 - dry * 0.8)
    spec = (ndh ** 18 * 0.22 + ndh ** 160 * 0.55 * thick) * wet * sheen
    rgb = col * (0.62 + 0.5 * diff[..., None]) + spec[..., None] * np.array([1.0, 0.86, 0.82])
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    out[..., 3] = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)
    return out


def metaballs(xx, yy, balls):
    f = np.zeros_like(xx)
    for cx, cy, r in balls:
        f += r * r / np.maximum((xx - cx) ** 2 + (yy - cy) ** 2, 1e-6)
    return f


def save(name, rgba):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(os.path.join(OUT, name + ".png"), optimize=True)
    print("wrote", name)


def pool(seed, n=384):
    rng = np.random.default_rng(seed)
    xx, yy = warp_coords(n, rng, 0.12)
    balls = [(0.5, 0.5, 0.12)]
    for _ in range(12):
        ang = rng.uniform(0, 2 * np.pi)
        d = rng.uniform(0.05, 0.27)
        balls.append((0.5 + np.cos(ang) * d, 0.5 + np.sin(ang) * d * 0.85, rng.uniform(0.02, 0.065)))
    f = metaballs(xx, yy, balls)
    # Thickness: rises quickly from the edge, then levels out with a slight belly
    level = np.clip(np.log(np.maximum(f, 1e-6)) * 0.55, -1, 1)
    h = np.where(level > 0, 0.3 + 0.16 * np.sqrt(np.clip(level, 0, 1)), level * 0.5)
    # A thin translucent film that spread a little further than the pool itself
    film = np.clip(np.log(np.maximum(f, 1e-6)) * 0.55 + 0.05 + 0.1 * fbm(n, rng, (24, 8)), -1, 1)
    h = np.maximum(h, np.where(film > 0, 0.02 + film * 0.12, -1))
    # A short runnel or two where it crept along the floor
    for _ in range(rng.integers(0, 3)):
        ang = rng.uniform(0, 2 * np.pi)
        ln = rng.uniform(0.05, 0.1)
        ex = 0.5 + np.cos(ang) * 0.24
        ey = 0.5 + np.sin(ang) * 0.2
        t = np.clip(((xx - ex) * np.cos(ang) + (yy - ey) * np.sin(ang)) / ln, 0, 1)
        d = np.hypot(xx - (ex + np.cos(ang) * ln * t), yy - (ey + np.sin(ang) * ln * t))
        h = np.maximum(h, (0.02 * (1 - t) + 0.006 - d) * 10)
    h += (fbm(n, rng, (30, 12)) - 0.5) * 0.025 * (h > 0)
    return shade(h, rng)


def splat(seed, n=384):
    """An impact from one side: the blood is thrown mostly one way, so the splash is
    lopsided, the spines and droplets fan out in that direction and stretch with
    distance; a little back-spatter goes the other way."""
    rng = np.random.default_rng(seed)
    xx, yy = warp_coords(n, rng, 0.11)
    a_dir = rng.uniform(-np.pi, np.pi)
    dx, dy = np.cos(a_dir), np.sin(a_dir)
    # Lopsided impact: a main blob pushed toward the throw, lobes trailing behind
    balls = [(0.5, 0.5, 0.045), (0.5 + dx * 0.04, 0.5 + dy * 0.04, 0.035)]
    for _ in range(12):
        a = a_dir + rng.normal(0, 1.0)
        d = rng.uniform(0.02, 0.12)
        balls.append((0.5 + np.cos(a) * d, 0.5 + np.sin(a) * d, rng.uniform(0.01, 0.03)))
    f = metaballs(xx, yy, balls)
    h = np.clip(np.log(np.maximum(f, 1e-6)) * 0.6, -1, 1)
    h = np.where(h > 0, 0.1 + 0.18 * np.sqrt(np.clip(h, 0, 1)), h * 0.5)
    ang = np.arctan2(yy - 0.5, xx - 0.5)
    rad = np.hypot(xx - 0.5, yy - 0.5)
    # Streaks fanning out the way it was thrown, of uneven length, beaded at the ends
    for _ in range(rng.integers(6, 11)):
        a0 = a_dir + rng.normal(0, 0.55)
        ln = rng.uniform(0.08, 0.28) * (0.6 + 0.4 * np.cos(a0 - a_dir))
        w0 = rng.uniform(0.008, 0.02)
        wob = 0.03 * np.sin(rad * rng.uniform(20, 40) + rng.uniform(0, 6))
        da = np.abs(np.angle(np.exp(1j * (ang - a0 - wob)))) * rad
        taper = w0 * np.clip(1 - (rad - 0.04) / ln, 0.12, 1)
        h = np.maximum(h, np.clip((taper - da) * 20 * (rad < ln + 0.04), -1, 0.26))
        if rng.random() < 0.7:
            bx, by = 0.5 + np.cos(a0) * (ln + 0.04), 0.5 + np.sin(a0) * (ln + 0.04)
            h = np.maximum(h, (rng.uniform(0.006, 0.014) - np.hypot(xx - bx, yy - by)) * 30)
    # Droplets: most thrown in a cone, stretched along their flight with tails pointing back
    for k in range(rng.integers(28, 42)):
        back = k % 6 == 0
        a0 = (a_dir + np.pi if back else a_dir) + rng.normal(0, 0.7 if not back else 0.4)
        d = rng.uniform(0.12, 0.46) if not back else rng.uniform(0.08, 0.2)
        cx, cy = 0.5 + np.cos(a0) * d, 0.5 + np.sin(a0) * d
        r = rng.uniform(0.003, 0.014) * (1.25 - d)
        st = 1.0 + d * rng.uniform(1.5, 4.0)
        u = (xx - cx) * np.cos(a0) + (yy - cy) * np.sin(a0)
        v = -(xx - cx) * np.sin(a0) + (yy - cy) * np.cos(a0)
        drop = (r - np.hypot(u / st, v)) * 40
        tail = (r * 0.35 * np.clip(1 + u / (r * 7), 0, 1) - np.abs(v)) * 40 * (u < 0) * (u > -r * 7)
        h = np.maximum(h, np.clip(np.maximum(drop, tail), -1, 0.4))
    # Fine mist, thickest in the throw direction
    cone = np.clip(np.cos(ang - a_dir), 0, 1)
    mist = (vnoise(n, 1.5, rng) > 0.982 - 0.01 * cone) * smooth(0.42, 0.12, rad) * smooth(0.05, 0.1, rad)
    h = np.maximum(h, mist * 0.07)
    return shade(h, rng, 0.85)


def drops(seed, n=96):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    h = np.full((n, n), -1.0, np.float32)
    for k in range(rng.integers(2, 4)):
        cx, cy = rng.uniform(0.35, 0.65), rng.uniform(0.35, 0.65)
        r = rng.uniform(0.07, 0.13) if k == 0 else rng.uniform(0.03, 0.06)
        ang = np.arctan2(yy - cy, xx - cx)
        scallop = 1 + 0.12 * np.sin(ang * rng.integers(7, 12) + rng.uniform(0, 6))
        h = np.maximum(h, (r * scallop - np.hypot(xx - cx, yy - cy)) * 6)
    h = np.where(h > 0, 0.1 + h, h)
    return shade(h, rng, 0.8)


if __name__ == "__main__":
    for k in range(4):
        save("blood_pool_%d" % k, pool(100 + k))
        save("blood_splat_%d" % k, splat(200 + k))
    for k in range(3):
        save("blood_drop_%d" % k, drops(300 + k))
