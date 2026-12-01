#!/usr/bin/env python3
"""Renders the anomaly sprites in assets/anomalies/ as realistic 3D models.

    python3 tools/gen_anomalies.py [ids...]

Each anomaly is an original model built from signed distance fields
(tools/sdf.py) and rendered with soft shadows, ambient occlusion, specular and
skin shading, seen from the front and above like the rest of the game's
objects. The designs are interpretations of the written SCP descriptions
(CC BY-SA 3.0), not copies of any game's models or artwork.

Files: <id>.png, 192x192, feet at 93% of the height (the 914 sprite covers
1.9 tiles, the rest 1.1 tiles).
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from sdf import (V, Model, mat, render, sphere, ellipsoid, cone, box, cylinder, torus, displaced,  # noqa: E402
                 fbm, vnoise, smoothstep, clamp, mix, length, normalize, rot_x, rot_z, smin)

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "anomalies")


def out(name):
    os.makedirs(OUT, exist_ok=True)
    return os.path.join(OUT, name + ".png")


# ---------------------------------------------------------------- shared body

def body_parts(H=1.0, thin=1.0, hunch=0.0, head_r=1.0, arm_out=1.0):
    """Joint layout of a standing human, height H. Returns named SDFs.
    hunch: forward lean of the upper body in radians. thin scales limb radii."""
    s = H
    R = rot_x(hunch)
    pivot = V(0, 0.5 * s, 0)

    def up(x, y, z):
        q = V(x * s, y * s, z * s) - pivot
        return tuple((R @ q) + pivot)

    parts = {}
    for sx in (-1, 1):
        k = "l" if sx < 0 else "r"
        ft = thin ** 0.5
        parts["foot" + k] = ellipsoid((sx * 0.075 * s, 0.025 * s * ft, 0.03 * s), (0.04 * s * ft, 0.03 * s * ft, 0.075 * s * ft))
        parts["shin" + k] = cone((sx * 0.075 * s, 0.05 * s, 0), (sx * 0.08 * s, 0.27 * s, 0.01 * s),
                                 0.035 * s * thin, 0.048 * s * thin)
        parts["thigh" + k] = cone((sx * 0.08 * s, 0.27 * s, 0.01 * s), (sx * 0.085 * s, 0.49 * s, 0),
                                  0.05 * s * thin, 0.068 * s * thin)
    parts["pelvis"] = ellipsoid((0, 0.51 * s, 0), (0.14 * s * thin ** 0.5, 0.08 * s, 0.09 * s * thin ** 0.5))
    tor = up(0, 0.67, 0)
    parts["torso"] = ellipsoid(tor, (0.15 * s * thin ** 0.6, 0.17 * s, 0.09 * s * thin ** 0.6), R.T)
    parts["neck"] = cone(up(0, 0.8, 0), up(0, 0.87, 0.01), 0.04 * s * thin, 0.035 * s * thin)
    hc = up(0, 0.93, 0.015)
    parts["head"] = ellipsoid(hc, (0.07 * s * head_r, 0.088 * s * head_r, 0.08 * s * head_r), R.T)
    parts["_head_c"] = hc
    sh = {sx: up(sx * 0.165 * thin ** 0.6, 0.8, 0) for sx in (-1, 1)}
    parts["_shoulder"] = sh
    for sx in (-1, 1):
        k = "l" if sx < 0 else "r"
        el = up(sx * 0.19 * arm_out, 0.6, 0.02)
        wr = up(sx * 0.2 * arm_out, 0.43, 0.05)
        parts["uarm" + k] = cone(sh[sx], el, 0.045 * s * thin, 0.036 * s * thin)
        parts["farm" + k] = cone(el, wr, 0.035 * s * thin, 0.027 * s * thin)
        parts["hand" + k] = ellipsoid((wr[0], wr[1] - 0.035 * s, wr[2] + 0.005 * s), (0.022 * s, 0.045 * s, 0.03 * s))
    return parts


# ---------------------------------------------------------------- textures

def concrete_tex(p, n, a):
    g = fbm(p * 7, 4, 3)
    fine = fbm(p * 60, 2, 4)
    pits = smoothstep(0.8, 0.86, vnoise(p * 140, 9))
    stain = smoothstep(0.55, 0.75, fbm(p * 5, 3, 8)) * smoothstep(0.5, 0.1, p[:, 1])
    a = a * (0.86 + 0.22 * g + 0.1 * fine)[:, None]
    a = mix(a, a * np.asarray([0.62, 0.52, 0.44], np.float32), (stain * 0.8)[:, None])
    # Grime: dark vertical streaks where water has run down the cast
    streak = smoothstep(0.55, 0.8, fbm(p * V(38, 4, 38), 3, 17))
    a = a * (1 - 0.35 * streak)[:, None]
    a = a * (1 - 0.3 * pits)[:, None]
    return a


def stone_paint(paints):
    """paints: [(centre, radius, rgb, stretch)] blobs of spray paint on the surface."""
    def tex(p, n, a):
        a = concrete_tex(p, n, a)
        for c, r, col, st in paints:
            q = (p - V(*c)) / V(*st)
            d = length(q) / r
            edge = fbm(p * 40, 2, 21) * 0.4
            m = smoothstep(1.05 + edge, 0.6 + edge, d) * 0.92
            a = mix(a, np.asarray(col, np.float32) / 255.0 * (0.85 + 0.3 * fbm(p * 30, 2, 5))[:, None], m[:, None])
        return a
    return tex


def skin_tex(base_var=0.12, blotch=None, seed=0):
    def tex(p, n, a):
        g = fbm(p * 25, 3, 40 + seed)
        a = a * (1 - base_var / 2 + base_var * g)[:, None]
        if blotch is not None:
            col, amt, sc = blotch
            m = smoothstep(0.55, 0.75, fbm(p * sc, 3, 50 + seed)) * amt
            a = mix(a, np.asarray(col, np.float32) / 255.0, m[:, None])
        return a
    return tex


# ---------------------------------------------------------------- SCP-173

def scp173():
    """Our own SCP-173: a slender figure cast in concrete around a rebar skeleton. Half of its
    chest has broken away, showing the rusty rebar cage inside; its right arm is mostly bare
    rebar with lumps of concrete still clinging to it; the left arm hangs long, almost to the
    knee. The small round head is tipped to one side. Someone has sprayed a crude red ring
    where its face would be, with runs dripping down; a faded green tag on one thigh."""
    m = Model()
    H = 1.0

    def concrete(p, n, a):
        g = fbm(p * 8, 4, 173)
        grav = smoothstep(0.8, 0.86, vnoise(p * 70, 174))
        a = a * (0.86 + 0.24 * g)[:, None]
        a = mix(a, a * (0.55 + 0.6 * vnoise(p * 60, 175))[:, None], (grav * 0.6)[:, None])
        streak = smoothstep(0.55, 0.8, fbm(p * V(36, 3, 36), 3, 176))
        a = a * (1 - 0.32 * streak)[:, None]
        low = smoothstep(0.25, 0.0, p[:, 1])
        a = mix(a, a * np.asarray([0.5, 0.42, 0.36], np.float32), (low * 0.7)[:, None])
        # Rust bleeding out of the broken edges onto the concrete
        rust = smoothstep(0.1, 0.0, np.abs(p[:, 0] - 0.035)) * smoothstep(0.55, 0.62, p[:, 1]) * smoothstep(0.9, 0.84, p[:, 1])
        return mix(a, np.asarray([0.42, 0.22, 0.12], np.float32), (rust * 0.5)[:, None])

    def paint(p, n, a):
        a = concrete(p, n, a)
        front = smoothstep(0.2, 0.6, n[:, 2])
        # Red ring sprayed over the face, uneven and with overspray
        hc = V(0.05, 0.965, 0.072)
        r = length((p - hc) / V(1.0, 1.15, 1.0))
        edge = (fbm(p * 50, 2, 177) - 0.5) * 0.012
        ring = smoothstep(0.012, 0.004, np.abs(r - 0.036 + edge)) * front
        over = smoothstep(0.03, 0.0, np.abs(r - 0.036)) * 0.25 * front
        # Runs dripping down from the bottom of the ring
        run = np.zeros(len(p), np.float32)
        for x, y1, w in [(0.03, 0.88, 0.0035), (0.055, 0.9, 0.003), (0.072, 0.91, 0.0025)]:
            inside = (np.abs(p[:, 0] - x) < w * (1 - 0.5 * clamp((0.94 - p[:, 1]) / (0.94 - y1)))) \
                & (p[:, 1] < 0.94) & (p[:, 1] > y1)
            run = np.maximum(run, inside.astype(np.float32) * front)
        red = V(0.62, 0.07, 0.06) * (0.85 + 0.3 * fbm(p * 30, 2, 178))[:, None]
        a = mix(a, red, (np.clip(ring + over + run, 0, 1) * 0.95)[:, None])
        # Faded green tag on the left thigh
        tag = smoothstep(0.012, 0.004, np.abs(length((p - V(-0.06, 0.34, 0.05)) / V(1.0, 1.8, 1.0)) - 0.03)) * front
        return mix(a, V(0.22, 0.42, 0.26), (tag * 0.6)[:, None])
    cast = mat((70, 68, 64), spec=0.12, rough=0.85, tex=paint, bump=(0.1, 34, 179))
    rust = mat((52, 30, 20), spec=0.3, rough=0.5, tex=skin_tex(0.55, blotch=((34, 20, 14), 0.6, 30), seed=7),
               bump=(0.3, 160, 8))

    def rough(f, seed):
        d0 = displaced(f, 0.006, 16, seed)
        return lambda p: np.maximum(d0(p), -(0.012 - 0.03 * smoothstep(0.82, 0.9, fbm(p * 7, 2, seed + 1))))
    # Legs, hips, base
    parts = [box((0, 0.025, 0.01), (0.1, 0.025, 0.08), 0.02),
             cone((-0.05, 0.04, 0.01), (-0.058, 0.47, 0), 0.034, 0.052),
             cone((0.05, 0.04, 0.01), (0.058, 0.47, 0), 0.034, 0.052),
             ellipsoid((0, 0.53, 0), (0.1, 0.075, 0.07))]
    for k, part in enumerate(parts):
        m.add(rough(part, 190 + k), cast, 0.0 if k == 0 else 0.028)
    # Torso: the right side of the chest has broken away (jagged edge), the cage shows inside
    chest = ellipsoid((-0.01, 0.72, 0), (0.095, 0.15, 0.07))
    gone = displaced(ellipsoid((0.085, 0.75, 0.01), (0.075, 0.12, 0.09)), 0.03, 14, 195)
    m.add(rough(lambda p: np.maximum(chest(p), -gone(p)), 196), cast, 0.03)
    m.add(rough(ellipsoid((-0.06, 0.845, 0), (0.05, 0.03, 0.05)), 197), cast, 0.02)         # left shoulder
    # Rebar cage: rings and uprights where the chest is missing, a few snapped ends
    for y in (0.64, 0.69, 0.74, 0.79, 0.84):
        m.add(torus((0.035, y, 0.0), 0.05, 0.0042, axis=1), rust, 0)
    for ang in (0.3, 1.2, 2.2, -0.6):
        x, z = 0.035 + np.cos(ang) * 0.05, np.sin(ang) * 0.05
        m.add(cone((x, 0.6, z), (x, 0.88, z), 0.0042, 0.004), rust, 0)
    for a_, b_ in [((0.08, 0.86, 0.02), (0.13, 0.93, 0.05)), ((0.085, 0.64, 0.03), (0.13, 0.6, 0.07))]:
        m.add(cone(a_, b_, 0.004, 0.0035), rust, 0)
    # Neck and the small round head, tipped to the right
    m.add(rough(cone((0.0, 0.86, 0), (0.03, 0.915, 0.01), 0.03, 0.026), 198), cast, 0.02)
    m.add(rough(ellipsoid((0.05, 0.97, 0.02), (0.064, 0.07, 0.06)), 199), cast, 0.02)
    # Left arm: long, hanging almost to the knee, a lumpy hand
    m.add(rough(cone((-0.1, 0.84, 0), (-0.125, 0.56, 0.02), 0.03, 0.026), 200), cast, 0.02)
    m.add(rough(cone((-0.125, 0.56, 0.02), (-0.13, 0.3, 0.04), 0.026, 0.022), 201), cast, 0.015)
    m.add(rough(ellipsoid((-0.13, 0.27, 0.045), (0.024, 0.038, 0.028)), 202), cast, 0.012)
    # Right arm: bare rebar with lumps of concrete clinging to it
    m.add(cone((0.085, 0.84, 0.0), (0.12, 0.62, 0.02), 0.0055, 0.005), rust, 0)
    m.add(cone((0.12, 0.62, 0.02), (0.13, 0.46, 0.04), 0.005, 0.0045), rust, 0)
    m.add(cone((0.13, 0.46, 0.04), (0.145, 0.43, 0.06), 0.0045, 0.004), rust, 0)        # bent end
    for c, r in [((0.1, 0.76, 0.01), (0.022, 0.034, 0.02)), ((0.124, 0.56, 0.026), (0.016, 0.026, 0.016))]:
        m.add(displaced(ellipsoid(c, r), 0.01, 40, 203), cast, 0.006)

    def ground(pg):
        d = length(pg[:, [0, 2]] / V(1.0, 0.8))
        g = fbm(pg * 9, 3, 77)
        a = smoothstep(0.3, 0.12, d + (g - 0.5) * 0.2) * 0.85
        col = mix(V(0.3, 0.16, 0.09), V(0.15, 0.07, 0.04), g[:, None])
        dust = smoothstep(0.7, 0.85, vnoise(pg * 90, 181)) * smoothstep(0.38, 0.2, d)
        col = mix(col, V(0.45, 0.44, 0.42), dust[:, None])
        # Chunks of the broken chest lying at its feet
        chunk = smoothstep(0.78, 0.86, vnoise(pg * 22, 182)) * smoothstep(0.3, 0.15, length(pg[:, [0, 2]] - V(0.12, 0.08)))
        col = mix(col, V(0.4, 0.39, 0.37), chunk[:, None])
        return col, np.maximum(a, np.maximum(dust * 0.8, chunk)), a * 0.3
    m.ground = ground
    return m

# ---------------------------------------------------------------- SCP-106

def scp106():
    """An elderly man in an advanced state of decay: emaciated, bald and almost naked, the skin
    near-black, wrinkled and wet, a slight stoop, long arms and bony clawed fingers. Deep-set
    eyes with faint pale pupils, sunken cheeks, a thin mouth hanging open. Black corrosive
    slime runs off him into a glossy puddle."""
    m = Model()
    H = 1.08

    def P_(x, y, z=0.0):
        return (x * H, y * H, z * H)

    def rot_tex(p, n, a):
        g = fbm(p * 26, 4, 106)
        lesion = smoothstep(0.58, 0.74, fbm(p * 9, 3, 107))
        wet = smoothstep(0.5, 0.7, fbm(p * 5, 3, 108))
        a = a * (0.75 + 0.45 * g)[:, None]
        a = mix(a, np.asarray([0.06, 0.04, 0.035], np.float32), (lesion * 0.85)[:, None])        # black rot
        a = mix(a, a * np.asarray([1.25, 1.05, 0.85], np.float32), (wet * 0.3)[:, None])        # oily sheen
        return a
    skin = mat((50, 42, 36), spec=0.8, rough=0.28, sss=0.2, tex=rot_tex, bump=(0.45, 85, 109))
    rag = mat((34, 30, 27), spec=0.1, rough=0.95, tex=skin_tex(0.4, blotch=((14, 12, 10), 0.6, 16), seed=110),
              bump=(0.3, 120, 111))
    tar = mat((7, 6, 5), spec=1.6, rough=0.08)
    eye = mat((226, 222, 196), spec=1.4, rough=0.08)

    def wrinkled(f):
        return displaced(f, 0.004, 40, 112)
    stoop = 0.06            # how far the upper body and head lean forward
    parts = []
    for sx in (-1, 1):
        ank, knee, hip = P_(sx * 0.055, 0.035, 0.0), P_(sx * 0.06, 0.28, 0.035), P_(sx * 0.065, 0.5, 0)
        parts += [ellipsoid(P_(sx * 0.057, 0.012, 0.035), (0.022 * H, 0.012 * H, 0.055 * H)),
                  cone(ank, knee, 0.017 * H, 0.022 * H), sphere(knee, 0.024 * H),            # knees slightly bent
                  cone(knee, hip, 0.022 * H, 0.032 * H)]
    parts += [ellipsoid(P_(0, 0.52, 0), (0.085 * H, 0.05 * H, 0.05 * H)),                    # pelvis
              ellipsoid(P_(0, 0.6, stoop * 0.3), (0.06 * H, 0.06 * H, 0.04 * H)),            # thin waist
              ellipsoid(P_(0, 0.7, stoop * 0.7), (0.085 * H, 0.085 * H, 0.055 * H)),         # chest
              ellipsoid(P_(0, 0.77, stoop * 0.8), (0.1 * H, 0.03 * H, 0.05 * H)),            # bony shoulders
              ellipsoid(P_(0, 0.78, stoop * 0.4), (0.055 * H, 0.05 * H, 0.04 * H)),          # stooped upper back
              cone(P_(0, 0.78, stoop * 0.9), P_(0, 0.84, stoop + 0.035), 0.02 * H, 0.017 * H)]   # neck forward
    hc = P_(0, 0.895, stoop + 0.05)
    parts += [ellipsoid(hc, (0.048 * H, 0.058 * H, 0.05 * H)),                                # bald skull
              ellipsoid(P_(0, 0.915, stoop + 0.085), (0.04 * H, 0.012 * H, 0.02 * H)),       # heavy brow
              ellipsoid(P_(0, 0.852, stoop + 0.075), (0.028 * H, 0.03 * H, 0.025 * H))]      # jaw
    for k, part in enumerate(parts):
        m.add(wrinkled(part), skin, 0.0 if k == 0 else 0.018)
    # Ribs over the chest
    cage_c = V(*P_(0, 0.7, stoop * 0.7))
    cage_r = V(0.086 * H, 0.086 * H, 0.056 * H)

    def ribs(p):
        q = (p - cage_c) / cage_r
        base = (length(q) - 1.0) * 0.05 * H
        band = 0.5 + 0.5 * np.cos(q[:, 1] * 14.0)
        return base - 0.004 * band * smoothstep(-0.2, 0.4, q[:, 2]) * smoothstep(-0.9, -0.2, q[:, 1])
    m.add(ribs, skin, 0.012)
    # A torn rag around the hips
    m.add(displaced(ellipsoid(P_(0, 0.5, 0.0), (0.092 * H, 0.04 * H, 0.056 * H)), 0.01, 18, 113), rag, 0.008)
    # Long arms hanging a little forward, bony hands with long curled fingers
    for sx in (-1, 1):
        sh = P_(sx * 0.098, 0.765, stoop * 0.8)
        el = P_(sx * 0.125, 0.56, stoop * 0.9 + 0.02)
        wr = P_(sx * 0.13, 0.37, stoop + 0.06)
        m.add(wrinkled(cone(sh, el, 0.02 * H, 0.015 * H)), skin, 0.015)
        m.add(sphere(el, 0.016 * H), skin, 0.008)
        m.add(wrinkled(cone(el, wr, 0.015 * H, 0.011 * H)), skin, 0.01)
        palm = P_(sx * 0.133, 0.33, stoop + 0.07)
        m.add(ellipsoid(palm, (0.014 * H, 0.028 * H, 0.02 * H)), skin, 0.01)
        for f_ in range(4):
            spread = (f_ - 1.5) * 0.013
            base = (palm[0], palm[1] - 0.024 * H, palm[2] + spread * H)
            mid = (base[0] + sx * 0.004 * H, base[1] - 0.045 * H, base[2] + spread * 0.8 * H + 0.008 * H)
            tip = (mid[0], mid[1] - 0.03 * H, mid[2] + 0.02 * H)                     # curled like claws
            m.add(cone(base, mid, 0.0055 * H, 0.0045 * H), skin, 0.004)
            m.add(cone(mid, tip, 0.0045 * H, 0.0025 * H), skin, 0.003)
    # Face: sunken sockets with faint pale pupils, an open mouth
    for sx in (-1, 1):
        m.add(ellipsoid(P_(sx * 0.02, 0.9, stoop + 0.093), (0.011 * H, 0.008 * H, 0.004 * H)), tar, 0)
        m.add(sphere(P_(sx * 0.02, 0.9, stoop + 0.097), 0.0032 * H), eye, 0)
    m.add(ellipsoid(P_(0, 0.857, stoop + 0.098), (0.014 * H, 0.011 * H, 0.004 * H)), tar, 0)
    # Black corrosion running down the body and limbs
    rng = np.random.default_rng(6)
    for _ in range(8):
        x = rng.uniform(-0.07, 0.07)
        y0 = rng.uniform(0.5, 0.76)
        z = 0.048 + stoop * (y0 - 0.4)
        m.add(cone(P_(x, y0, z), P_(x * 1.03, y0 - rng.uniform(0.04, 0.09), z + 0.003),
                   0.002 * H, 0.004 * H), tar, 0.012)
    for sx in (-1, 1):
        m.add(cone(P_(sx * 0.13, 0.36, stoop + 0.07), P_(sx * 0.132, 0.2, stoop + 0.075), 0.004 * H, 0.002 * H), tar, 0.004)
    m.add(cone(P_(0.01, 0.84, stoop + 0.09), P_(0.012, 0.77, stoop + 0.095), 0.004 * H, 0.006 * H), tar, 0.006)

    def ground(pg):
        d = length(pg[:, [0, 2]] / V(1.0, 0.75))
        g = fbm(pg * 7, 3, 12)
        a = smoothstep(0.36, 0.24, d + (g - 0.5) * 0.15)
        return np.broadcast_to(V(0.02, 0.017, 0.014), pg.shape).copy(), a, a * 1.3
    m.ground = ground
    return m

# ---------------------------------------------------------------- SCP-096

def scp096():
    """About 2.4 m tall and starved: long thin legs, a narrow caved-in torso with every rib
    showing, grossly overlong arms hanging past the knees, huge long-fingered hands reddened
    at the tips, and a small head whose jaw hangs open far too wide."""
    m = Model()
    H = 1.45

    def P_(x, y, z=0.0):
        return (x * H, y * H, z * H)

    def skin_tex(p, n, a):
        g = fbm(p * 22, 3, 96)
        blot = smoothstep(0.55, 0.78, fbm(p * 7, 3, 97))
        a = a * (0.9 + 0.16 * g)[:, None]
        a = mix(a, a * np.asarray([0.88, 0.8, 0.8], np.float32), (blot * 0.6)[:, None])
        # Raw, reddened hands and fingertips
        red = smoothstep(0.34 * H, 0.2 * H, p[:, 1]) * smoothstep(0.08, 0.16, np.abs(p[:, 0]))
        return mix(a, np.asarray([0.72, 0.42, 0.42], np.float32) * (0.8 + 0.3 * g)[:, None], (red * 0.8)[:, None])
    pale = mat((222, 216, 210), spec=0.4, rough=0.36, sss=0.75, tex=skin_tex, bump=(0.2, 70, 98))
    mouth = mat((36, 18, 20), spec=0.7, rough=0.25)
    parts = []
    # Legs: long and thin, bony knees, flat narrow feet
    for sx in (-1, 1):
        ank, knee, hip = P_(sx * 0.054, 0.03, 0.0), P_(sx * 0.06, 0.33, 0.015), P_(sx * 0.066, 0.62, 0)
        parts += [ellipsoid(P_(sx * 0.056, 0.008, 0.035), (0.018 * H, 0.009 * H, 0.05 * H)),
                  cone(ank, knee, 0.011 * H, 0.0145 * H), sphere(knee, 0.016 * H),
                  cone(knee, hip, 0.0145 * H, 0.024 * H)]
    # Upper body leans forward a little (a hunch), head pushed forward
    lean = 0.065
    parts += [ellipsoid(P_(0, 0.645, 0), (0.073 * H, 0.042 * H, 0.037 * H)),                 # small pelvis
              ellipsoid(P_(0, 0.72, -0.005), (0.04 * H, 0.06 * H, 0.027 * H)),            # starved waist
              ellipsoid(P_(0, 0.83, lean * 0.5), (0.085 * H, 0.085 * H, 0.048 * H)),         # rib cage
              ellipsoid(P_(0, 0.895, lean * 0.7), (0.088 * H, 0.028 * H, 0.038 * H)),       # bony, drooping shoulders
              cone(P_(0, 0.9, lean), P_(0, 0.96, lean + 0.02), 0.014 * H, 0.012 * H)]       # thin neck
    hc = P_(0, 1.0, lean + 0.035)
    parts += [ellipsoid(hc, (0.038 * H, 0.047 * H, 0.04 * H))]                               # small skull
    # The jaw: hanging open, long and narrow
    jaw = P_(0, 0.952, lean + 0.05)
    parts += [ellipsoid(jaw, (0.024 * H, 0.04 * H, 0.022 * H))]
    for k, part in enumerate(parts):
        m.add(part, pale, 0.0 if k == 0 else 0.02)

    # Ribs: ridges over the cage, stomach caved in under it
    cage_c = V(*P_(0, 0.83, lean * 0.5))
    cage_r = V(0.086 * H, 0.086 * H, 0.049 * H)

    def ribs(p):
        q = (p - cage_c) / cage_r
        base = (length(q) - 1.0) * 0.045 * H
        band = 0.5 + 0.5 * np.cos(q[:, 1] * 15.0)
        return base - 0.0055 * band * smoothstep(-0.2, 0.4, q[:, 2]) * smoothstep(-0.9, -0.3, q[:, 1])
    m.add(ribs, pale, 0.01)
    # Arms: shoulder, elbow at the hips, wrist below the knees; huge hands, long fingers
    for sx in (-1, 1):
        sh = P_(sx * 0.09, 0.885, lean * 0.6)
        el = P_(sx * 0.14, 0.63, 0.02)
        wr = P_(sx * 0.172, 0.32, 0.03)
        m.add(cone(sh, el, 0.013 * H, 0.0095 * H), pale, 0.015)
        m.add(sphere(el, 0.011 * H), pale, 0.008)
        m.add(cone(el, wr, 0.0095 * H, 0.0078 * H), pale, 0.01)
        palm = P_(sx * 0.182, 0.28, 0.035)
        m.add(ellipsoid(palm, (0.014 * H, 0.034 * H, 0.022 * H)), pale, 0.012)
        for f_ in range(4):
            spread = (f_ - 1.5) * 0.016
            base = (palm[0] + sx * 0.002 * H, palm[1] - 0.028 * H, palm[2] + spread * H)
            mid = (base[0] + sx * (0.008 + abs(spread) * 0.5) * H, base[1] - 0.06 * H, base[2] + spread * 1.2 * H)
            tip = (mid[0] - sx * 0.002 * H, mid[1] - 0.055 * H, mid[2] + spread * 0.6 * H + 0.014 * H)
            m.add(cone(base, mid, 0.0052 * H, 0.0042 * H), pale, 0.004)
            m.add(cone(mid, tip, 0.0042 * H, 0.003 * H), pale, 0.003)
        th_tip = (palm[0] - sx * 0.008 * H, palm[1] - 0.06 * H, palm[2] + 0.03 * H)
        m.add(cone((palm[0], palm[1] - 0.01 * H, palm[2] + 0.015 * H), th_tip, 0.0045 * H, 0.003 * H), pale, 0.003)
    # Open mouth cavity and small dark eye sockets
    m.add(ellipsoid(P_(0, 0.948, lean + 0.07), (0.011 * H, 0.03 * H, 0.008 * H)), mouth, 0)
    for sx in (-1, 1):
        m.add(ellipsoid(P_(sx * 0.013, 1.006, lean + 0.068), (0.0055 * H, 0.004 * H, 0.003 * H)), mouth, 0)
    return m

# ---------------------------------------------------------------- SCP-049

def scp049():
    """A tall figure in the dress of a plague doctor: a heavy coarse black robe flaring into
    deep folds and a ragged hem, a draped shoulder cape, a deep hood, a long pale porcelain beak
    mask with brass-rimmed glass eyes, black leather gloves, a belt, a doctor's bag at its side."""
    m = Model()
    H = 1.14

    def P_(x, y, z=0.0):
        return (x * H, y * H, z * H)

    def ang(p):
        return np.arctan2(p[:, 0], p[:, 2] + 1e-4)

    def robe_tex(p, n, a):
        g = fbm(p * 14, 3, 491)
        fold = 0.5 + 0.5 * np.cos(ang(p) * 9 + fbm(p * 3, 2, 492) * 3)
        dust = smoothstep(0.25 * H, 0.0, p[:, 1])
        a = a * (0.88 + 0.2 * g)[:, None] * (0.75 + 0.4 * fold)[:, None]
        return mix(a, np.asarray([0.2, 0.18, 0.16], np.float32), (dust * 0.5)[:, None])
    robe = mat((19, 18, 19), spec=0.3, rough=0.55, tex=robe_tex, bump=(0.1, 50, 493))
    leather = mat((22, 20, 20), spec=0.8, rough=0.28, tex=skin_tex(0.2, seed=494), bump=(0.2, 90, 495))
    bag_leather = mat((74, 44, 28), spec=0.55, rough=0.35, tex=skin_tex(0.35, seed=496), bump=(0.25, 70, 497))
    brass = mat((196, 156, 76), spec=1.1, rough=0.22, tex=skin_tex(0.2, seed=498))
    glass = mat((26, 34, 38), spec=1.6, rough=0.06)

    def porcelain_tex(p, n, a):
        crack = smoothstep(0.03, 0.0, np.abs(fbm(p * 60, 3, 499) - 0.5))
        aged = smoothstep(0.4, 0.8, fbm(p * 12, 3, 500))
        a = mix(a, a * np.asarray([0.92, 0.86, 0.74], np.float32), (aged * 0.6)[:, None])
        return mix(a, a * 0.55, (crack * 0.7)[:, None])
    porcelain = mat((226, 218, 200), spec=0.75, rough=0.22, tex=porcelain_tex)

    # Robe: a flared cone with deep vertical folds, longer at the back, ragged hem
    body = cone(P_(0, 0.02, -0.005), P_(0, 0.74, 0), 0.21 * H, 0.105 * H)

    def robe_sdf(p):
        d = body(p)
        low = smoothstep(0.72 * H, 0.05 * H, p[:, 1])
        d = d + 0.024 * H * low * np.cos(ang(p) * 9 + fbm(p * 3, 2, 492) * 3)
        hem = p[:, 1] - (0.02 + 0.025 * fbm(p * 9, 2, 501)) * H        # ragged bottom edge
        return np.maximum(d, -hem)
    m.add(robe_sdf, robe)
    m.add(ellipsoid(P_(0, 0.62, 0.0), (0.12 * H, 0.04 * H, 0.08 * H)), leather, 0.004)          # belt
    m.add(box(P_(0, 0.62, 0.083), (0.016 * H, 0.014 * H, 0.004 * H), 0.002 * H), brass, 0)      # buckle
    # Cape over the shoulders, falling to mid-back
    cape = ellipsoid(P_(0, 0.76, -0.005), (0.17 * H, 0.09 * H, 0.105 * H))
    m.add(lambda p: np.maximum(cape(p) + 0.006 * H * np.cos(ang(p) * 12), P_(0, 0.66, 0)[1] - p[:, 1]),
          robe, 0.02)
    # Hood with a deep shadowed opening, head tipped forward a little
    hc = P_(0, 0.9, 0.012)
    hood = ellipsoid(hc, (0.075 * H, 0.085 * H, 0.08 * H))
    opening = ellipsoid(P_(0, 0.885, 0.07), (0.05 * H, 0.06 * H, 0.05 * H))
    m.add(lambda p: np.maximum(hood(p), -opening(p)), robe, 0.03)
    m.add(ellipsoid(P_(0, 0.885, 0.035), (0.05 * H, 0.06 * H, 0.04 * H)), mat((10, 9, 9), spec=0.1, rough=0.9), 0)
    # The mask: face plate and a long beak curving downward
    m.add(ellipsoid(P_(0, 0.895, 0.06), (0.048 * H, 0.055 * H, 0.032 * H)), porcelain, 0)
    beak_a, beak_b, beak_c = P_(0, 0.872, 0.08), P_(0, 0.82, 0.18), P_(0, 0.76, 0.23)
    m.add(cone(beak_a, beak_b, 0.028 * H, 0.013 * H), porcelain, 0.01)
    m.add(cone(beak_b, beak_c, 0.012 * H, 0.003 * H), porcelain, 0.008)
    for sx in (-1, 1):
        lens = P_(sx * 0.023, 0.907, 0.089)
        m.add(torus(lens, 0.014 * H, 0.004 * H, axis=2), brass, 0)
        m.add(sphere(lens, 0.012 * H), glass, 0)
    # Arms in wide sleeves; left hand at the belt, right hand holding the bag down at the side
    for sx in (-1, 1):
        sh = P_(sx * 0.13, 0.75, 0)
        if sx < 0:
            el, hand = P_(-0.16, 0.6, 0.06), P_(-0.06, 0.62, 0.1)
        else:
            el, hand = P_(0.17, 0.55, 0.02), P_(0.19, 0.4, 0.03)
        m.add(cone(sh, el, 0.042 * H, 0.04 * H), robe, 0.02)
        m.add(cone(el, hand, 0.04 * H, 0.05 * H), robe, 0.01)                  # flared sleeve
        m.add(ellipsoid(hand, (0.022 * H, 0.03 * H, 0.022 * H)), leather, 0.006)
    # The bag, hanging from the right hand
    bag = P_(0.2, 0.3, 0.035)
    m.add(box(bag, (0.06 * H, 0.05 * H, 0.03 * H), 0.012 * H), bag_leather, 0)
    m.add(torus(P_(0.2, 0.36, 0.035), 0.028 * H, 0.004 * H, axis=2), bag_leather, 0)
    m.add(box(P_(0.2, 0.33, 0.066), (0.012 * H, 0.008 * H, 0.003 * H), 0.002 * H), brass, 0)
    return m

# ---------------------------------------------------------------- SCP-914

def text_decal(lines, size=(256, 128), bg=(228, 214, 200), fg=(40, 36, 34), font_px=48, dial=False):
    """Renders an engraved plate (text on worn cream enamel) to an RGB float image."""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", font_px)
        small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(font_px * 0.42))
    except OSError:
        font = small = ImageFont.load_default()
    w, h = size
    d.rectangle([3, 3, w - 4, h - 4], outline=(150, 136, 124), width=4)
    if dial:
        cx, cy = w // 2, int(h * 0.44)
        labels = [("ROUGH", -170), ("COARSE", -125), ("1:1", -90), ("FINE", -55), ("VERY FINE", -10)]
        for text, ang in labels:
            a = np.radians(ang)
            x0, y0 = cx + np.cos(a) * w * 0.11, cy + np.sin(a) * w * 0.11
            x1, y1 = cx + np.cos(a) * w * 0.17, cy + np.sin(a) * w * 0.17
            d.line([x0, y0, x1, y1], fill=fg, width=3)
            tx, ty = cx + np.cos(a) * w * 0.3, cy + np.sin(a) * w * 0.27
            bb = d.textbbox((0, 0), text, font=small)
            d.text((tx - (bb[2] - bb[0]) / 2, ty - (bb[3] - bb[1]) / 2), text, fill=fg, font=small)
    else:
        bb = d.textbbox((0, 0), lines, font=font)
        d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), lines, fill=fg, font=font)
    a = np.asarray(img, np.float32) / 255.0
    # Wear: grime toward the edges and speckles
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) / min(w, h)
    rng = np.random.default_rng(len(str(lines)) + (7 if dial else 0))
    speck = rng.random((h, w)) < 0.02
    a = a * (0.8 + 0.2 * np.clip(edge * 6, 0, 1))[..., None]
    a[speck] *= 0.7
    return a


def decal_tex(img, x0, x1, y0, y1, base_tex=None):
    """Projects an image onto front-facing surfaces inside the rectangle x0..x1, y0..y1."""
    h, w = img.shape[:2]

    def tex(p, n, a):
        if base_tex is not None:
            a = base_tex(p, n, a)
        u = (p[:, 0] - x0) / (x1 - x0)
        v = (y1 - p[:, 1]) / (y1 - y0)
        inside = (u >= 0) & (u < 1) & (v >= 0) & (v < 1) & (n[:, 2] > 0.6)
        iu = np.clip((u * w).astype(int), 0, w - 1)
        iv = np.clip((v * h).astype(int), 0, h - 1)
        return np.where(inside[:, None], img[iv, iu], a)
    return tex


def scp914():
    """The large clockwork refinery: an Intake booth and an Output booth with open doorways,
    joined by heavy conduits (with their enamel name plates) to a central housing in a
    steel frame, where a panel holds the five-position dial and the key."""
    m = Model()

    def worn_metal(p, n, a):
        g = fbm(p * V(6, 6, 6), 4, 201)
        scratch = smoothstep(0.62, 0.75, fbm(p * V(40, 3, 40), 3, 202)) * 0.5 \
            + smoothstep(0.66, 0.8, fbm(p * V(3, 40, 40), 3, 203)) * 0.5
        dirt = smoothstep(0.5, 0.8, fbm(p * 2.5, 3, 204)) * smoothstep(0.5, 0.0, p[:, 1])
        a = a * (0.75 + 0.35 * g)[:, None]
        a = mix(a, a * 1.55 + 0.05, (scratch * 0.55)[:, None])
        return mix(a, a * np.asarray([0.55, 0.5, 0.44], np.float32), (dirt * 0.7)[:, None])
    steel = mat((84, 80, 74), spec=0.6, rough=0.38, tex=worn_metal, bump=(0.12, 24, 205))
    dark = mat((40, 38, 36), spec=0.45, rough=0.45, tex=worn_metal)
    cream = (228, 214, 200)

    # Booths: tall boxes with a sloping roof, grooves and a dark open doorway
    for sx in (-1, 1):
        bx = sx * 1.9
        body = box((bx, 0.5, 0.0), (0.6, 0.5, 0.55), 0.015)
        door = box((bx - sx * 0.2, 0.42, 0.56), (0.16, 0.4, 0.12), 0.0)
        m.add(lambda p, body=body, door=door: np.maximum(body(p), -door(p)), steel)
        roof = box((bx, 1.04, 0.0), (0.6, 0.06, 0.55), 0.01, R=rot_z(sx * 0.12))
        m.add(roof, steel, 0)
        m.add(box((bx, 0.88, 0.555), (0.6, 0.008, 0.01), 0.0), dark, 0)        # grooves
        m.add(box((bx, 0.74, 0.555), (0.6, 0.008, 0.01), 0.0), dark, 0)
        m.add(box((bx - sx * 0.2, 0.42, 0.44), (0.15, 0.39, 0.01), 0.0),
              mat((14, 13, 12), spec=0.1, rough=0.9), 0)                          # the dark inside
    # Conduits with enamel plates
    for sx, label in ((-1, "INTAKE"), (1, "OUTPUT")):
        cx = sx * 0.95
        plate = text_decal(label, (256, 112), cream, font_px=52)
        m.add(cylinder((cx, 0.62, 0.0), 0.24, 0.42, axis=0, rr=0.02), steel, 0)
        m.add(cylinder((sx * 1.33, 0.62, 0.0), 0.27, 0.03, axis=0, rr=0.01), dark, 0)       # flange
        m.add(cylinder((sx * 0.57, 0.62, 0.0), 0.27, 0.03, axis=0, rr=0.01), dark, 0)
        m.add(box((cx, 0.63, 0.235), (0.22, 0.095, 0.012), 0.008),
              mat(cream, spec=0.5, rough=0.35, tex=decal_tex(plate, cx - 0.22, cx + 0.22, 0.535, 0.725)), 0)
        # Rail under the conduit, standing on three legs
        m.add(box((cx, 0.34, 0.05), (0.45, 0.035, 0.12), 0.006), steel, 0)
        for lx in (-0.3, 0.0, 0.3):
            m.add(box((cx + lx, 0.15, 0.05), (0.04, 0.16, 0.04), 0.005), steel, 0)
    # Central housing in a steel frame with ladder-like cross bars
    m.add(box((0, 0.55, -0.05), (0.42, 0.55, 0.38), 0.01), steel, 0)
    m.add(box((0, 1.12, -0.05), (0.46, 0.03, 0.42), 0.006), steel, 0)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.add(box((sx * 0.5, 0.6, -0.05 + sz * 0.4), (0.04, 0.6, 0.04), 0.005), steel, 0)
        for y in (0.25, 0.5, 0.75, 0.98):
            m.add(box((sx * 0.5, y, 0.35), (0.045, 0.018, 0.02), 0.004), dark, 0)
        m.add(cone((sx * 0.46, 0.1, 0.33), (sx * 0.43, 0.95, 0.33), 0.012, 0.012), dark, 0)   # diagonal braces
    # Front panel with the dial plate, knob and key
    m.add(box((0, 0.52, 0.36), (0.26, 0.5, 0.04), 0.01), steel, 0)
    dial = text_decal("", (320, 300), cream, font_px=52, dial=True)
    m.add(box((0, 0.6, 0.405), (0.21, 0.19, 0.008), 0.006),
          mat(cream, spec=0.5, rough=0.35, tex=decal_tex(dial, -0.21, 0.21, 0.41, 0.79)), 0)
    m.add(cylinder((0, 0.65, 0.43), 0.04, 0.025, axis=2, rr=0.006), dark, 0)
    m.add(box((0, 0.65, 0.455), (0.01, 0.032, 0.006), 0.002), mat((210, 206, 196), spec=0.9, rough=0.2), 0)
    m.add(cylinder((0, 0.5, 0.42), 0.02, 0.015, axis=2), mat((20, 20, 20), spec=0.6, rough=0.3), 0)

    def ground(pg):
        d = np.maximum(np.abs(pg[:, 0]) / 2.6, np.abs(pg[:, 2]) / 0.75)
        a = smoothstep(1.05, 0.9, d) * 0.3
        return np.broadcast_to(V(0.1, 0.09, 0.08), pg.shape).copy(), a, a * 0.2
    m.ground = ground
    return m


# ---------------------------------------------------------------- SCP-131

def scp131():
    """Two teardrop-shaped creatures about knee height, one orange and one blue, each with a
    single huge glossy eye and a small wheel under its body. They lean toward each other,
    curious. Hard, slightly glossy skin with fine mottling."""
    m = Model()

    def shell_tex(seed):
        def tex(p, n, a):
            g = fbm(p * 30, 3, seed)
            spots = smoothstep(0.68, 0.78, fbm(p * 18, 2, seed + 1))
            return a * (0.88 + 0.2 * g)[:, None] * (1 - 0.18 * spots)[:, None]
        return tex

    def eye_tex(c, look, iris):
        c, look = V(*c), normalize(V(*look))

        def tex(p, n, a):
            q = normalize(p - c)
            dd = np.arccos(clamp(q @ look, -1, 1))
            veins = smoothstep(0.75, 0.85, fbm(p * 140, 2, 31)) * smoothstep(0.7, 1.3, dd)
            a = mix(a, V(0.75, 0.25, 0.25), (veins * 0.6)[:, None])
            ring = 0.6 + 0.5 * np.cos(np.arctan2(q[:, 0], q[:, 1]) * 22) * 0.15
            ir = np.asarray(iris, np.float32) / 255.0 * (0.55 + 0.7 * smoothstep(0.0, 0.5, dd))[:, None] * ring[:, None]
            a = np.where((dd < 0.52)[:, None], ir, a)
            a = np.where((dd < 0.5)[:, None] & (dd > 0.47)[:, None], ir * 0.4, a)     # dark limbal ring
            return np.where((dd < 0.22)[:, None], 0.015, a)
        return tex
    for cx, col, iris, s_, lean in [(-0.19, (236, 132, 36), (120, 76, 26), 1.0, 0.18),
                                     (0.19, (58, 120, 206), (36, 70, 128), 0.92, -0.2)]:
        # Teardrop: round belly, the tip curling up and back, leaning toward the other one
        tip = (cx - lean * 0.6 * s_, 0.42 * s_, -0.06 * s_)
        m.add(cone((cx, 0.13 * s_, 0.0), tip, 0.12 * s_, 0.008), mat(col, spec=0.95, rough=0.22, tex=shell_tex(80 + int(cx * 100))), 0)
        m.add(ellipsoid((cx, 0.12 * s_, 0.0), (0.125 * s_, 0.1 * s_, 0.12 * s_)),
              mat(col, spec=0.95, rough=0.22, tex=shell_tex(80 + int(cx * 100))), 0.04)
        m.add(torus((cx, 0.028, 0.02), 0.03 * s_, 0.024 * s_, axis=0), mat((34, 34, 38), spec=0.5, rough=0.35), 0)
        m.add(cylinder((cx, 0.028, 0.02), 0.012 * s_, 0.028 * s_, axis=0), mat((150, 150, 156), spec=0.9, rough=0.2), 0)
        ec = (cx + lean * 0.12, 0.155 * s_, 0.085 * s_)
        look = (lean * 0.8, 0.15, 1.0)
        m.add(sphere(ec, 0.068 * s_), mat((244, 242, 236), spec=1.6, rough=0.06,
                                           tex=eye_tex(ec, look, iris)), 0)
        # Lids: a rim of skin around the eye
        m.add(torus(ec, 0.066 * s_, 0.011 * s_, axis=2), mat(col, spec=0.9, rough=0.25, tex=shell_tex(90)), 0.01)
    return m


# ---------------------------------------------------------------- SCP-999

def scp999():
    """A big orange slime, translucent and glossy, sagging into a puddle-like base, with two
    stubby pseudopods raised for a hug. Bubbles and a warm glow inside; two shiny eyes and a wide grin."""
    m = Model()

    def face(p, n, a):
        a = a * (0.92 + 0.14 * fbm(p * 10, 2, 91))[:, None]
        core = smoothstep(0.32, 0.05, length((p - V(0, 0.2, 0.05)) / V(1.2, 1.0, 1.0)))
        a = mix(a, V(0.98, 0.5, 0.12), (core * 0.4)[:, None])                         # warm inner glow
        bub = smoothstep(0.88, 0.92, vnoise(p * 30, 92)) * (n[:, 2] > -0.2)
        a = mix(a, V(0.98, 0.62, 0.3), (bub * 0.45)[:, None])
        q = p - V(0, 0.26, 0.24)
        smile = (np.abs(length(q[:, :2] / V(1.3, 1.0)) - 0.062) < 0.008) & (q[:, 1] < -0.025)
        blush = (length(p - V(-0.15, 0.25, 0.21)) < 0.04) | (length(p - V(0.15, 0.25, 0.21)) < 0.04)
        a = np.where(blush[:, None], mix(a, V(0.95, 0.3, 0.2), 0.35), a)
        return np.where(smile[:, None], V(0.25, 0.06, 0.02), a)
    goo = mat((214, 80, 10), spec=1.5, rough=0.1, sss=1.0, tex=face)
    m.add(ellipsoid((0, 0.08, 0.0), (0.4, 0.09, 0.32)), goo)                                  # sagging base
    m.add(ellipsoid((0, 0.2, 0.02), (0.29, 0.18, 0.25)), goo, 0.1)                            # body
    m.add(sphere((0, 0.31, 0.03), 0.16), goo, 0.1)                                            # top
    m.add(sphere((-0.24, 0.09, 0.16), 0.07), goo, 0.07)                                       # drips
    m.add(sphere((0.27, 0.07, 0.12), 0.06), goo, 0.07)
    # Two stubby pseudopods raised up and out, asking for a hug
    for sx in (-1, 1):
        m.add(cone((sx * 0.2, 0.24, 0.05), (sx * 0.34, 0.4, 0.08), 0.068, 0.036), goo, 0.06)
        m.add(sphere((sx * 0.355, 0.42, 0.085), 0.04), goo, 0.02)
    eye = mat((20, 8, 4), spec=1.8, rough=0.05)
    for sx in (-1, 1):
        m.add(ellipsoid((sx * 0.07, 0.33, 0.175), (0.024, 0.032, 0.012)), eye, 0)

    def ground(pg):
        d = length(pg[:, [0, 2]] / V(1.0, 0.8))
        a = smoothstep(0.5, 0.36, d) * 0.45
        return np.broadcast_to(V(0.75, 0.33, 0.05), pg.shape).copy(), a, a * 1.0     # wet orange sheen
    m.ground = ground
    return m


# ---------------------------------------------------------------- SCP-500

def scp500():
    """A small amber pill bottle on a steel plinth inside a glass display case. Red pills show
    through the bottle; a white cap; a brass plate on the plinth."""
    m = Model()
    steel = mat((118, 122, 128), spec=0.9, rough=0.25, tex=skin_tex(0.1, seed=101), bump=(0.08, 40, 102))
    m.add(box((0, 0.17, 0), (0.15, 0.17, 0.13), 0.012), steel)
    m.add(box((0, 0.345, 0), (0.18, 0.012, 0.16), 0.006), steel, 0)
    m.add(box((0, 0.008, 0), (0.17, 0.008, 0.15), 0.004), steel, 0)

    def plate(p, n, a):
        txt = (np.abs(p[:, 1] - 0.205) < 0.004) & (np.abs(p[:, 0]) < 0.04)
        return np.where(txt[:, None], 0.15, a)
    m.add(box((0, 0.2, 0.132), (0.06, 0.022, 0.004), 0.002), mat((206, 172, 84), spec=1.0, rough=0.25, tex=plate), 0)

    def amber(p, n, a):
        c = p - V(0, 0.43, 0)
        pills = (vnoise(p * 75, 3) > 0.66) & (c[:, 1] < 0.04)
        label = (np.abs(c[:, 1] + 0.005) < 0.03) & (n[:, 2] > 0.1)
        a = np.where(pills[:, None], V(0.62, 0.06, 0.05), a)
        a = np.where(label[:, None], V(0.93, 0.92, 0.88), a)
        cross = label & (((np.abs(c[:, 0]) < 0.004) & (np.abs(c[:, 1] + 0.005) < 0.016))
                         | ((np.abs(c[:, 1] + 0.005) < 0.004) & (np.abs(c[:, 0]) < 0.016)))
        return np.where(cross[:, None], V(0.7, 0.06, 0.05), a)
    m.add(cylinder((0, 0.43, 0.0), 0.058, 0.07, axis=1, rr=0.012), mat((196, 104, 22), spec=1.6, rough=0.08, sss=0.6, tex=amber), 0)
    m.add(cylinder((0, 0.515, 0.0), 0.06, 0.018, axis=1, rr=0.006), mat((240, 240, 236), spec=0.5, rough=0.35,
                                                                        bump=(0.3, 300, 103)), 0)
    for x, z in [(0.09, 0.05), (-0.08, 0.06)]:                       # two loose pills on the plinth
        m.add(ellipsoid((x, 0.362, z), (0.012, 0.007, 0.008)), mat((176, 20, 18), spec=1.2, rough=0.15), 0)

    def overlay(ro, rd, t, obj):
        lo, hi = V(-0.165, 0.357, -0.145), V(0.165, 0.68, 0.145)
        inv = 1.0 / np.where(np.abs(rd) < 1e-6, 1e-6, rd)
        t0 = (lo - ro) * inv
        t1 = (hi - ro) * inv
        tn = np.max(np.minimum(t0, t1), axis=-1)
        tf = np.min(np.maximum(t0, t1), axis=-1)
        hitb = (tn < tf) & (tn > 0) & (~obj | (tn < t))
        p = ro + rd * tn[:, None]
        e = 0.005
        nx = np.minimum(np.abs(p[:, 0] - lo[0]), np.abs(p[:, 0] - hi[0])) < e
        ny = np.minimum(np.abs(p[:, 1] - lo[1]), np.abs(p[:, 1] - hi[1])) < e
        nz = np.minimum(np.abs(p[:, 2] - lo[2]), np.abs(p[:, 2] - hi[2])) < e
        edges = ((nx & ny) | (nx & nz) | (ny & nz)) & hitb
        streak = hitb & (np.abs((p[:, 0] + p[:, 1] * 0.7) - 0.16) < 0.02)
        streak2 = hitb & (np.abs((p[:, 0] + p[:, 1] * 0.7) - 0.22) < 0.007)
        rgba = np.zeros((len(ro), 4), np.float32)
        rgba[hitb] = [0.78, 0.88, 0.92, 0.1]
        rgba[streak | streak2] = [1, 1, 1, 0.3]
        rgba[edges] = [0.82, 0.9, 0.94, 0.8]
        return rgba
    m.overlay = overlay
    return m


# ---------------------------------------------------------------- unknown

def unknown():
    """Sealed Foundation transport crate: steel-framed plywood, hazard band, warning label."""
    m = Model()

    def ply(p, n, a):
        a = a * (0.8 + 0.4 * fbm(p * V(4, 50, 4), 3, 111))[:, None]
        stripe = (np.abs(p[:, 1] - 0.1) < 0.035) & (n[:, 2] > 0.5)
        hz = np.floor((p[:, 0] + p[:, 1]) / 0.05) % 2 == 0
        a = np.where((stripe & hz)[:, None], V(0.9, 0.72, 0.12), np.where(stripe[:, None], V(0.08, 0.08, 0.08), a))
        lab = (np.abs(p[:, 0]) < 0.11) & (np.abs(p[:, 1] - 0.34) < 0.08) & (n[:, 2] > 0.5)
        tri = lab & (p[:, 1] - 0.29 < 0.1 - np.abs(p[:, 0]) * 1.6) & (p[:, 1] > 0.29)
        a = np.where(lab[:, None], V(0.92, 0.9, 0.85), a)
        return np.where(tri[:, None], V(0.75, 0.12, 0.08), a)
    wood = mat((150, 120, 80), spec=0.15, rough=0.7, tex=ply)
    steel = mat((70, 74, 70), spec=0.7, rough=0.35, tex=skin_tex(0.2, seed=112))
    m.add(box((0, 0.24, 0), (0.3, 0.24, 0.22), 0.01), wood)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.add(box((sx * 0.29, 0.24, sz * 0.21), (0.022, 0.245, 0.022), 0.006), steel, 0)
    for y in (0.015, 0.465):
        m.add(box((0, y, 0.21), (0.3, 0.018, 0.022), 0.006), steel, 0)
    return m


# ---------------------------------------------------------------- SCP-682

def scp682():
    """Our own SCP-682: a huge, heavy reptile on four splayed legs, low to the ground. A long
    head with the jaw hanging open and rows of uneven teeth; small orange eyes; a ridge of
    bony plates down the spine; a thick tail curling round. The dark olive hide is
    covered in scars and raw, half-regrown patches where acid has eaten into it."""
    m = Model()

    def hide(p, n, a):
        g = fbm(p * 14, 4, 682)
        scale = vnoise(p * 95, 683)
        a = a * (0.72 + 0.5 * g)[:, None] * (0.85 + 0.25 * scale)[:, None]
        belly = smoothstep(0.0, -0.6, n[:, 1]) * smoothstep(0.24, 0.1, p[:, 1])
        a = mix(a, V(0.42, 0.38, 0.26), (belly * 0.6)[:, None])
        # Acid burns: raw pink-red flesh with pale crusted edges
        burn = fbm(p * 6, 3, 684)
        raw = smoothstep(0.68, 0.73, burn)
        rim = smoothstep(0.62, 0.67, burn) * (1 - raw)
        a = mix(a, V(0.4, 0.34, 0.28), (rim * 0.6)[:, None])
        a = mix(a, V(0.36, 0.12, 0.1) * (0.8 + 0.4 * g)[:, None], (raw * 0.85)[:, None])
        # Long scars
        sc = smoothstep(0.035, 0.0, np.abs(fbm(p * V(3, 9, 3), 2, 685) - 0.5)) * smoothstep(0.15, 0.4, p[:, 1])
        return mix(a, V(0.4, 0.34, 0.28), (sc * 0.4)[:, None])
    skin = mat((40, 40, 28), spec=0.35, rough=0.5, sss=0.15, tex=hide, bump=(0.55, 70, 686))
    bone = mat((150, 136, 104), spec=0.5, rough=0.4, tex=skin_tex(0.4, seed=687), bump=(0.2, 60, 688))
    maw = mat((60, 16, 16), spec=1.0, rough=0.25)
    eye = mat((250, 140, 30), spec=2.0, rough=0.05, sss=1.0)

    def scaly(f, seed):
        return displaced(f, 0.012, 9, seed)
    # Body: deep chest, heavy hips, belly sagging toward the floor
    m.add(scaly(ellipsoid((0.05, 0.3, 0.0), (0.36, 0.17, 0.19)), 690), skin)
    m.add(scaly(ellipsoid((-0.2, 0.36, 0.02), (0.25, 0.23, 0.22)), 691), skin, 0.08)
    m.add(scaly(ellipsoid((0.32, 0.29, -0.01), (0.19, 0.16, 0.17)), 692), skin, 0.08)
    # Neck and the long head, jaw hanging open
    m.add(scaly(cone((-0.34, 0.35, 0.03), (-0.5, 0.31, 0.07), 0.14, 0.1), 693), skin, 0.06)
    m.add(scaly(ellipsoid((-0.59, 0.31, 0.08), (0.14, 0.088, 0.1)), 694), skin, 0.05)
    m.add(scaly(cone((-0.62, 0.3, 0.09), (-0.84, 0.25, 0.11), 0.08, 0.05), 695), skin, 0.03)
    m.add(scaly(cone((-0.57, 0.22, 0.09), (-0.78, 0.11, 0.13), 0.056, 0.034), 696), skin, 0.03)
    m.add(ellipsoid((-0.7, 0.2, 0.11), (0.09, 0.035, 0.035)), maw, 0.02)                  # inside of the mouth
    for k in range(7):                                                                       # uneven teeth
        t = k / 6.0
        ux, uy, uz = -0.64 - 0.17 * t, 0.245 - 0.045 * t, 0.12 + 0.02 * t
        m.add(cone((ux, uy, uz), (ux - 0.004, uy - 0.03 - 0.01 * (k % 2), uz + 0.004), 0.008, 0.001), bone, 0)
        lx, ly, lz = -0.62 - 0.15 * t, 0.2 - 0.06 * t, 0.12 + 0.03 * t
        m.add(cone((lx, ly, lz), (lx + 0.003, ly + 0.026 + 0.008 * (k % 3 == 0), lz), 0.007, 0.001), bone, 0)
    m.add(sphere((-0.63, 0.34, 0.15), 0.017), eye, 0)
    m.add(scaly(ellipsoid((-0.62, 0.36, 0.13), (0.035, 0.014, 0.03)), 697), skin, 0.01)         # heavy brow
    # Legs: thick, splayed out to the sides, clawed feet
    for x0, sh_y, r0 in ((-0.22, 0.34, 0.105), (0.33, 0.29, 0.115)):
        for sz in (-1, 1):
            sh = (x0, sh_y, sz * 0.16)
            el = (x0 + (0.06 if x0 > 0 else -0.04), 0.17, sz * 0.31)
            ft = (x0 + (0.02 if x0 > 0 else -0.07), 0.035, sz * 0.32)
            m.add(scaly(cone(sh, el, r0, r0 * 0.75), 700 + int(x0 * 10) + sz), skin, 0.05)
            m.add(scaly(cone(el, ft, r0 * 0.75, r0 * 0.6), 702 + int(x0 * 10) + sz), skin, 0.03)
            m.add(scaly(ellipsoid((ft[0] - 0.02, 0.025, ft[2] + sz * 0.02), (0.075, 0.03, 0.06)), 704), skin, 0.03)
            for c in range(3):
                cx = ft[0] - 0.09
                cz = ft[2] + sz * 0.02 + (c - 1) * 0.035
                m.add(cone((cx + 0.02, 0.03, cz), (cx - 0.035, 0.006, cz + (c - 1) * 0.01), 0.013, 0.002), bone, 0)
    # Tail: thick at the root, curling round toward the camera
    pts = [(0.45, 0.27, 0.0), (0.66, 0.2, -0.06), (0.83, 0.12, 0.02), (0.88, 0.07, 0.17), (0.8, 0.045, 0.3),
           (0.66, 0.035, 0.36)]
    rads = [0.13, 0.1, 0.075, 0.055, 0.035, 0.018]
    for i in range(len(pts) - 1):
        m.add(scaly(cone(pts[i], pts[i + 1], rads[i], rads[i + 1]), 710 + i), skin, 0.05)
    # Bony plates down the spine, biggest over the shoulders
    for k in range(13):
        t = k / 12.0
        x = -0.46 + 1.0 * t
        y = float(np.interp(x, [-0.46, -0.2, 0.05, 0.32, 0.54], [0.45, 0.58, 0.47, 0.44, 0.36])) - 0.025
        h = 0.1 * (1.0 - 0.6 * t) + 0.035
        m.add(cone((x, y - 0.03, 0.0), (x + 0.025, y + h, -0.01), 0.042 * (1.1 - 0.5 * t), 0.006), bone, 0.015)

    def ground(pg):
        d = length(pg[:, [0, 2]] / V(1.2, 0.6))
        g = fbm(pg * 7, 3, 720)
        a = smoothstep(0.75, 0.45, d + (g - 0.5) * 0.3) * 0.7
        col = mix(V(0.24, 0.26, 0.08), V(0.1, 0.11, 0.04), g[:, None])           # acid residue
        scorch = smoothstep(0.6, 0.8, vnoise(pg * 30, 721)) * smoothstep(0.8, 0.5, d)
        col = mix(col, V(0.05, 0.05, 0.04), scorch[:, None])
        return col, np.maximum(a, scorch * 0.6), a * 0.8
    m.ground = ground
    return m


# ---------------------------------------------------------------- SCP-529

def scp529():
    """Josie: a grey tabby cat, front half only. Halfway along the body it simply stops,
    smooth and furred over, with nothing behind it. Walking along, head turned to look up
    at the viewer: green eyes, pink nose, striped fur, white chin and paws."""
    m = Model()

    def tabby(p, n, a):
        g = fbm(p * 40, 3, 529)
        a = a * (0.85 + 0.3 * g)[:, None]
        stripe = smoothstep(0.7, 0.85, np.sin(p[:, 0] * 160 + p[:, 1] * 40 + 8 * fbm(p * 14, 2, 530)) * 0.5 + 0.5)
        a = mix(a, V(0.16, 0.15, 0.14), (stripe * 0.7)[:, None])
        white = smoothstep(0.06, 0.03, p[:, 1]) + smoothstep(0.02, 0.0, length((p - V(-0.17, 0.215, 0.075)) / V(1, 1.4, 1)) - 0.03)
        return mix(a, V(0.86, 0.84, 0.8), clamp(white)[:, None])
    fur = mat((104, 100, 94), spec=0.12, rough=0.85, sss=0.2, tex=tabby, bump=(0.35, 140, 531))
    pink = mat((214, 130, 130), spec=0.5, rough=0.3, sss=0.5)

    def eye_tex(p, n, a):
        for cx in (-0.205, -0.148):
            pupil = (np.abs(p[:, 0] - cx) < 0.003) & (np.abs(p[:, 1] - 0.287) < 0.011)
            a = np.where(pupil[:, None], V(0.03, 0.03, 0.02), a)
        return a
    eyes = mat((150, 186, 60), spec=2.0, rough=0.05, tex=eye_tex)

    # Front half of the body: chest and shoulders, cut off cleanly and furred over
    body = ellipsoid((0.0, 0.16, 0.0), (0.15, 0.095, 0.085))
    m.add(lambda p: -smin(-body(p), 0.06 - p[:, 0], 0.03), fur)
    m.add(ellipsoid((-0.1, 0.2, 0.01), (0.07, 0.08, 0.07)), fur, 0.04)                        # shoulders
    for sz, lift in ((-1, 0.0), (1, 0.02)):                                                    # front legs, mid-step
        m.add(cone((-0.1, 0.15, sz * 0.045), (-0.115 - lift, 0.03 + lift, sz * 0.05), 0.026, 0.02), fur, 0.02)
        m.add(ellipsoid((-0.125 - lift, 0.018 + lift, sz * 0.05 + 0.01), (0.026, 0.017, 0.022)), fur, 0.01)
    # Head, turned toward the viewer
    m.add(ellipsoid((-0.175, 0.29, 0.035), (0.068, 0.06, 0.06)), fur, 0.03)
    m.add(ellipsoid((-0.177, 0.252, 0.075), (0.034, 0.026, 0.03)), fur, 0.015)               # muzzle
    for ex in (-0.215, -0.135):                                                               # ears
        m.add(cone((ex, 0.33, 0.03), (ex + (ex + 0.175) * 0.4, 0.385, 0.025), 0.026, 0.003), fur, 0.01)
    m.add(ellipsoid((-0.177, 0.267, 0.104), (0.009, 0.006, 0.006)), pink, 0)                 # nose
    for ex in (-0.205, -0.148):
        m.add(ellipsoid((ex, 0.287, 0.085), (0.014, 0.012, 0.008)), eyes, 0)

    def ground(pg):
        d = length((pg[:, [0, 2]] - V(-0.05, 0.0)) / V(1.0, 0.7))
        a = smoothstep(0.22, 0.1, d) * 0.0
        return np.zeros_like(pg), a, a
    m.ground = ground
    return m


FEET = {"999": 0.78, "682": 0.8}   # 682 is modelled but not in the game at the moment

MODELS = {
    "173": (scp173, 1.15), "106": (scp106, 1.25), "096": (scp096, 1.55), "049": (scp049, 1.3),
    "914": (scp914, 5.6), "131": (scp131, 1.1), "999": (scp999, 1.1), "500": (scp500, 1.1),
    "529": (scp529, 1.0),
    "unknown": (unknown, 1.1),
}

if __name__ == "__main__":
    names = sys.argv[1:] or list(MODELS)
    for n in names:
        t0 = time.time()
        fn, w = MODELS[n]
        # 999's wide puddle base reaches toward the camera, so its ground line sits higher
        # in the frame (containment.gd anchors it at the same fraction)
        render(fn(), out(n), width=w, size=448 if n == "914" else 192, feet=FEET.get(n, 0.93))
        print(n, "%.1fs" % (time.time() - t0))
