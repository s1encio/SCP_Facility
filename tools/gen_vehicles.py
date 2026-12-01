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

TOP_LIGHT = (-0.55, 0.72, -0.5)     # sun from the top-left of the screen, low enough to model the shapes


def _logo():
    from PIL import Image
    path = os.path.join(ROOT, "logo.png")
    if not os.path.exists(path):
        return None
    im = Image.open(path).convert("RGBA").resize((256, 240), Image.LANCZOS)
    return np.asarray(im, np.float32)[..., 3] / 255.0


def top_decal(mask, x0, x1, z0, z1, colour, base, flip=False):
    """Paints a mask (2D, 0-1) onto upward-facing surfaces over x0..x1, z0..z1."""
    h, w = mask.shape
    col = np.asarray(colour, np.float32) / 255.0

    def tex(p, n, a):
        a = base(p, n, a)
        u = (p[:, 0] - x0) / (x1 - x0)
        v = (p[:, 2] - z0) / (z1 - z0)
        if flip:
            u, v = 1 - v, u
        inside = (u >= 0) & (u < 1) & (v >= 0) & (v < 1) & (n[:, 1] > 0.45)
        iu = np.clip((u * w).astype(int), 0, w - 1)
        iv = np.clip((v * h).astype(int), 0, h - 1)
        k = np.where(inside, mask[iv, iu], 0.0)
        return mix(a, col, k[:, None])
    return tex


def helicopter():
    """A twin-engine utility helicopter in charcoal Foundation livery, seen from above.
    Glass nose with framed windscreen and eyebrow windows, a broad cabin with sliding-door
    rails, the engine cowling with intake grilles and two exhausts, transmission fairing
    and rotor head, a tapered tail boom with the drive-shaft cover, stabiliser with
    endplates and navigation lights, fin and tail rotor, skids with cross tubes, antennas
    and a beacon. The Foundation emblem is painted on the cabin roof."""
    m = Model()
    logo = _logo()

    def paint(p, n, a):
        g = fbm(p * 5, 3, 31)
        a = a * (0.9 + 0.16 * g)[:, None]
        # Panel lines: a grid of fine seams across the skin
        sx = smoothstep(0.012, 0.0, np.abs(np.mod(p[:, 0] + 0.11, 0.38) - 0.19) - 0.184)
        sz = smoothstep(0.012, 0.0, np.abs(np.mod(p[:, 2] + 0.5, 0.33) - 0.165) - 0.159) * (np.abs(p[:, 2]) > 0.2)
        a = a * (1 - 0.35 * np.clip(sx + sz * (p[:, 0] > -0.8), 0, 1))[:, None]
        # Off-white belly band and a thin yellow cheat line along the flanks
        flank = np.abs(n[:, 1]) < 0.55
        band = smoothstep(0.02, 0.0, p[:, 1] - 0.44) * flank
        a = mix(a, V(0.8, 0.8, 0.78), band[:, None])
        cheat = smoothstep(0.012, 0.0, np.abs(p[:, 1] - 0.5) - 0.012) * flank * (p[:, 0] > -2.6)
        a = mix(a, V(0.85, 0.66, 0.12), cheat[:, None])
        # Exhaust soot streaking back over the tail boom
        soot = smoothstep(0.4, 0.0, np.abs(p[:, 2]) - 0.05) * smoothstep(-0.8, -1.3, p[:, 0]) * smoothstep(-2.4, -1.4, p[:, 0])
        soot *= smoothstep(0.75, 0.95, p[:, 1]) * (0.5 + 0.5 * fbm(p * V(1, 1, 8), 2, 35))
        a = a * (1 - 0.6 * soot)[:, None]
        # Cabin windows and door outlines on the flanks
        side = smoothstep(0.42, 0.5, np.abs(p[:, 2])) * (np.abs(n[:, 1]) < 0.7)
        win = side * smoothstep(0.02, 0.0, np.abs(p[:, 0] - 0.45) - 0.33) * smoothstep(0.02, 0.0, np.abs(p[:, 1] - 0.66) - 0.13)
        win *= smoothstep(0.015, 0.0, np.abs(np.mod(p[:, 0] - 0.12, 0.33) - 0.165) - 0.15)
        a = mix(a, V(0.06, 0.1, 0.14), win[:, None])
        door = side * (smoothstep(0.012, 0.0, np.abs(p[:, 0] + 0.02) - 0.006) + smoothstep(0.012, 0.0, np.abs(p[:, 0] - 0.95) - 0.006))
        return a * (1 - 0.55 * np.clip(door, 0, 1))[:, None]
    skin_tex = paint if logo is None else top_decal(logo, 0.05, 0.85, -0.38, 0.38, (205, 205, 200), paint, flip=True)
    body = mat((38, 42, 48), spec=0.7, rough=0.32, tex=skin_tex, bump=(0.04, 26, 32))
    dark = mat((20, 21, 23), spec=0.4, rough=0.5, tex=grime(0.2, 33))
    metal = mat((140, 142, 146), spec=1.1, rough=0.3, tex=grime(0.2, 36))
    exhaust = mat((40, 36, 34), spec=0.5, rough=0.45, tex=grime(0.4, 34))
    glass = mat((30, 52, 70), spec=2.6, rough=0.04)
    grille = mat((30, 32, 34), spec=0.3, rough=0.6,
                 tex=lambda p, n, a: a * (0.45 + 0.55 * (np.mod(p[:, 0] * 40, 1.0) < 0.5)).astype(np.float32)[:, None])
    red = mat((220, 30, 24), spec=1.4, rough=0.15)
    green = mat((40, 200, 70), spec=1.4, rough=0.15)
    white = mat((235, 235, 230), spec=1.2, rough=0.2)

    # Fuselage: nose, cabin and rear fuselage blended into one hull
    m.add(box((0.35, 0.5, 0.0), (0.82, 0.34, 0.5), 0.26), body)
    m.add(ellipsoid((1.25, 0.46, 0.0), (0.62, 0.36, 0.44)), body, 0.3)
    m.add(ellipsoid((-0.62, 0.6, 0.0), (0.55, 0.38, 0.42)), body, 0.3)
    # Glass nose: wraparound windscreen, centre post, eyebrow windows
    m.add(ellipsoid((1.42, 0.58, 0.0), (0.5, 0.29, 0.42)), glass, 0.02)
    m.add(box((1.42, 0.86, 0.0), (0.36, 0.014, 0.016), 0.006), dark, 0.0)
    for sz in (-1, 1):
        m.add(box((1.05, 0.83, sz * 0.22), (0.12, 0.02, 0.12), 0.03), glass, 0.0)
        m.add(cone((1.62, 0.66, sz * 0.32), (1.95, 0.58, sz * 0.28), 0.012, 0.008), metal)     # pitot tubes
    # Roof: engine cowling with intakes, transmission fairing, exhausts
    m.add(box((-0.25, 0.98, 0.0), (0.82, 0.13, 0.33), 0.12), body, 0.1)
    m.add(ellipsoid((0.18, 1.06, 0.0), (0.42, 0.14, 0.28)), body, 0.08)
    for sz in (-1, 1):
        m.add(box((0.42, 1.04, sz * 0.24), (0.16, 0.05, 0.06), 0.03), grille, 0.0)
        m.add(box((-0.55, 1.07, sz * 0.2), (0.22, 0.02, 0.07), 0.01), grille, 0.0)
        m.add(cone((-0.92, 1.05, sz * 0.15), (-1.16, 1.07, sz * 0.27), 0.065, 0.075), exhaust, 0.03)
        m.add(cylinder((-1.17, 1.07, sz * 0.275), 0.05, 0.03, axis=0), mat((8, 8, 8), 0, 1), 0.0)
    # Rotor head: mast, swashplate, hub plates, blade grips (blades drawn by the game)
    m.add(cylinder((0.0, 1.26, 0.0), 0.07, 0.12), metal)
    m.add(cylinder((0.0, 1.3, 0.0), 0.16, 0.025), metal, 0.01)
    m.add(cylinder((0.0, 1.4, 0.0), 0.19, 0.04), dark, 0.02)
    for k in range(4):
        a = k * np.pi / 2 + np.pi / 4
        c, s_ = np.cos(a), np.sin(a)
        m.add(box((c * 0.24, 1.42, s_ * 0.24), (0.1, 0.035, 0.05), 0.02, R=None), metal)
        m.add(cone((c * 0.1, 1.34, s_ * 0.1), (c * 0.2, 1.4, s_ * 0.2), 0.015, 0.012), metal)
    # Tail boom with the drive-shaft cover, stabiliser and endplates, fin, tail rotor
    m.add(cone((-0.9, 0.74, 0.0), (-3.05, 0.92, 0.0), 0.28, 0.1), body, 0.25)
    m.add(box((-1.85, 0.98, 0.0), (0.95, 0.025, 0.05), 0.02), body, 0.03)
    m.add(box((-2.45, 0.88, 0.0), (0.15, 0.025, 0.6), 0.02), body, 0.04)
    for sz, light in ((-1, red), (1, green)):
        m.add(box((-2.45, 0.96, sz * 0.6), (0.13, 0.1, 0.02), 0.01), body, 0.02)
        m.add(sphere((-2.32, 0.96, sz * 0.62), 0.03), light)
    m.add(box((-2.98, 1.16, 0.0), (0.2, 0.3, 0.035), 0.03), body, 0.06)
    m.add(sphere((-3.15, 1.0, 0.0), 0.03), white)
    m.add(cylinder((-2.98, 1.22, -0.08), 0.06, 0.03, axis=2), metal, 0.0)
    for k in range(2):
        a = k * np.pi / 2 + 0.4
        m.add(box((-2.98 + np.cos(a) * 0.17, 1.22 + np.sin(a) * 0.17, -0.11), (0.17 * abs(np.cos(a)) + 0.02, 0.17 * abs(np.sin(a)) + 0.02, 0.012), 0.008), dark)
    # Skids with upturned toes and two cross tubes
    for sz in (-1, 1):
        m.add(cone((-0.8, 0.05, sz * 0.66), (1.0, 0.05, sz * 0.66), 0.045, 0.045), metal)
        m.add(cone((1.0, 0.05, sz * 0.66), (1.18, 0.15, sz * 0.66), 0.045, 0.04), metal)
        m.add(cone((-0.8, 0.05, sz * 0.66), (-0.92, 0.1, sz * 0.66), 0.045, 0.04), metal)
        m.add(box((0.55, 0.2, sz * 0.62), (0.2, 0.015, 0.06), 0.01), dark)                      # boarding step
    for x in (-0.45, 0.65):
        m.add(cone((x, 0.07, -0.66), (x, 0.3, -0.36), 0.032, 0.036), metal)
        m.add(cone((x, 0.07, 0.66), (x, 0.3, 0.36), 0.032, 0.036), metal)
    # Door rails, beacon, antennas
    for sz in (-1, 1):
        m.add(box((-0.25, 0.79, sz * 0.5), (0.55, 0.012, 0.012), 0.005), metal, 0.0)
    m.add(sphere((-0.72, 1.12, 0.0), 0.045), red)
    m.add(box((-1.35, 1.0, 0.0), (0.06, 0.12, 0.01), 0.01), dark)
    m.add(box((0.85, 0.86, 0.0), (0.05, 0.08, 0.008), 0.008), dark)

    out = os.path.join(ROOT, "fx", "helicopter.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    render(m, out, width=6.4, size=640, ss=2, tilt=90.0, feet=0.5, outline=0.3, shadow_alpha=0.0, floor_reach=0.0,
           light=TOP_LIGHT, exposure=1.8)
    print("wrote", out)
    rotor_blade()


def rotor_blade():
    """One main rotor blade seen from above, pointing right from the hub (x = 0 at the left edge).
    The game draws four of them turning, smeared into a disc at speed."""
    m = Model()

    def blade_tex(p, n, a):
        tip = smoothstep(2.15, 2.18, p[:, 0])
        a = mix(a, V(0.92, 0.92, 0.88), tip[:, None])
        stripe = smoothstep(0.02, 0.0, np.abs(p[:, 0] - 1.95) - 0.04)
        a = mix(a, V(0.85, 0.66, 0.12), stripe[:, None])
        lead = smoothstep(0.035, 0.06, -p[:, 2])
        return mix(a, V(0.5, 0.5, 0.52), (lead * 0.6)[:, None])
    blade = mat((28, 29, 32), spec=0.8, rough=0.3, tex=blade_tex)
    m.add(box((1.22, 0.05, 0.0), (1.0, 0.012, 0.075), 0.01), blade)
    m.add(box((0.2, 0.05, 0.0), (0.1, 0.02, 0.05), 0.015), mat((140, 142, 146), spec=1.0, rough=0.3))
    out = os.path.join(ROOT, "fx", "rotor_blade.png")
    # Rendered 4.8 tiles wide centred on x = 1.2, so the hub end sits at the image's left edge
    m2 = Model()
    for f, mt, b in m.parts:
        m2.add((lambda f_: (lambda p: f_(p + V(1.2, 0, 0))))(f), mt, b)
    render(m2, out, width=2.4, size=256, ss=2, tilt=90.0, feet=0.5, outline=0.2, shadow_alpha=0.0, floor_reach=0.0,
           light=TOP_LIGHT, exposure=1.8)
    print("wrote", out)


# ---------------------------------------------------------------- mega generator

TEX = 384.0                    # texture pixels for 3 tiles


def T(px, pz):
    """Texture pixel (x, y) in the 384 px image -> world (x, z)."""
    return px / 128.0 - 1.5, pz / 128.0 - 1.5


def mega_generator():
    """3x3 gas turbine plant on a concrete pad: weathered steel enclosure with panel seams
    and bolts, a quilted silver turbine casing on saddles with banded clamps, an intake
    bell, pipes bending up to two copper-wrapped exhaust stacks with heat-blued tips and
    rain caps, two radiator bays (fan wells, fans animated in game), a control cabinet,
    cable trays, a guard rail and ladder, warning plates and oil stains."""
    m = Model()

    def concrete(p, n, a):
        a = a * (0.82 + 0.25 * fbm(p * 7, 4, 50))[:, None]
        edge = np.maximum(np.abs(p[:, 0]), np.abs(p[:, 2]))
        hz = (edge > 1.36) & (np.mod(p[:, 0] + p[:, 2], 0.2) < 0.1)
        a = np.where(((edge > 1.36) & ~hz)[:, None], V(0.75, 0.6, 0.15), a)
        a = np.where(hz[:, None], V(0.08, 0.08, 0.08), a)
        stain = smoothstep(0.6, 0.8, fbm(p * 2.5, 3, 51))
        return a * (1 - 0.4 * stain)[:, None]
    pad = mat((150, 148, 142), spec=0.15, rough=0.9, tex=concrete, bump=(0.25, 60, 52))

    def weathered(p, n, a):
        a = grime(0.3, 41, streaks=0.35)(p, n, a)
        # Panel seams with rows of bolts
        seam = smoothstep(0.012, 0.0, np.abs(np.mod(p[:, 0] + 1.5, 0.5) - 0.25) - 0.243)
        seam += smoothstep(0.012, 0.0, np.abs(np.mod(p[:, 2] + 1.5, 0.75) - 0.375) - 0.368)
        a = a * (1 - 0.4 * np.clip(seam, 0, 1))[:, None]
        bolt = (np.hypot(np.mod(p[:, 0] + 1.5, 0.1) - 0.05, np.mod(p[:, 2] + 1.5, 0.75) - 0.04) < 0.012)
        a = np.where(bolt[:, None], a * 1.5, a)
        rust = smoothstep(0.66, 0.8, fbm(p * 5, 3, 44)) * smoothstep(0.5, 0.8, fbm(p * V(3, 1, 16), 2, 45))
        a = mix(a, V(0.36, 0.18, 0.08), (rust * 0.75)[:, None])
        oil = smoothstep(0.7, 0.86, fbm(p * 3, 3, 46))
        return a * (1 - 0.4 * oil)[:, None]
    housing = mat((74, 82, 78), spec=0.5, rough=0.45, tex=weathered, bump=(0.07, 40, 42))
    steel = mat((150, 154, 160), spec=1.1, rough=0.3, tex=grime(0.25, 43))
    dark = mat((26, 28, 30), spec=0.3, rough=0.6, tex=grime(0.2, 48))
    hole = mat((3, 3, 4), spec=0.0, rough=1.0)

    def quilt(p, n, a):
        q = np.abs(np.sin(p[:, 0] * 22)) * np.abs(np.sin(np.arctan2(p[:, 1] - 0.62, p[:, 2] - T(0, 94)[1]) * 7))
        a = a * (0.78 + 0.22 * q)[:, None]
        return grime(0.25, 47, streaks=0.2)(p, n, a)
    casing = mat((178, 180, 182), spec=0.6, rough=0.45, tex=quilt, bump=(0.25, 22, 49))
    louvre = mat((70, 78, 84), spec=0.5, rough=0.4,
                 tex=lambda p, n, a: a * (0.5 + 0.5 * (np.mod(p[:, 2] * 18, 1.0) < 0.5)).astype(np.float32)[:, None])

    def heat(p, n, a):
        t = smoothstep(0.75, 1.05, p[:, 1])
        a = mix(a, V(0.35, 0.3, 0.5), (t * 0.6)[:, None])
        return grime(0.3, 53)(p, n, a)
    copper = mat((168, 104, 58), spec=1.1, rough=0.32, tex=heat)
    panel = mat((32, 34, 38), spec=0.4, rough=0.5, tex=grime(0.2, 54))
    screen = mat((40, 140, 100), spec=1.6, rough=0.08)
    yellow = mat((226, 186, 40), spec=0.5, rough=0.4)
    cable = mat((18, 18, 20), spec=0.6, rough=0.35)

    # Concrete pad and the enclosure
    m.add(box((0, 0.04, 0), (1.48, 0.04, 1.45), 0.02), pad)
    m.add(box((0, 0.22, 0.02), (1.32, 0.18, 1.28), 0.06), housing, 0.02)
    # Turbine on saddles, banded, with an intake bell
    cx0, cz = T(70, 94)
    cx1, _ = T(296, 94)
    mid = (cx0 + cx1) / 2 + 0.05
    half = (cx1 - cx0) / 2 - 0.05
    for xk in np.linspace(cx0 + 0.25, cx1 - 0.15, 5):
        m.add(box((xk, 0.44, cz), (0.06, 0.08, 0.36), 0.01), dark, 0.0)
    m.add(cylinder((mid, 0.66, cz), 0.31, half, axis=0, rr=0.07), casing, 0.0)
    for xk in np.linspace(cx0 + 0.2, cx1 - 0.1, 6):
        m.add(torus((xk, 0.66, cz), 0.31, 0.022, axis=0), steel)
    bx, bz = T(62, 94)
    m.add(torus((bx, 0.66, bz), 0.31, 0.07, axis=0), steel)
    m.add(cylinder((bx + 0.03, 0.66, bz), 0.29, 0.03, axis=0), hole)
    m.add(cylinder((bx + 0.05, 0.66, bz), 0.08, 0.04, axis=0), steel)
    for k in range(8):
        a = k * np.pi / 8
        m.add(box((bx + 0.05, 0.66, bz), (0.015, 0.27 * abs(np.sin(a)) + 0.01, 0.27 * abs(np.cos(a)) + 0.01), 0.0), dark)
    # Pipes from the turbine to the stacks
    for epx, epy in ((330, 62), (330, 122)):
        ex, ez = T(epx, epy)
        m.add(cone((cx1 - 0.05, 0.66, cz), (ex - 0.05, 0.66, ez), 0.09, 0.09), steel, 0.03)
    # Radiator bays: louvred covers round the fan wells (fans animated in game)
    for fpx, fpy, fr in ((92, 262, 46), (206, 262, 46)):
        fx, fz = T(fpx, fpy)
        m.add(box((fx, 0.42, fz), (0.42, 0.03, 0.55), 0.02), louvre, 0.0)
        m.add(torus((fx, 0.47, fz), fr / 128.0 + 0.035, 0.04, axis=1), steel)
        m.add(cylinder((fx, 0.3, fz), fr / 128.0, 0.2), hole, 0.0)
        for k in range(4):                                       # guard brackets
            a = k * np.pi / 2 + np.pi / 4
            m.add(box((fx + np.cos(a) * 0.42, 0.47, fz + np.sin(a) * 0.42), (0.04, 0.02, 0.04), 0.01), dark)
    # Exhaust stacks with flanges and rain caps
    for epx, epy, er in ((330, 62, 14), (330, 122, 14)):
        ex, ez = T(epx, epy)
        r0 = er / 128.0
        m.add(box((ex, 0.46, ez), (0.17, 0.04, 0.17), 0.02), dark, 0.0)
        m.add(cylinder((ex, 0.75, ez), r0 + 0.045, 0.3), copper, 0.0)
        m.add(torus((ex, 0.72, ez), r0 + 0.05, 0.012, axis=1), steel)
        m.add(torus((ex, 0.95, ez), r0 + 0.05, 0.012, axis=1), steel)
        m.add(cylinder((ex, 1.06, ez), r0, 0.03), hole, 0.0)
        m.add(torus((ex, 1.06, ez), r0 + 0.02, 0.018, axis=1), copper)
    # Control cabinet: screen, lamps, gauges, a hinged door seam
    cbx, cbz = T(318, 268)
    m.add(box((cbx, 0.55, cbz), (0.29, 0.15, 0.56), 0.03), panel, 0.0)
    m.add(box((cbx, 0.705, cbz + 0.2), (0.26, 0.004, 0.006), 0.0), dark)
    sx, sz = T(318, 230)
    m.add(box((sx, 0.71, sz), (0.2, 0.012, 0.14), 0.005), screen, 0.0)
    for k, colour in enumerate(((60, 220, 90), (240, 170, 30), (230, 40, 30))):
        lx, lz = T(298 + k * 14, 268)
        m.add(sphere((lx, 0.71, lz), 0.03), mat(colour, spec=1.6, rough=0.08))
    for gpx in (300, 336):
        gx, gz = T(gpx, 300)
        m.add(cylinder((gx, 0.71, gz), 0.075, 0.012), mat((222, 218, 202), spec=0.6, rough=0.3))
        m.add(torus((gx, 0.72, gz), 0.075, 0.012, axis=1), steel)
    # Cable tray from the cabinet to the turbine, cable out to the network
    tx_, tz_ = T(318, 168)
    m.add(box((tx_, 0.43, tz_ + 0.15), (0.06, 0.02, 0.45), 0.005), steel)
    for k in range(3):
        m.add(cone((tx_ - 0.03 + k * 0.03, 0.46, tz_ - 0.25), (tx_ - 0.03 + k * 0.03, 0.46, tz_ + 0.55), 0.012, 0.012), cable)
    m.add(cone((1.3, 0.2, -0.2), (1.5, 0.08, -0.2), 0.045, 0.045), cable)
    # Guard rail on the roof edge and a ladder on the left side
    for zz in (-1.24, 1.24):
        m.add(cone((-1.26, 0.52, zz), (1.26, 0.52, zz), 0.015, 0.015), yellow)
        for xx in np.linspace(-1.26, 1.26, 7):
            m.add(cone((xx, 0.4, zz), (xx, 0.52, zz), 0.012, 0.012), yellow)
    for k in range(5):
        m.add(box((-1.37, 0.32, -0.5 + k * 0.12), (0.025, 0.012, 0.05), 0.004), steel)
    m.add(box((-1.37, 0.33, -0.26), (0.012, 0.012, 0.3), 0.004), steel)
    # Warning plates and a roof hatch
    px_, pz_ = T(160, 168)
    m.add(box((px_, 0.41, pz_), (0.12, 0.01, 0.1), 0.004), yellow, 0.0)
    m.add(box((px_ + 0.4, 0.41, pz_), (0.12, 0.01, 0.1), 0.004), yellow, 0.0)
    hx, hzz = T(232, 170)
    m.add(box((hx, 0.41, hzz), (0.22, 0.012, 0.1), 0.01), housing, 0.0)

    def ground(pg):
        a = np.zeros(len(pg), np.float32)
        return np.zeros((len(pg), 3), np.float32), a, a
    m.ground = ground
    out = os.path.join(ROOT, "textures", "mega_generator.png")
    render(m, out, width=3.0, size=384, ss=3, tilt=90.0, feet=0.5, outline=0.25, shadow_alpha=0.5, floor_reach=0.12,
           light=TOP_LIGHT, exposure=1.7)
    print("wrote", out)


if __name__ == "__main__":
    which = sys.argv[1:] or ["helicopter", "mega_generator"]
    if "helicopter" in which:
        helicopter()
    if "mega_generator" in which:
        mega_generator()
