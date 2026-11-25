#!/usr/bin/env python3
"""Generates the outdoor terrain detail textures in assets/textures/.

    python3 tools/gen_terrain.py

Each texture is seamless and covers 4x4 game tiles. They are stored as
*multipliers*: every channel averages 0.5, so the shader can tint them with
the location's ground colour (texture * 2 * colour) and the same grass works
for the Alps, the Highlands and the jungle floor. Hue shifts inside a
texture (dry blades, brown soil showing through) survive as ratios.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from gen_textures import OUT, col, noise, shade, smoothstep

S = 512          # output size
SS = 2           # supersampling factor for drawn detail


def save_mult(name, rgb):
    """Normalise so each channel averages 0.5, then save."""
    rgb = np.clip(rgb, 1e-4, None)
    rgb = rgb / rgb.reshape(-1, 3).mean(0)[None, None, :] * 0.5
    rgb = np.clip(rgb, 0.0, 1.0)
    Image.fromarray((rgb * 255 + 0.5).astype(np.uint8), "RGB").save(os.path.join(OUT, name))
    print("wrote", name, rgb.shape[1], "x", rgb.shape[0])


def _wrapped(draw_fn, size, x, y, margin):
    """Calls draw_fn(ox, oy) for every wrapped copy needed near the edges."""
    xs = [0] + ([size] if x < margin else []) + ([-size] if x > size - margin else [])
    ys = [0] + ([size] if y < margin else []) + ([-size] if y > size - margin else [])
    for ox in xs:
        for oy in ys:
            draw_fn(ox, oy)


def _stones(rgb, h, count, rmin, rmax, colour, seed, size):
    """Scatters small rounded stones with baked light into rgb/height."""
    rng = np.random.default_rng(seed)
    for _ in range(count):
        cx, cy = rng.uniform(0, size, 2)
        r = rng.uniform(rmin, rmax)
        ar = rng.uniform(0.6, 1.0)
        ang = rng.uniform(0, np.pi)
        x0, x1 = int(cx - r - 2), int(cx + r + 3)
        y0, y1 = int(cy - r - 2), int(cy + r + 3)
        ix = np.arange(x0, x1) % size
        iy = np.arange(y0, y1) % size
        lx = np.arange(x0, x1, dtype=np.float32)[None, :] - cx
        ly = np.arange(y0, y1, dtype=np.float32)[:, None] - cy
        u = (lx * np.cos(ang) + ly * np.sin(ang)) / r
        v = (-lx * np.sin(ang) + ly * np.cos(ang)) / (r * ar)
        d = u * u + v * v
        m = smoothstep(1.0, 0.8, d)
        if m.max() <= 0:
            continue
        sh = np.sqrt(np.clip(1 - d, 0, 1))
        tone = rng.uniform(0.7, 1.25)
        c = np.asarray(colour, np.float32) * tone
        sub = np.ix_(iy, ix)
        cur = rgb[sub]
        rgb[sub] = cur * (1 - m[..., None]) + c[None, None, :] * m[..., None]
        h[sub] = np.maximum(h[sub], sh * r * 0.25 * m)


def grass():
    """Dense short turf: thousands of drawn blades over damp soil, with clumps,
    dry straw and a few clover patches."""
    size = S * SS
    soil_n = noise(size, size, 2.0, 900)
    soil = col([0.3, 0.24, 0.14]) * (0.6 + 0.6 * soil_n)[..., None]
    img = Image.fromarray((np.clip(soil, 0, 1) * 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(901)
    clump = noise(size, size, 2.2, 902)            # where grass is thicker / greener
    dry = noise(size, size, 2.4, 903)              # straw-coloured patches
    n_blades = 90000
    xs = rng.uniform(0, size, n_blades)
    ys = rng.uniform(0, size, n_blades)
    order = np.argsort(ys)                          # draw back to front
    greens = np.array([[0.32, 0.52, 0.2], [0.26, 0.44, 0.17], [0.38, 0.55, 0.24], [0.22, 0.36, 0.16]])
    for i in order:
        x, y = xs[i], ys[i]
        ci, cj = int(y) % size, int(x) % size
        if rng.random() > 0.35 + 0.65 * clump[ci, cj]:
            continue
        ln = rng.uniform(8, 22) * SS * 0.5
        a = rng.normal(-np.pi / 2, 0.55)            # mostly pointing "up" the screen, leaning
        ex, ey = x + np.cos(a) * ln, y + np.sin(a) * ln * 0.6
        g = greens[rng.integers(len(greens))].copy()
        dryness = smoothstep(0.58, 0.78, dry[ci, cj]) * rng.uniform(0.4, 1.0)
        g = g * (1 - dryness) + np.array([0.55, 0.5, 0.17]) * dryness
        # Light from the top-left: blades leaning left catch more sun
        lit = 0.75 + 0.35 * (-np.cos(a)) * 0.5 + rng.uniform(-0.1, 0.15)
        c0 = tuple(int(255 * np.clip(v * lit * 0.65, 0, 1)) for v in g)
        c1 = tuple(int(255 * np.clip(v * lit * 1.15, 0, 1)) for v in g)
        w = int(rng.integers(1, 3)) * SS // 2 + 1

        def draw(ox, oy, x=x, y=y, ex=ex, ey=ey, c0=c0, c1=c1, w=w):
            mx, my = (x + ex) / 2 + ox, (y + ey) / 2 + oy
            d.line([(x + ox, y + oy), (mx, my)], fill=c0, width=w)
            d.line([(mx, my), (ex + ox, ey + oy)], fill=c1, width=max(1, w - 1))
        _wrapped(draw, size, x, y, 30)
    img = img.resize((S, S), Image.LANCZOS)
    rgb = np.asarray(img, np.float32) / 255.0
    # Clover / low leafy patches
    clover = smoothstep(0.72, 0.8, noise(S, S, 2.6, 904))
    leaf = 0.75 + 0.5 * noise(S, S, 0.6, 905)
    rgb = rgb * (1 - 0.6 * clover[..., None]) + col([0.24, 0.46, 0.12]) * (leaf * 0.6 * clover)[..., None]
    # Soft depressions: darker hollows where moisture collects
    rgb *= (0.85 + 0.3 * noise(S, S, 1.6, 906))[..., None]
    save_mult("ground_grass.png", rgb)


def soil():
    """Bare earth: packed dirt, small stones, cracks. Used for patches and paths."""
    h = 0.6 * noise(S, S, 2.3, 920) + 0.2 * noise(S, S, 1.0, 921)
    rgb = col([0.42, 0.33, 0.22]) * (0.75 + 0.45 * noise(S, S, 2.0, 922))[..., None]
    rgb *= (0.9 + 0.2 * noise(S, S, 0.6, 923))[..., None]
    wet = smoothstep(0.6, 0.8, noise(S, S, 2.4, 924))
    rgb *= (1 - 0.3 * wet)[..., None]
    _stones(rgb, h, 260, 1.5, 4.5, [0.48, 0.46, 0.42], 925, S)
    _stones(rgb, h, 40, 4.0, 8.0, [0.5, 0.48, 0.44], 926, S)
    ridge = 1 - np.abs(2 * noise(S, S, 2.0, 927) - 1)
    rgb *= (1 - 0.3 * smoothstep(0.96, 0.99, ridge))[..., None]
    rgb *= shade(h, 3.0)[..., None]
    save_mult("ground_soil.png", rgb)


def sand():
    """Wind-rippled sand with coarse grains and the odd shell fragment."""
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    warp = noise(S, S, 2.6, 930) * 40
    # Ripples must tile: integer number of waves across the texture
    ripple = np.sin((xx * 2 * np.pi * 14 / S) + (yy * 2 * np.pi * 5 / S) + warp * 0.2)
    h = 0.35 * (ripple * 0.5 + 0.5) ** 1.5 + 0.25 * noise(S, S, 2.2, 931)
    rgb = col([0.78, 0.7, 0.52]) * (0.88 + 0.2 * noise(S, S, 2.0, 932))[..., None]
    rng = np.random.default_rng(933)
    grain = rng.random((S, S))
    rgb *= (0.93 + 0.14 * grain)[..., None]
    rgb[grain > 0.993] *= 1.3
    rgb[grain < 0.006] *= 0.6
    # Darker coarse sand in the ripple troughs
    rgb *= (0.9 + 0.12 * (ripple * 0.5 + 0.5))[..., None]
    _stones(rgb, h, 30, 1.0, 2.5, [0.9, 0.86, 0.78], 934, S)
    rgb *= shade(h, 2.5)[..., None]
    save_mult("ground_sand.png", rgb)


def snow():
    """Wind-packed snow: soft sastrugi ridges, crust, sparkle, a few footprints of wind."""
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    drift = noise(S, S, 2.8, 940, ax=1.0, ay=3.0)
    h = 0.7 * drift + 0.25 * noise(S, S, 2.0, 941)
    h += 0.15 * np.sin(xx * 2 * np.pi * 6 / S + noise(S, S, 2.4, 942) * 6)
    rgb = col([0.9, 0.93, 0.97]) * (0.94 + 0.06 * noise(S, S, 1.6, 943))[..., None]
    crust = smoothstep(0.6, 0.75, noise(S, S, 2.2, 944))
    rgb *= (1 - 0.05 * crust)[..., None]
    rgb *= shade(h, 2.2)[..., None]
    # Shadowed hollows go blue
    dark = 1 - shade(h, 2.2)
    rgb = rgb + col([-0.05, -0.01, 0.04]) * np.clip(dark, 0, 1)[..., None]
    rng = np.random.default_rng(945)
    sp = rng.random((S, S)) > 0.9975
    rgb[sp] = rgb[sp] * 1.25
    save_mult("ground_snow.png", rgb)


def rock_detail():
    """Granite/schist surface: mineral grains, layering, cracks, lichen spots."""
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    layer = np.sin(yy * 2 * np.pi * 7 / S + xx * 2 * np.pi * 2 / S + noise(S, S, 2.4, 950) * 7)
    h = 0.4 * noise(S, S, 2.0, 951) + 0.15 * layer
    rng = np.random.default_rng(952)
    grains = rng.random((S, S))
    rgb = col([0.5, 0.5, 0.5]) * (0.8 + 0.35 * noise(S, S, 1.8, 953))[..., None]
    rgb *= (0.94 + 0.08 * layer)[..., None]
    fleck = np.asarray(Image.fromarray((grains * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255.0
    rgb *= (0.8 + 0.4 * smoothstep(0.35, 0.65, fleck))[..., None]   # mineral grains
    ridge = 1 - np.abs(2 * noise(S, S, 1.9, 954) - 1)
    cracks = smoothstep(0.965, 0.99, ridge)
    rgb *= (1 - 0.45 * cracks)[..., None]
    h -= cracks * 0.3
    lichen = smoothstep(0.7, 0.76, noise(S, S, 2.5, 955)) * (0.6 + 0.4 * noise(S, S, 0.5, 956))
    rgb = rgb * (1 - 0.5 * lichen[..., None]) + col([0.55, 0.56, 0.38]) * (0.5 * lichen)[..., None]
    rgb *= shade(h, 2.5)[..., None]
    save_mult("terrain_rock.png", rgb)


def foliage():
    """Leaf clusters seen from above, for tree canopies."""
    size = S * SS
    img = Image.new("RGB", (size, size), (20, 40, 18))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(960)
    for _ in range(26000):
        x, y = rng.uniform(0, size, 2)
        r = rng.uniform(3, 9) * SS * 0.5
        ang = rng.uniform(0, np.pi)
        # Upper-left side of each leaf is lit
        base = np.array([0.22, 0.45, 0.18]) * rng.uniform(0.6, 1.25)
        dark = tuple(int(255 * np.clip(v * 0.55, 0, 1)) for v in base)
        lit = tuple(int(255 * np.clip(v, 0, 1)) for v in base)
        dx, dy = np.cos(ang) * r, np.sin(ang) * r * 0.55

        def draw(ox, oy, x=x, y=y, dx=dx, dy=dy, dark=dark, lit=lit, r=r):
            d.ellipse([x + ox - r * 0.55, y + oy - r * 0.55, x + ox + r * 0.55, y + oy + r * 0.55], fill=dark)
            d.ellipse([x + ox - r * 0.5 - 1, y + oy - r * 0.5 - 1, x + ox + r * 0.35, y + oy + r * 0.35], fill=lit)
        _wrapped(draw, size, x, y, 20)
    img = img.filter(ImageFilter.GaussianBlur(0.7)).resize((S, S), Image.LANCZOS)
    rgb = np.asarray(img, np.float32) / 255.0
    rgb *= (0.8 + 0.4 * noise(S, S, 1.8, 961))[..., None]
    save_mult("terrain_foliage.png", rgb)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    grass()
    soil()
    sand()
    snow()
    rock_detail()
    foliage()
