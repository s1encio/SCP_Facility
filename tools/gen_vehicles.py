#!/usr/bin/env python3
"""Top-down 3D renders of the big machines (tools/sdf.py), straight from above.

    python3 tools/gen_vehicles.py [helicopter] [mega_generator]

helicopter       assets/fx/helicopter.png: the Ethics Committee's utility helicopter, nose
                 to the right, no main rotor blades (the game spins those). 6.4 tiles across,
                 the rotor mast in the middle of the image.
mega_generator   assets/textures/mega_generator.png: the 3x3 gas turbine plant. The fan
                 openings, stacks and run lamp sit where scripts/world_view.gd animates
                 them (MEGA_FANS, MEGA_EXHAUSTS, MEGA_RUN, in 384 px texture space).

Units are tiles: x right, z down the screen, y up out of the ground.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from sdf import (V, Model, mat, render, sphere, ellipsoid, cone, box, cylinder, torus, displaced,  # noqa: E402
                 fbm, vnoise, smoothstep, clamp, mix, length, smin)

ROOT = os.path.join(os.path.dirname(__file__), "..", "assets")


def grime(base_var=0.15, seed=0, streaks=0.0):
    def tex(p, n, a):
        g = fbm(p * 6, 3, seed)
        a = a * (1 - base_var / 2 + base_var * g)[:, None]
        if streaks > 0:
            s = smoothstep(0.55, 0.8, fbm(p * V(2, 1, 14), 3, seed + 1))
            a = a * (1 - streaks * s)[:, None]
        return a
    return tex


# ---------------------------------------------------------------- helicopter

def helicopter():
    m = Model()

    def paint(p, n, a):
        a = grime(0.12, 31)(p, n, a)
        # White band round the cabin behind the doors, thin red pinstripe
        band = smoothstep(0.04, 0.0, np.abs(p[:, 0] + 0.55) - 0.12)
        a = mix(a, V(0.86, 0.87, 0.86), band[:, None])
        pin = smoothstep(0.015, 0.0, np.abs(p[:, 0] + 0.72) - 0.012)
        a = mix(a, V(0.6, 0.08, 0.06), pin[:, None])
        # Grey walkway panels on the roof, panel seams
        seam = smoothstep(0.012, 0.0, np.abs(np.mod(p[:, 0] + 0.08, 0.42) - 0.21) - 0.2)
        a = a * (1 - 0.25 * seam)[:, None]
        # Soot behind the exhausts
        soot = smoothstep(0.5, 0.0, length((p - V(-1.0, 1.15, 0.0)) / V(1.6, 1.0, 1.4))) * smoothstep(0.9, 1.05, p[:, 1])
        a = mix(a, V(0.05, 0.05, 0.05), (soot * 0.6)[:, None])
        # Cabin windows and the sliding door outline on the flanks
        side = smoothstep(0.38, 0.46, np.abs(p[:, 2])) * smoothstep(0.75, 0.6, p[:, 1])
        win = side * smoothstep(0.03, 0.0, np.abs(p[:, 0] - 0.35) - 0.28) * smoothstep(0.02, 0.0, np.abs(p[:, 1] - 0.62) - 0.12)
        a = mix(a, V(0.07, 0.12, 0.17), win[:, None])
        door = side * (smoothstep(0.012, 0.0, np.abs(p[:, 0] + 0.18) - 0.006) + smoothstep(0.012, 0.0, np.abs(p[:, 0] - 0.78) - 0.006))
        return a * (1 - 0.5 * np.clip(door, 0, 1))[:, None]
    body = mat((36, 44, 62), spec=1.1, rough=0.25, tex=paint, bump=(0.05, 30, 32))
    dark = mat((26, 28, 32), spec=0.6, rough=0.4, tex=grime(0.2, 33))
    metal = mat((150, 152, 156), spec=1.2, rough=0.25)
    exhaust = mat((70, 64, 60), spec=0.7, rough=0.35, tex=grime(0.3, 34))
    glass = mat((40, 70, 96), spec=2.2, rough=0.05)
    red = mat((200, 30, 24), spec=1.0, rough=0.2)

    # Fuselage: cabin, nose, belly, all blended into one smooth hull
    m.add(ellipsoid((0.15, 0.55, 0.0), (1.25, 0.5, 0.56)), body)
    m.add(ellipsoid((1.05, 0.5, 0.0), (0.72, 0.42, 0.48)), body, 0.25)
    m.add(ellipsoid((-0.75, 0.62, 0.0), (0.6, 0.42, 0.44)), body, 0.25)
    # Cockpit glass over the nose
    m.add(ellipsoid((1.22, 0.62, 0.0), (0.5, 0.3, 0.42)), glass, 0.03)
    m.add(box((1.22, 0.92, 0.0), (0.42, 0.012, 0.012), 0.004), dark, 0.0)          # windscreen frame
    # Engine deck with intakes and two exhausts pointing back
    m.add(box((-0.25, 1.02, 0.0), (0.75, 0.12, 0.3), 0.1), body, 0.08)
    for sz in (-1, 1):
        m.add(ellipsoid((0.35, 1.08, sz * 0.22), (0.14, 0.07, 0.07)), dark, 0.02)
        m.add(cone((-0.85, 1.08, sz * 0.18), (-1.12, 1.1, sz * 0.26), 0.075, 0.085), exhaust, 0.02)
        m.add(cylinder((-1.13, 1.1, sz * 0.26), 0.05, 0.03, axis=0), dark, 0.0)
    # Rotor mast and hub (the blades are drawn by the game)
    m.add(cylinder((0.0, 1.3, 0.0), 0.08, 0.16), metal)
    m.add(cylinder((0.0, 1.46, 0.0), 0.2, 0.05), dark, 0.02)
    for k in range(4):
        a = k * np.pi / 2
        m.add(box((np.cos(a) * 0.2, 1.48, np.sin(a) * 0.2), (0.07, 0.03, 0.07), 0.02), metal)
    # Tail boom, horizontal stabiliser, fin and tail rotor hub
    m.add(cone((-1.0, 0.75, 0.0), (-3.0, 0.9, 0.0), 0.26, 0.09), body, 0.2)
    m.add(box((-2.45, 0.86, 0.0), (0.14, 0.025, 0.55), 0.02), body, 0.03)
    for sz in (-1, 1):
        m.add(box((-2.45, 0.92, sz * 0.55), (0.12, 0.08, 0.02), 0.01), body, 0.02)
    m.add(box((-2.95, 1.15, 0.0), (0.18, 0.3, 0.035), 0.03), body, 0.05)
    m.add(cylinder((-2.95, 1.2, 0.07), 0.06, 0.03, axis=2), metal, 0.0)
    # Landing skids and struts
    for sz in (-1, 1):
        m.add(cone((-0.75, 0.05, sz * 0.62), (1.0, 0.05, sz * 0.62), 0.04, 0.04), metal)
        m.add(cone((1.0, 0.05, sz * 0.62), (1.15, 0.12, sz * 0.62), 0.04, 0.035), metal)
        for x in (-0.4, 0.6):
            m.add(cone((x, 0.07, sz * 0.62), (x, 0.3, sz * 0.4), 0.03, 0.035), metal)
    # Lights: red beacon on top, steps, a little antenna
    m.add(sphere((-0.6, 1.18, 0.0), 0.05), red)
    m.add(box((0.55, 0.22, 0.6), (0.18, 0.02, 0.07), 0.01), dark)
    m.add(box((0.55, 0.22, -0.6), (0.18, 0.02, 0.07), 0.01), dark)
    m.add(cone((-1.4, 1.0, 0.0), (-1.45, 1.25, 0.0), 0.012, 0.006), dark)
    out = os.path.join(ROOT, "fx", "helicopter.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    render(m, out, width=6.4, size=512, ss=2, tilt=90.0, feet=0.5, outline=0.35, shadow_alpha=0.0, floor_reach=0.0)
    print("wrote", out)


# ---------------------------------------------------------------- mega generator

TEX = 384.0                    # texture pixels for 3 tiles


def T(px, pz):
    """Texture pixel (x, y) in the 384 px image -> world (x, z)."""
    return px / 128.0 - 1.5, pz / 128.0 - 1.5


def mega_generator():
    m = Model()
    hz = lambda p, n, a: mix(a, V(0.07, 0.07, 0.07),                    # noqa: E731  hazard stripes
                             (np.mod(p[:, 0] + p[:, 2], 0.2) < 0.1).astype(np.float32)[:, None])
    skid = mat((210, 168, 32), spec=0.4, rough=0.5, tex=hz)
    def weathered(p, n, a):
        a = grime(0.35, 41, streaks=0.35)(p, n, a)
        rust = smoothstep(0.66, 0.8, fbm(p * 5, 3, 44)) * smoothstep(0.55, 0.8, fbm(p * V(3, 1, 16), 2, 45))
        a = mix(a, V(0.34, 0.17, 0.08), (rust * 0.7)[:, None])
        oil = smoothstep(0.7, 0.85, fbm(p * 3, 3, 46))
        return a * (1 - 0.35 * oil)[:, None]
    housing = mat((52, 66, 80), spec=0.5, rough=0.45, tex=weathered, bump=(0.08, 40, 42))
    steel = mat((150, 154, 160), spec=1.2, rough=0.3, tex=grime(0.2, 43))
    dark = mat((24, 26, 28), spec=0.3, rough=0.6)
    hole = mat((4, 4, 5), spec=0.0, rough=1.0)
    louvre_tex = lambda p, n, a: a * (0.55 + 0.45 * (np.mod(p[:, 2] * 18, 1.0) < 0.5)).astype(np.float32)[:, None]  # noqa: E731
    louvre = mat((70, 80, 90), spec=0.5, rough=0.4, tex=louvre_tex)
    rib_tex = lambda p, n, a: a * (0.7 + 0.3 * (np.mod(p[:, 0] * 5, 1.0) < 0.15)).astype(np.float32)[:, None]  # noqa: E731
    casing = mat((150, 154, 158), spec=0.9, rough=0.3, tex=lambda p, n, a: grime(0.25, 47, streaks=0.2)(p, n, rib_tex(p, n, a)))
    copper = mat((176, 110, 60), spec=1.2, rough=0.3)
    panel = mat((30, 32, 36), spec=0.4, rough=0.5)
    screen = mat((40, 120, 90), spec=1.5, rough=0.1)
    yellow = mat((220, 180, 40), spec=0.5, rough=0.4)

    # Skid and housing
    m.add(box((0, 0.04, 0), (1.47, 0.04, 1.43), 0.03), skid)
    m.add(box((0, 0.22, 0.02), (1.36, 0.18, 1.32), 0.08), housing, 0.02)
    # Turbine casing: a long ribbed cylinder lying along x, intake bell at the left
    cx0, cz = T(70, 94)
    cx1, _ = T(296, 94)
    m.add(cylinder(((cx0 + cx1) / 2 + 0.05, 0.62, cz), 0.31, (cx1 - cx0) / 2 - 0.05, axis=0, rr=0.06), casing, 0.03)
    m.add(cylinder((cx1, 0.62, cz), 0.31, 0.05, axis=0), dark, 0.0)
    bx, bz = T(64, 94)
    m.add(torus((bx, 0.62, bz), 0.32, 0.06, axis=0), steel)
    m.add(cylinder((bx + 0.02, 0.62, bz), 0.3, 0.02, axis=0), hole)
    for k in range(6):                                          # intake guide vanes
        a = k * np.pi / 6
        m.add(box((bx + 0.03, 0.62, bz), (0.02, 0.29 * abs(np.sin(a)) + 0.01, 0.29 * abs(np.cos(a)) + 0.01), 0.0), dark)
    for xk in np.linspace(cx0 + 0.3, cx1 - 0.1, 7):              # mounting saddles
        m.add(box((xk, 0.42, cz), (0.05, 0.08, 0.36), 0.01), dark, 0.0)
    # Radiator bays with fan openings (fan blades animated in game)
    for fpx, fpy, fr in ((92, 262, 46), (206, 262, 46)):
        fx, fz = T(fpx, fpy)
        m.add(box((fx, 0.42, fz), (0.42, 0.03, 0.55), 0.02), louvre, 0.0)
        m.add(torus((fx, 0.46, fz), fr / 128.0 + 0.03, 0.035, axis=1), steel)
        m.add(cylinder((fx, 0.3, fz), fr / 128.0, 0.2), hole, 0.0)
    # Exhaust stacks, flanged, with copper heat shields
    for epx, epy, er in ((330, 62, 14), (330, 122, 14)):
        ex, ez = T(epx, epy)
        m.add(box((ex, 0.46, ez), (0.16, 0.04, 0.16), 0.02), dark, 0.0)
        m.add(cylinder((ex, 0.75, ez), er / 128.0 + 0.04, 0.3), copper, 0.0)
        m.add(cylinder((ex, 1.06, ez), er / 128.0, 0.03), hole, 0.0)
    # Control cabinet with a screen, lamps, gauges
    cbx, cbz = T(318, 268)
    m.add(box((cbx, 0.55, cbz), (0.29, 0.15, 0.56), 0.03), panel, 0.0)
    sx, sz = T(318, 230)
    m.add(box((sx, 0.71, sz), (0.2, 0.012, 0.14), 0.005), screen, 0.0)
    for k, colour in enumerate(((60, 210, 90), (230, 160, 30), (220, 40, 30))):
        lx, lz = T(298 + k * 14, 268)
        m.add(sphere((lx, 0.71, lz), 0.03), mat(colour, spec=1.5, rough=0.1))
    for gpx in (300, 336):
        gx, gz = T(gpx, 300)
        m.add(cylinder((gx, 0.71, gz), 0.075, 0.01), mat((220, 216, 200), spec=0.6, rough=0.3))
    # Roof hatch, cable trunk, ladder rungs, a big yellow warning plate
    hx, hzz = T(228, 170)
    m.add(box((hx, 0.42, hzz), (0.25, 0.02, 0.1), 0.01), housing, 0.0)
    m.add(cone((1.36, 0.3, -0.2), (1.5, 0.2, -0.2), 0.05, 0.05), dark)
    for k in range(5):
        m.add(box((-1.39, 0.3, -0.5 + k * 0.12), (0.02, 0.012, 0.04), 0.004), steel)
    px_, pz_ = T(160, 168)
    m.add(box((px_, 0.41, pz_), (0.12, 0.01, 0.1), 0.004), yellow, 0.0)

    def ground(pg):
        a = np.zeros(len(pg), np.float32)
        return np.zeros((len(pg), 3), np.float32), a, a
    m.ground = ground
    out = os.path.join(ROOT, "textures", "mega_generator.png")
    render(m, out, width=3.0, size=384, ss=2, tilt=90.0, feet=0.5, outline=0.3, shadow_alpha=0.5, floor_reach=0.12)
    print("wrote", out)


if __name__ == "__main__":
    which = sys.argv[1:] or ["helicopter", "mega_generator"]
    if "helicopter" in which:
        helicopter()
    if "mega_generator" in which:
        mega_generator()
