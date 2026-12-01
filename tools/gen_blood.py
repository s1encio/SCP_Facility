#!/usr/bin/env python3
"""Blood decals for the floor, in assets/fx/.

    python3 tools/gen_blood.py

blood_pool_N   a pool under someone who is bleeding out: thick, glossy, darker
               where it has started to dry at the rim
blood_splat_N  where someone was killed or shot: a central splash with spikes,
               satellite droplets and a few streaks
blood_drop_N   a trail of drips from someone walking while bleeding

Shaded as a thin wet height field lit from the top-left like the rest of the game,
with a sharp specular glint.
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
    small = rng.random((n // scale + 2, n // scale + 2)).astype(np.float32)
    return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((n, n), Image.BICUBIC), np.float32) / 255.0


def shade(field, n, rng, thick=1.0, wet=1.0):
    """field: >0 inside the blood. Returns RGBA."""
    a = smooth(0.0, 0.08, field)
    h = np.clip(field, 0, 0.6) * thick
    gy, gx = np.gradient(h * n * 0.08)
    nn = np.dstack([-gx, -gy, np.ones_like(h)])
    nn /= np.linalg.norm(nn, axis=2, keepdims=True)
    diff = np.clip(nn @ LIGHT, 0, None)
    half = LIGHT + np.array([0, 0, 1.0])
    half /= np.linalg.norm(half)
    spec = np.clip(nn @ half, 0, 1) ** 60 * 1.6 * wet
    depth = smooth(0.0, 0.5, field)
    tone = vnoise(n, 10, rng) * 0.25 + vnoise(n, 40, rng) * 0.2
    base = np.array([0.42, 0.03, 0.03]) * (0.65 + 0.35 * depth[..., None]) * (0.85 + tone[..., None])
    # Drying rim: darker and browner at the edge
    rim = smooth(0.25, 0.0, field) * a
    base = base * (1 - 0.45 * rim[..., None]) + np.array([0.18, 0.04, 0.02]) * (0.45 * rim)[..., None]
    rgb = base * (0.55 + 0.6 * diff[..., None]) + spec[..., None] * np.array([1.0, 0.85, 0.8])
    out = np.zeros((n, n, 4), np.uint8)
    out[..., :3] = (np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    out[..., 3] = (np.clip(a * 0.96, 0, 1) * 255).astype(np.uint8)
    return out


def metaballs(n, balls):
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    f = np.zeros((n, n), np.float32)
    for cx, cy, r in balls:
        f += r * r / np.maximum((xx - cx) ** 2 + (yy - cy) ** 2, 1e-5)
    return f


def save(name, rgba):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(os.path.join(OUT, name + ".png"), optimize=True)
    print("wrote", name)


def pool(seed, n=256):
    rng = np.random.default_rng(seed)
    balls = [(0.5, 0.5, 0.13)]
    for _ in range(11):
        ang = rng.uniform(0, 2 * np.pi)
        d = rng.uniform(0.08, 0.28)
        balls.append((0.5 + np.cos(ang) * d, 0.5 + np.sin(ang) * d * 0.85, rng.uniform(0.025, 0.07)))
    f = metaballs(n, balls)
    edge = vnoise(n, 24, rng) * 0.4
    field = np.clip((f - 1.0 + (edge - 0.2)) * 0.5, -1, 1)
    # A flat pool: steep at the very edge, level on top
    field = np.where(field > 0, 0.25 + 0.05 * field, field)
    return shade(field, n, rng, 0.5, 1.0)


def splat(seed, n=256):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    balls = [(0.5, 0.5, 0.09)]
    for _ in range(6):
        ang = rng.uniform(0, 2 * np.pi)
        d = rng.uniform(0.03, 0.09)
        balls.append((0.5 + np.cos(ang) * d, 0.5 + np.sin(ang) * d, rng.uniform(0.03, 0.05)))
    f = metaballs(n, balls)
    # Spikes thrown out from the middle
    ang = np.arctan2(yy - 0.5, xx - 0.5)
    rad = np.hypot(xx - 0.5, yy - 0.5)
    spikes = np.zeros_like(f)
    for _ in range(11):
        a0 = rng.uniform(-np.pi, np.pi)
        ln = rng.uniform(0.15, 0.34)
        w = rng.uniform(0.03, 0.055) * (1.0 - rad / ln)          # tapering tendril
        da = np.abs(np.angle(np.exp(1j * (ang - a0)))) * rad
        spikes = np.maximum(spikes, smooth(np.maximum(w, 0.002), 0.0, da) * (rad < ln))
    field = np.maximum(np.maximum((f - 1.0) * 0.5, spikes * 0.5 - 0.2), -0.4)
    # Satellite droplets, some stretched along their flight
    for _ in range(26):
        a0 = rng.uniform(-np.pi, np.pi)
        d = rng.uniform(0.18, 0.46)
        cx, cy = 0.5 + np.cos(a0) * d, 0.5 + np.sin(a0) * d
        r = rng.uniform(0.006, 0.02)
        st = rng.uniform(1.0, 2.6)
        u = (xx - cx) * np.cos(a0) + (yy - cy) * np.sin(a0)
        v = -(xx - cx) * np.sin(a0) + (yy - cy) * np.cos(a0)
        field = np.maximum(field, (1 - np.hypot(u / st, v) / r) * 0.35)
    field += (vnoise(n, 6, rng) - 0.5) * 0.08
    field = np.clip(field, -1, 1)
    field = np.where(field > 0, 0.2 + 0.08 * field, field)
    return shade(field, n, rng, 0.5, 0.9)


def drops(seed, n=64):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    field = np.full((n, n), -1.0, np.float32)
    for _ in range(rng.integers(2, 5)):
        cx, cy = rng.uniform(0.3, 0.7), rng.uniform(0.3, 0.7)
        r = rng.uniform(0.07, 0.16)
        field = np.maximum(field, (1 - np.hypot(xx - cx, yy - cy) / r) * 0.4)
    field += (vnoise(n, 4, rng) - 0.5) * 0.12
    return shade(field, n, rng, 0.8, 0.8)


if __name__ == "__main__":
    for k in range(4):
        save("blood_pool_%d" % k, pool(100 + k))
        save("blood_splat_%d" % k, splat(200 + k))
    for k in range(3):
        save("blood_drop_%d" % k, drops(300 + k))
