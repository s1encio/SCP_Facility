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
                 fbm, vnoise, smoothstep, clamp, mix, length, normalize, rot_x, rot_z)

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
    """A crude cast-concrete figure: big head on a thin neck, arms fused to its sides,
    stubby legs on a rough base, rebar showing, splashed with red and green spray paint."""
    m = Model()
    hc = (0.0, 0.875, 0.012)
    paints = [
        ((hc[0] - 0.034, hc[1] + 0.008, hc[2] + 0.08), 0.024, (36, 124, 58), (1.4, 0.8, 1)),
        ((hc[0] + 0.034, hc[1] + 0.008, hc[2] + 0.08), 0.024, (36, 124, 58), (1.4, 0.8, 1)),
        ((hc[0], hc[1] - 0.05, hc[2] + 0.08), 0.026, (140, 22, 18), (1.8, 0.5, 1)),
        ((-0.035, 0.64, 0.09), 0.05, (140, 22, 18), (0.35, 1.9, 1)),
        ((0.05, 0.55, 0.09), 0.04, (140, 22, 18), (1.9, 0.35, 1)),
        ((0.07, 0.36, 0.08), 0.035, (36, 124, 58), (0.45, 1.7, 1)),
        ((-0.08, 0.22, 0.07), 0.03, (36, 124, 58), (0.45, 1.5, 1)),
        ((0.02, 0.8, 0.06), 0.02, (140, 22, 18), (0.5, 1.4, 1)),
    ]
    concrete = mat((98, 95, 88), spec=0.1, rough=0.9, tex=stone_paint(paints), bump=(0.5, 60, 5))

    def rough(f):
        return displaced(f, 0.007, 18, 3)
    parts = [
        ellipsoid((0, 0.04, 0.01), (0.14, 0.045, 0.1)),                          # rough base slab
        cone((-0.055, 0.06, 0), (-0.065, 0.4, 0), 0.05, 0.07),                    # legs
        cone((0.055, 0.06, 0), (0.065, 0.4, 0), 0.05, 0.07),
        ellipsoid((0, 0.46, 0), (0.125, 0.09, 0.085)),                          # hips
        ellipsoid((0, 0.6, 0), (0.12, 0.15, 0.085)),                            # torso
        ellipsoid((0, 0.71, 0), (0.15, 0.055, 0.08)),                           # shoulders
        cone((-0.14, 0.7, 0.0), (-0.14, 0.44, 0.03), 0.038, 0.032),             # arms against the sides
        cone((0.14, 0.7, 0.0), (0.14, 0.44, 0.03), 0.038, 0.032),
        ellipsoid((-0.138, 0.41, 0.035), (0.03, 0.045, 0.032)),                 # lumpy hands
        ellipsoid((0.138, 0.41, 0.035), (0.03, 0.045, 0.032)),
        cone((0, 0.74, 0), (0, 0.8, 0.005), 0.038, 0.034),                      # neck
        ellipsoid(hc, (0.085, 0.098, 0.085)),                                   # head
    ]
    for k, part in enumerate(parts):
        m.add(rough(part), concrete, 0.0 if k == 0 else 0.03)
    rust = mat((104, 54, 34), spec=0.35, rough=0.5, tex=skin_tex(0.5, seed=7), bump=(0.4, 120, 8))
    for a, b in [((0.07, 0.03, 0.06), (0.17, 0.015, 0.15)), ((-0.06, 0.035, 0.05), (-0.16, 0.05, 0.13)),
                 ((0.1, 0.05, -0.02), (0.2, 0.09, -0.04))]:
        m.add(cone(a, b, 0.006, 0.005), rust, 0)

    def ground(pg):
        d = length(pg[:, [0, 2]] / V(1.0, 0.8))
        g = fbm(pg * 9, 3, 77)
        a = smoothstep(0.32, 0.12, d + (g - 0.5) * 0.2) * 0.85
        col = mix(V(0.3, 0.15, 0.08), V(0.16, 0.07, 0.04), g[:, None])
        return col, a, a * 0.3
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
    """Two small teardrop creatures with one big eye each, rolling on a wheel."""
    m = Model()

    def eye_tex(c, iris):
        c = V(*c)

        def tex(p, n, a):
            q = normalize(p - c)
            look = normalize(V(0.15, 0.1, 1.0))
            dd = np.arccos(clamp(q @ look, -1, 1))
            a = np.where((dd < 0.55)[:, None], np.asarray(iris, np.float32) / 255.0 * (0.7 + 0.6 * dd / 0.55)[:, None], a)
            return np.where((dd < 0.25)[:, None], 0.02, a)
        return tex
    for cx, col, iris, s in [(-0.2, (232, 140, 44), (110, 70, 30), 1.0), (0.2, (64, 130, 214), (40, 70, 120), 0.9)]:
        tear = cone((cx, 0.12 * s, 0), (cx, 0.36 * s, -0.03), 0.13 * s, 0.01)
        shell = mat(col, spec=0.9, rough=0.25, tex=skin_tex(0.06, seed=int(cx * 100) + 80))
        m.add(tear, shell, 0)
        m.add(torus((cx, 0.035, 0), 0.04 * s, 0.03 * s, axis=0), mat((30, 30, 32), spec=0.4, rough=0.4), 0)
        ec = (cx, 0.16 * s, 0.1 * s)
        m.add(sphere(ec, 0.07 * s), mat((240, 240, 234), spec=1.2, rough=0.1, tex=eye_tex(ec, iris)), 0)
    return m


# ---------------------------------------------------------------- SCP-999

def scp999():
    """Large orange gelatinous blob, glossy and slightly translucent, with a happy face."""
    m = Model()

    def face(p, n, a):
        a = a * (0.9 + 0.2 * fbm(p * 12, 2, 91))[:, None]
        e1 = length((p - V(-0.07, 0.3, 0.25)) / V(1, 1.3, 1)) < 0.026
        e2 = length((p - V(0.07, 0.3, 0.25)) / V(1, 1.3, 1)) < 0.026
        q = p - V(0, 0.27, 0.27)
        smile = (np.abs(length(q[:, :2]) - 0.06) < 0.009) & (q[:, 1] < -0.02)
        blush = (length(p - V(-0.15, 0.24, 0.22)) < 0.04) | (length(p - V(0.15, 0.24, 0.22)) < 0.04)
        a = np.where(blush[:, None], mix(a, V(0.95, 0.35, 0.25), 0.4), a)
        return np.where((e1 | e2 | smile)[:, None], 0.03, a)
    goo = mat((246, 128, 26), spec=1.3, rough=0.12, sss=1.0, tex=face)
    m.add(ellipsoid((0, 0.17, 0.02), (0.34, 0.18, 0.28)), goo)
    m.add(sphere((0, 0.27, 0.05), 0.2), goo, 0.12)
    m.add(sphere((-0.18, 0.14, 0.12), 0.1), goo, 0.08)
    m.add(sphere((0.2, 0.12, 0.1), 0.09), goo, 0.08)

    def ground(pg):
        d = length(pg[:, [0, 2]] / V(1.0, 0.8))
        a = smoothstep(0.42, 0.3, d) * 0.4
        return np.broadcast_to(V(0.6, 0.28, 0.05), pg.shape).copy(), a, a * 0.8
    m.ground = ground
    return m


# ---------------------------------------------------------------- SCP-500

def scp500():
    """Amber pill jar on a steel plinth under a glass case."""
    m = Model()
    steel = mat((128, 132, 138), spec=0.9, rough=0.3, tex=skin_tex(0.12, seed=101))
    m.add(box((0, 0.17, 0), (0.17, 0.17, 0.15), 0.01), steel)
    m.add(box((0, 0.35, 0), (0.2, 0.015, 0.18), 0.008), steel, 0)
    m.add(box((0, 0.2, 0.152), (0.06, 0.02, 0.004), 0.002), mat((210, 180, 80), spec=0.8, rough=0.3), 0)

    def amber_tex(p, n, a):
        pills = (vnoise(p * 70, 3) > 0.72) & (n[:, 2] > 0.2)
        label = (np.abs(p[:, 1] - 0.47) < 0.025) & (n[:, 2] > 0)
        cross = label & ((np.abs(p[:, 0]) < 0.004) | (np.abs(p[:, 1] - 0.47) < 0.004)) & (np.abs(p[:, 0]) < 0.02)
        a = np.where(pills[:, None], V(0.55, 0.05, 0.04), a)
        a = np.where(label[:, None], V(0.92, 0.9, 0.85), a)
        return np.where(cross[:, None], V(0.6, 0.05, 0.05), a)
    m.add(cylinder((0, 0.46, 0.0), 0.065, 0.09, axis=1, rr=0.012),
          mat((190, 104, 26), spec=1.2, rough=0.12, sss=0.5, tex=amber_tex), 0)
    m.add(cylinder((0, 0.565, 0.0), 0.07, 0.022, axis=1, rr=0.008), mat((236, 236, 232), spec=0.5, rough=0.35), 0)

    # Glass case: a box drawn as reflections and edges over everything
    def overlay(ro, rd, t, obj):
        lo, hi = V(-0.17, 0.365, -0.15), V(0.17, 0.72, 0.15)
        inv = 1.0 / np.where(np.abs(rd) < 1e-6, 1e-6, rd)
        t0 = (lo - ro) * inv
        t1 = (hi - ro) * inv
        tn = np.max(np.minimum(t0, t1), axis=-1)
        tf = np.min(np.maximum(t0, t1), axis=-1)
        hitb = (tn < tf) & (tn > 0)
        p = ro + rd * tn[:, None]
        e = 0.006
        nearx = np.minimum(np.abs(p[:, 0] - lo[0]), np.abs(p[:, 0] - hi[0])) < e
        neary = np.minimum(np.abs(p[:, 1] - lo[1]), np.abs(p[:, 1] - hi[1])) < e
        nearz = np.minimum(np.abs(p[:, 2] - lo[2]), np.abs(p[:, 2] - hi[2])) < e
        edges = ((nearx & neary) | (nearx & nearz) | (neary & nearz)) & hitb
        streak = hitb & (np.abs((p[:, 0] + p[:, 1] * 0.6) - 0.12) < 0.025)
        rgba = np.zeros((len(ro), 4), np.float32)
        rgba[hitb] = [0.75, 0.85, 0.9, 0.12]
        rgba[streak] = [1, 1, 1, 0.35]
        rgba[edges] = [0.85, 0.92, 0.95, 0.75]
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


MODELS = {
    "173": (scp173, 1.1), "106": (scp106, 1.25), "096": (scp096, 1.55), "049": (scp049, 1.3),
    "914": (scp914, 5.6), "131": (scp131, 1.1), "999": (scp999, 1.1), "500": (scp500, 1.1),
    "unknown": (unknown, 1.1),
}

if __name__ == "__main__":
    names = sys.argv[1:] or list(MODELS)
    for n in names:
        t0 = time.time()
        fn, w = MODELS[n]
        render(fn(), out(n), width=w, size=448 if n == "914" else 192)
        print(n, "%.1fs" % (time.time() - t0))
