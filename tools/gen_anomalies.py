#!/usr/bin/env python3
"""Generates the anomaly sprites in assets/anomalies/.

    python3 tools/gen_anomalies.py

Original designs drawn in the same colony-sim style as the personnel
(gen_people.py): a bell-shaped body, a big round head, thick black outline,
soft top-left lighting. They are generic interpretations of the written SCP
descriptions, not copies of any artwork.

Files: <id>.png (192x192, feet at about 93% of the height) plus unknown.png.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
import gen_people as gp  # noqa: E402
from gen_people import Fig, ell, rrect, poly, line, darker, lighter, P, S  # noqa: E402

gp.OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "anomalies")
HX, HY, HR = gp.HX, gp.HY, gp.HR


# ---------------------------------------------------------------- helpers

def blur(m, r):
    return np.asarray(Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8))
                      .filter(ImageFilter.GaussianBlur(r * S)), np.float32) / 255.0


def noise(beta, seed, ax=1.0, ay=1.0):
    return gp._noise(beta, seed, ax, ay)


def stone(f, m, colour, seed=1):
    """Paints a concrete surface: blotchy, pitted, lit from the top-left."""
    base = gp._textured(m, colour, None)
    blot = (noise(1.4, 40 + seed) - 0.5) * 0.28
    pits = (noise(0.2, 50 + seed) > 0.86).astype(np.float32) * -0.22
    c = base * (1 + blot + pits)[..., None]
    f._paint(m, np.clip(c, 0, 255))


def gloss(f, cx, cy, rx, ry, amount=0.7):
    """Soft white highlight (wet or glossy surfaces)."""
    m = blur(f.mask(ell(cx, cy, rx, ry)), 0.012)
    f.glaze(m, (255, 255, 255), amount)


def shade_lower(f, m, y0, y1, amount=0.35):
    """Darkens a part toward its bottom (ambient occlusion near the floor)."""
    yy = np.mgrid[0:S, 0:S][0].astype(np.float32) / S
    t = np.clip((yy - y0) / (y1 - y0), 0, 1) ** 1.5
    f.darken(m * t, amount)


def floor_shadow(f, cx, cy, rx, ry, a=0.55, colour=(0, 0, 0)):
    m = blur(f.mask(ell(cx, cy, rx, ry)), 0.02)
    f._paint(m * a, colour) if colour != (0, 0, 0) else None
    f.img[..., 3] = np.maximum(f.img[..., 3], m * a * 255)
    f.img[..., :3] *= (1 - m * a)[..., None]


# ---------------------------------------------------------------- SCP-173

def sculpture():
    """Concrete figure with crude spray paint, standing in its own grime."""
    f = Fig()
    # Brown-red stain on the floor around its base
    stain = blur(f.mask(ell(0.5, 0.93, 0.4, 0.07)), 0.015) * (0.6 + 0.4 * noise(1.2, 3))
    f._paint(stain * 0.85, (78, 40, 26))
    f.img[..., 3] = np.maximum(f.img[..., 3], stain * 0.85 * 255)
    concrete = (186, 180, 166)
    body = gp.body_mask(f, "s")
    f.part(body, concrete, drop=0.35)
    stone(f, body, concrete, 1)
    shade_lower(f, body, 0.55, 0.95, 0.3)
    head = f.part(ell(HX, HY, HR * 1.02, HR * 1.06), concrete, drop=0)
    stone(f, head, lighter(concrete, 1.05), 2)
    # Rebar poking out of the base and shoulder
    for pts in [[(0.27, 0.86), (0.2, 0.9)], [(0.7, 0.55), (0.77, 0.5)]]:
        f.part(line(pts, 0.022), (120, 66, 44), tex="hard", drop=0.2)
    # Cracks
    for pts in [[(0.58, 0.48), (0.6, 0.55), (0.57, 0.6), (0.6, 0.68)],
                [(0.38, 0.72), (0.42, 0.78), (0.4, 0.84)], [(0.56, 0.12), (0.58, 0.18)]]:
        f.ink(line(pts, 0.008), (70, 66, 60))
    # Spray paint: crude green eyes, red mouth and streaks, with overspray
    green, red = (42, 140, 70), (170, 28, 26)
    for sx in (-1, 1):
        spray = blur(f.mask(ell(HX + sx * 0.065, HY - 0.01, 0.042, 0.028)), 0.01)
        f.glaze(spray, green, 0.95)
        f.glaze(blur(f.mask(ell(HX + sx * 0.065, HY - 0.01, 0.062, 0.045)), 0.02), green, 0.25)
    mouth = blur(f.mask(ell(HX, HY + 0.085, 0.06, 0.024)), 0.008)
    f.glaze(mouth, red, 0.95)
    f.glaze(blur(f.mask(line([(HX - 0.03, HY + 0.1), (HX - 0.035, HY + 0.15)], 0.012)), 0.004), red, 0.8)
    for pts, col in [([(0.36, 0.52), (0.5, 0.6), (0.4, 0.68), (0.56, 0.74)], red),
                     ([(0.6, 0.78), (0.66, 0.88)], green), ([(0.32, 0.8), (0.36, 0.74)], green)]:
        m = blur(f.mask(line(pts, 0.022)), 0.006)
        f.glaze(m, col, 0.85)
        f.glaze(blur(m, 0.02), col, 0.25)
    f.save("173")


# ---------------------------------------------------------------- SCP-106

def old_man():
    """Hunched, rotting old man dripping black corrosion into a glossy puddle."""
    f = Fig()
    # Black puddle with a wet sheen
    pud = blur(f.mask(ell(0.5, 0.92, 0.42, 0.075)), 0.008)
    f._paint(pud, (14, 12, 10))
    f.img[..., 3] = np.maximum(f.img[..., 3], pud * 255)
    for cx, cy in [(0.26, 0.9), (0.76, 0.93), (0.5, 0.96)]:
        m = blur(f.mask(ell(cx, cy, 0.06, 0.02)), 0.006)
        f._paint(m, (14, 12, 10))
        f.img[..., 3] = np.maximum(f.img[..., 3], m * 255)
    gloss(f, 0.36, 0.905, 0.07, 0.01, 0.25)
    rot = (64, 54, 44)
    # Hunched: the body leans forward and the head hangs low
    body = gp.body_mask(f, "s")
    body = np.roll(body, int(0.03 * S), 0)
    f.part(body, rot, tex="skin", drop=0.35)
    shade_lower(f, body, 0.5, 0.95, 0.45)
    # Ragged clothing remnants: darker bands with torn edges
    rag = f.mask(poly([(0.28, 0.66), (0.72, 0.62), (0.74, 0.76), (0.66, 0.72), (0.6, 0.79), (0.5, 0.73),
                       (0.4, 0.8), (0.33, 0.73), (0.26, 0.78)])) * body
    f.glaze(rag, (26, 22, 20), 0.75)
    hx, hy = HX - 0.01, HY + 0.06
    head = f.part(ell(hx, hy, HR * 0.95, HR), lighter(rot, 1.05), tex="skin", drop=0)
    # Sunken eye sockets with tiny pale glints, a thin grin
    for sx in (-1, 1):
        f.glaze(blur(f.mask(ell(hx + sx * 0.06, hy - 0.005, 0.045, 0.035)), 0.008), (16, 12, 10), 0.85)
        f.ink(ell(hx + sx * 0.06, hy, 0.014), (236, 228, 200))
    f.ink(lambda d: d.arc([P(hx - 0.07, hy + 0.02), P(hx + 0.07, hy + 0.1)], 15, 165, fill=255,
                          width=int(0.01 * S)), (20, 14, 10))
    # Wrinkles and lesions
    for pts in [[(hx - 0.09, hy - 0.07), (hx - 0.03, hy - 0.09)], [(hx + 0.03, hy - 0.1), (hx + 0.09, hy - 0.07)]]:
        f.ink(line(pts, 0.006), darker(rot, 0.55))
    for cx, cy, r in [(0.4, 0.55, 0.03), (0.62, 0.66, 0.025), (hx + 0.08, hy + 0.06, 0.018), (0.46, 0.84, 0.02)]:
        f.glaze(blur(f.mask(ell(cx, cy, r)), 0.006), (18, 14, 12), 0.9)
    # Black drips running down, each with a highlight
    for x, y0, y1, w in [(0.33, 0.5, 0.7, 0.016), (0.47, 0.6, 0.86, 0.02), (0.6, 0.52, 0.78, 0.016),
                         (0.68, 0.7, 0.9, 0.014), (hx - 0.05, hy + 0.08, hy + 0.2, 0.012)]:
        d = f.mask(line([(x, y0), (x + 0.004, y1)], w)) * np.maximum(body, head)
        d = np.maximum(d, f.mask(ell(x + 0.002, y1, w * 0.9)))
        f.glaze(d, (10, 8, 8), 0.95)
        f.glaze(f.mask(line([(x - w * 0.25, y0 + 0.01), (x - w * 0.2, y1 - 0.02)], w * 0.22)), (200, 200, 190), 0.35)
    f.save("106")


# ---------------------------------------------------------------- SCP-096

def capsule(x0, y0, x1, y1, w):
    """Rounded limb from (x0, y0) to (x1, y1), w thick."""
    def fn(d):
        d.line([P(x0, y0), P(x1, y1)], fill=255, width=int(w * S))
        for x, y in ((x0, y0), (x1, y1)):
            d.ellipse([P(x - w / 2, y - w / 2), P(x + w / 2, y + w / 2)], fill=255)
    return fn


def shy_guy():
    """Very tall, emaciated, pale figure; long arms raised, hands hiding its face.
    Drawn as one silhouette (thin limbs would drown in separate outlines),
    with the limbs separated by fine shading lines."""
    f = Fig()
    pale = (230, 226, 218)
    shade = darker(pale, 0.74)
    floor_shadow(f, 0.5, 0.94, 0.16, 0.03, 0.35)
    legs = [capsule(x, 0.62, x + (x - 0.5) * 0.25, 0.92, 0.06) for x in (0.45, 0.55)]
    torso = lambda d: d.rounded_rectangle([P(0.4, 0.33), P(0.6, 0.68)], radius=0.08 * S, fill=255)
    head = ell(0.5, 0.2, 0.095, 0.125)
    arms = []
    for sx in (-1, 1):
        arms += [capsule(0.5 + sx * 0.085, 0.37, 0.5 + sx * 0.2, 0.26, 0.05),
                 capsule(0.5 + sx * 0.2, 0.26, 0.5 + sx * 0.07, 0.19, 0.045)]
    hands = [ell(0.5 + sx * 0.045, 0.19, 0.05, 0.055) for sx in (-1, 1)]
    fingers = []
    for sx in (-1, 1):
        for k in range(3):
            fx = 0.5 + sx * (0.012 + k * 0.025)
            fingers.append(capsule(fx, 0.17, fx - sx * 0.008, 0.09, 0.02))
    union = np.zeros((S, S), np.float32)
    for fn in legs + [torso, head] + arms + hands + fingers:
        union = np.maximum(union, f.mask(fn))
    f.part(union, pale, tex="skin", drop=0.3)
    shade_lower(f, union, 0.62, 0.94, 0.3)

    def edge(fn, amount=0.85, w=0.006):
        m = f.mask(fn)
        inner = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(int(w * S) * 2 + 1)),
                           np.float32) / 255.0
        f.glaze(blur(np.clip(m - inner, 0, 1), 0.002), shade, amount)

    # Separate the overlapping parts with fine lines, front-most last
    edge(legs[0], 0.6)
    edge(legs[1], 0.6)
    edge(torso, 0.7)
    for fn in arms:
        edge(fn, 0.8)
    for fn in hands + fingers:
        edge(fn, 0.9, 0.005)
    # Ribs, knees, elbows
    for k in range(4):
        y = 0.42 + k * 0.04
        for sx in (-1, 1):
            f.glaze(blur(f.mask(line([(0.5 + sx * 0.015, y), (0.5 + sx * 0.07, y + 0.022)], 0.008)), 0.004), shade, 0.7)
    f.glaze(blur(f.mask(line([(0.5, 0.38), (0.5, 0.62)], 0.006)), 0.004), shade, 0.45)
    for sx in (-1, 1):
        f.glaze(blur(f.mask(ell(0.5 + sx * 0.06, 0.77, 0.02, 0.012)), 0.006), shade, 0.5)
        f.glaze(blur(f.mask(ell(0.5 + sx * 0.2, 0.26, 0.016)), 0.006), shade, 0.6)
    # A dark wet gap between the hands where its mouth hangs open
    f.glaze(blur(f.mask(ell(0.5, 0.255, 0.018, 0.026)), 0.006), (60, 40, 40), 0.75)
    f.save("096")


# ---------------------------------------------------------------- SCP-049

def plague_doctor():
    """Robed figure with a hood, a long porcelain-white beaked mask and a doctor's bag."""
    f = Fig()
    robe = (36, 32, 34)
    body = gp.body_mask(f, "s")
    f.part(body, robe, tex="cloth", drop=0.35)
    shade_lower(f, body, 0.55, 0.95, 0.3)
    # Robe folds and a centre seam
    for x in (0.38, 0.47, 0.58, 0.66):
        f.glaze(blur(f.mask(line([(x, 0.6), (x + 0.01, 0.94)], 0.012)), 0.008) * body, (10, 8, 10), 0.5)
    f.ink(line([(0.5, 0.5), (0.5, 0.94)], 0.008), (16, 14, 16))
    # Shoulder cape
    cape = f.part(poly([(0.28, 0.6), (0.34, 0.42), (0.66, 0.42), (0.72, 0.6), (0.6, 0.56), (0.5, 0.6), (0.4, 0.56)]),
                  lighter(robe, 1.12), tex="cloth", drop=0.3)
    # Hood framing the head
    f.part(ell(HX, HY + 0.01, HR * 1.12, HR * 1.12), lighter(robe, 1.08), tex="cloth", drop=0)
    f.part(ell(HX, HY + 0.03, HR * 0.84, HR * 0.86), (20, 18, 20), drop=0)            # shadowed face opening
    # The mask: rounded face plate and a long curved beak pointing down
    f.part(ell(HX, HY + 0.01, HR * 0.68, HR * 0.6), (214, 206, 188), tex="hard", drop=0.2)
    f.part(poly([(HX - 0.05, HY + 0.05), (HX + 0.05, HY + 0.05), (HX + 0.018, HY + 0.2), (HX, HY + 0.24),
                 (HX - 0.018, HY + 0.2)]), (206, 198, 180), tex="hard", drop=0.3)
    f.ink(line([(HX, HY + 0.07), (HX, HY + 0.22)], 0.005), (150, 140, 124))
    # Glass eye lenses with brass rims
    for sx in (-1, 1):
        f.part(ell(HX + sx * 0.06, HY + 0.0, 0.034), (150, 120, 60), tex="hard", drop=0.1)
        f.part(ell(HX + sx * 0.06, HY + 0.0, 0.022), (30, 36, 40), tex="hard", outline=False)
        gloss(f, HX + sx * 0.06 - 0.008, HY - 0.008, 0.008, 0.006, 0.8)
    # Leather doctor's bag with a brass clasp
    bag = f.part(rrect(0.6, 0.66, 0.79, 0.8, 0.03), (66, 42, 30), tex="hard", drop=0.35)
    f.ink(lambda d: d.arc([P(0.645, 0.6), P(0.745, 0.7)], 180, 360, fill=255, width=int(0.014 * S)))
    f.part(rrect(0.68, 0.69, 0.71, 0.72, 0.004), (210, 170, 80), drop=0)
    f.ink(line([(0.6, 0.72), (0.79, 0.72)], 0.006), (40, 26, 18))
    f.save("049")


# ---------------------------------------------------------------- SCP-914

def gear(f, cx, cy, r, colour, teeth=10):
    pts = []
    for k in range(teeth * 2):
        a = np.pi * k / teeth
        rr = r if k % 2 == 0 else r * 0.8
        for da in (-0.12, 0.12):
            pts.append((cx + np.cos(a + da) * rr, cy + np.sin(a + da) * rr))
    f.part(poly(pts), colour, tex="hard", drop=0.3)
    f.part(ell(cx, cy, r * 0.55), darker(colour, 0.82), tex="hard", drop=0)
    f.ink(ell(cx, cy, r * 0.18))


def clockworks():
    """Huge clockwork machine: wooden cabinet, brass gears, two booths with grilles and a dial."""
    f = Fig()
    floor_shadow(f, 0.5, 0.93, 0.44, 0.05, 0.45)
    wood = (104, 70, 44)
    cab = f.part(rrect(0.06, 0.38, 0.94, 0.94, 0.03), wood, tex="cloth", drop=0.35)
    shade_lower(f, cab, 0.6, 0.94, 0.3)
    for y in (0.5, 0.62, 0.74, 0.86):
        f.ink(line([(0.06, y), (0.94, y)], 0.004), darker(wood, 0.6))
    # Pipes along the top
    f.part(rrect(0.08, 0.34, 0.92, 0.39, 0.02), (150, 120, 70), tex="hard", drop=0.2)
    # Booths: Intake and Output, each with a mesh door
    for x0 in (0.1, 0.62):
        f.part(rrect(x0, 0.46, x0 + 0.28, 0.93, 0.02), (120, 112, 100), tex="hard", drop=0.3)
        door = f.mask(rrect(x0 + 0.04, 0.53, x0 + 0.24, 0.9, 0.01))
        f._paint(door, (30, 28, 26))
        for k in range(9):
            y = 0.55 + k * 0.04
            f.glaze(f.mask(line([(x0 + 0.04, y), (x0 + 0.24, y)], 0.004)) * door, (110, 104, 96), 0.7)
        for k in range(5):
            x = x0 + 0.06 + k * 0.04
            f.glaze(f.mask(line([(x, 0.53), (x, 0.9)], 0.004)) * door, (110, 104, 96), 0.7)
        f.ink(rrect(x0 + 0.08, 0.475, x0 + 0.2, 0.51, 0.004), (220, 210, 180))
    # Gears
    brass = (196, 152, 70)
    gear(f, 0.5, 0.3, 0.13, brass, 12)
    gear(f, 0.3, 0.27, 0.085, darker(brass, 0.9), 9)
    gear(f, 0.7, 0.27, 0.085, darker(brass, 0.9), 9)
    gear(f, 0.42, 0.44, 0.05, lighter(brass, 1.1), 7)
    # The dial: cream face, five marks, a pointer and a big key
    f.part(ell(0.5, 0.66, 0.085), (150, 120, 60), tex="hard", drop=0.3)
    f.part(ell(0.5, 0.66, 0.068), (232, 222, 196), tex="hard", outline=False)
    for k in range(5):
        a = np.pi * (1.1 + 0.2 * k)
        f.ink(line([(0.5 + np.cos(a) * 0.05, 0.66 + np.sin(a) * 0.05),
                    (0.5 + np.cos(a) * 0.065, 0.66 + np.sin(a) * 0.065)], 0.006))
    f.ink(line([(0.5, 0.66), (0.535, 0.62)], 0.01), (160, 30, 26))
    f.ink(ell(0.5, 0.66, 0.012))
    f.part(rrect(0.47, 0.76, 0.53, 0.84, 0.01), brass, tex="hard", drop=0.2)
    f.save("914")


# ---------------------------------------------------------------- SCP-131

def eye_pods():
    """Two little teardrop creatures, one big glossy eye each, rolling on a single wheel."""
    f = Fig()
    for cx, col, s in [(0.34, (236, 150, 54), 1.0), (0.67, (80, 150, 226), 0.92)]:
        floor_shadow(f, cx, 0.94, 0.11 * s, 0.025, 0.35)
        f.part(ell(cx, 0.9, 0.05 * s, 0.045 * s), (40, 40, 44), tex="hard", drop=0.2)     # wheel
        tip = 0.48 + (1 - s) * 0.2
        body = f.part(lambda d, cx=cx, s=s, tip=tip: (
            d.polygon([P(cx, tip), P(cx + 0.13 * s, 0.76), P(cx - 0.13 * s, 0.76)], fill=255),
            d.ellipse([P(cx - 0.14 * s, 0.63), P(cx + 0.14 * s, 0.91)], fill=255)), col, tex="hard", drop=0.3)
        shade_lower(f, body, 0.75, 0.92, 0.3)
        ey = 0.77
        f.part(ell(cx, ey, 0.075 * s), (250, 250, 246), tex="hard", drop=0.15)
        f.part(ell(cx + 0.012, ey + 0.008, 0.045 * s), darker(col, 0.55), outline=False)
        f.part(ell(cx + 0.012, ey + 0.008, 0.026 * s), (14, 14, 18), outline=False)
        gloss(f, cx - 0.008, ey - 0.012, 0.014 * s, 0.011 * s, 0.95)
    f.save("131")


# ---------------------------------------------------------------- SCP-999

def tickle_monster():
    """Big friendly orange slime: translucent edge, glossy top, happy face."""
    f = Fig()
    floor_shadow(f, 0.5, 0.94, 0.34, 0.045, 0.4)
    orange = (246, 140, 34)
    blob = f.part(lambda d: (d.ellipse([P(0.16, 0.5), P(0.84, 0.96)], fill=255),
                             d.ellipse([P(0.3, 0.42), P(0.7, 0.7)], fill=255)), orange, tex="hard", drop=0.2)
    # Translucent: lighter inner glow, darker deeper bottom
    f.glaze(blur(f.mask(ell(0.5, 0.72, 0.24, 0.14)), 0.04), (255, 196, 90), 0.45)
    shade_lower(f, blob, 0.8, 0.96, 0.3)
    gloss(f, 0.38, 0.55, 0.07, 0.035, 0.75)
    gloss(f, 0.62, 0.52, 0.025, 0.015, 0.6)
    # Little bubbles inside
    for cx, cy, r in [(0.3, 0.8, 0.014), (0.66, 0.84, 0.01), (0.7, 0.72, 0.016)]:
        f.glaze(f.mask(ell(cx, cy, r)), (255, 220, 150), 0.7)
    # Face: shiny eyes and a wide smile, rosy cheeks
    for sx in (-1, 1):
        f.ink(ell(0.5 + sx * 0.08, 0.68, 0.026, 0.032))
        gloss(f, 0.5 + sx * 0.08 - 0.007, 0.668, 0.008, 0.008, 0.9)
        f.glaze(blur(f.mask(ell(0.5 + sx * 0.15, 0.75, 0.035, 0.02)), 0.01), (240, 80, 60), 0.4)
    f.ink(lambda d: d.arc([P(0.43, 0.7), P(0.57, 0.8)], 15, 165, fill=255, width=int(0.014 * S)))
    f.save("999")


# ---------------------------------------------------------------- SCP-500

def panacea():
    """Small amber pill jar on a steel pedestal under a glass dome."""
    f = Fig()
    floor_shadow(f, 0.5, 0.94, 0.22, 0.035, 0.4)
    ped = f.part(rrect(0.3, 0.72, 0.7, 0.95, 0.02), (118, 120, 128), tex="hard", drop=0.3)
    shade_lower(f, ped, 0.75, 0.95, 0.3)
    f.part(rrect(0.26, 0.68, 0.74, 0.74, 0.015), (150, 152, 160), tex="hard", drop=0.2)
    f.ink(rrect(0.42, 0.8, 0.58, 0.86, 0.005), (220, 200, 90))                    # label plate
    # Jar
    f.part(rrect(0.38, 0.46, 0.62, 0.7, 0.04), (196, 116, 34), tex="hard", drop=0.25)
    f.glaze(blur(f.mask(rrect(0.4, 0.48, 0.6, 0.69, 0.03)), 0.01), (240, 150, 50), 0.35)
    for cx, cy in [(0.44, 0.63), (0.5, 0.66), (0.56, 0.62), (0.47, 0.6), (0.54, 0.665)]:
        f.glaze(f.mask(ell(cx, cy, 0.018, 0.011)), (190, 24, 24), 0.9)                  # pills seen through amber
    f.glaze(f.mask(rrect(0.41, 0.52, 0.59, 0.57, 0.0)), (242, 238, 226), 1.0)           # label
    f.glaze(f.mask(line([(0.47, 0.545), (0.53, 0.545)], 0.006)), (170, 30, 30), 1.0)
    f.glaze(f.mask(line([(0.5, 0.528), (0.5, 0.562)], 0.006)), (170, 30, 30), 1.0)
    f.glaze(f.mask(line([(0.405, 0.6), (0.405, 0.67)], 0.01)), (255, 230, 190), 0.6)    # shine
    f.part(rrect(0.37, 0.42, 0.63, 0.47, 0.012), (236, 236, 232), tex="hard", drop=0.2)
    # Glass dome: outline only, faint tint and a reflection
    dome = f.mask(lambda d: (d.ellipse([P(0.3, 0.3), P(0.7, 0.58)], fill=255),
                             d.rectangle([P(0.3, 0.44), P(0.7, 0.69)], fill=255)))
    f.glaze(dome, (200, 230, 240), 0.12)
    f.img[..., 3] = np.maximum(f.img[..., 3], dome * 60)
    edge = np.clip(dome - np.asarray(Image.fromarray((dome * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(9)),
                                     np.float32) / 255.0, 0, 1)
    f._paint(edge * 0.8, (220, 236, 240))
    f.glaze(f.mask(line([(0.35, 0.47), (0.37, 0.38), (0.42, 0.34)], 0.012)), (255, 255, 255), 0.6)
    f.save("500")


# ---------------------------------------------------------------- unknown

def unknown():
    """Sealed Foundation transport crate."""
    f = Fig()
    floor_shadow(f, 0.5, 0.94, 0.32, 0.04, 0.45)
    crate = f.part(rrect(0.18, 0.46, 0.82, 0.95, 0.02), (84, 90, 80), tex="hard", drop=0.3)
    shade_lower(f, crate, 0.7, 0.95, 0.3)
    f.part(rrect(0.18, 0.46, 0.82, 0.52, 0.01), (64, 68, 60), tex="hard", drop=0.2)
    for x in (0.2, 0.78):
        f.part(rrect(x, 0.46, x + 0.02, 0.95, 0.005), (60, 64, 58), drop=0)
    # Hazard band and warning label
    band = f.mask(rrect(0.2, 0.86, 0.8, 0.91, 0.0))
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
    stripes = ((np.floor((xx + yy) / 0.04) % 2) == 0).astype(np.float32)
    f._paint(band, (30, 30, 30))
    f._paint(band * stripes, (230, 190, 40))
    f.part(rrect(0.36, 0.6, 0.64, 0.78, 0.01), (236, 232, 220), drop=0.1)
    f.ink(poly([(0.5, 0.62), (0.58, 0.76), (0.42, 0.76)]), (200, 40, 30))
    f.ink(line([(0.5, 0.665), (0.5, 0.715)], 0.01), (250, 250, 250))
    f.ink(ell(0.5, 0.74, 0.006), (250, 250, 250))
    f.save("unknown")


if __name__ == "__main__":
    for fn in [sculpture, old_man, shy_guy, plague_doctor, clockworks, eye_pods, tickle_monster, panacea, unknown]:
        fn()
    print("done")
