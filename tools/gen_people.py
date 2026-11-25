#!/usr/bin/env python3
"""Generates the personnel sprites in assets/people/.

    python3 tools/gen_people.py

Colony-sim style characters (think Prison Architect / RimWorld): seen from the
front, a big round head on a rounded body, bold dark outlines, flat colours with
one shade and one highlight. Three directions per character: s (front), n (back)
and e (side); the game mirrors e for west. No legs: they bob as they walk.

Files: <role>_<variant>_<dir>.png, 128x128, feet at about 93% of the height.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "people")
TILE = 128
K = 4
S = TILE * K
OUTLINE = (26, 21, 19)
OUT_W = 0.022          # outline width, in tiles

SKIN = [(236, 192, 160), (190, 136, 98), (122, 82, 56)]
HAIR = [(48, 36, 30), (120, 78, 44), (196, 170, 112)]


def P(x, y):
    return (x * S, y * S)


class Fig:
    """A character built from flat, outlined parts painted back to front."""

    def __init__(self):
        self.img = np.zeros((S, S, 4), np.float32)

    def mask(self, fn):
        m = Image.new("L", (S, S), 0)
        fn(ImageDraw.Draw(m))
        return np.asarray(m, np.float32) / 255.0

    def part(self, fn, colour, shade=0.18, light=0.1, outline=True, clip=None):
        m = self.mask(fn)
        if clip is not None:
            m = m * clip
        if m.max() <= 0:
            return m
        if outline:
            r = int(OUT_W * S)
            dil = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(r * 2 + 1)),
                             np.float32) / 255.0
            self._paint(dil, OUTLINE)
        base = np.array(colour, np.float32)
        self._paint(m, base)
        if shade:
            # Cel shading: crescent on the lower right, rim light on the upper left
            k = int(0.05 * S)
            shifted = np.roll(np.roll(m, -k, 0), -k, 1)
            cres = np.clip(m - shifted, 0, 1)
            cres = np.asarray(Image.fromarray((cres * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)),
                              np.float32) / 255.0 * m
            self._paint(cres, base * (1 - shade))
        if light:
            k = int(0.03 * S)
            shifted = np.roll(np.roll(m, k, 0), k, 1)
            rim = np.clip(m - shifted, 0, 1) * m
            self._paint(rim * 0.8, np.minimum(base * (1 + light) + 12, 255))
        return m

    def _paint(self, m, colour):
        c = np.asarray(colour, np.float32)
        a = m[..., None]
        self.img[..., :3] = self.img[..., :3] * (1 - a) + c * a
        self.img[..., 3] = np.maximum(self.img[..., 3], m * 255)

    def save(self, name):
        os.makedirs(OUT, exist_ok=True)
        img = Image.fromarray(np.clip(self.img, 0, 255).astype(np.uint8), "RGBA")
        img = img.resize((TILE, TILE), Image.LANCZOS)
        img.save(os.path.join(OUT, name + ".png"))


# ---------------------------------------------------------------- shapes

def ell(cx, cy, rx, ry):
    return lambda d: d.ellipse([P(cx - rx, cy - ry), P(cx + rx, cy + ry)], fill=255)


def rrect(x0, y0, x1, y1, r):
    return lambda d: d.rounded_rectangle([P(x0, y0), P(x1, y1)], radius=r * S, fill=255)


def poly(pts):
    return lambda d: d.polygon([P(*p) for p in pts], fill=255)


def line(pts, w):
    return lambda d: d.line([P(*p) for p in pts], fill=255, width=max(1, int(w * S)), joint="curve")


def darker(c, f=0.75):
    return tuple(min(255, int(v * f)) for v in c)


# ---------------------------------------------------------------- body plan
# Head centre (0.5, 0.33); body from y 0.47 to 0.93.

HEAD = (0.5, 0.33, 0.205, 0.185)
TORSO_TOP, TORSO_BOT = 0.47, 0.93


def torso(f, colour, view, flare=0.0):
    if view == "e":
        return f.part(rrect(0.33, TORSO_TOP, 0.67, TORSO_BOT, 0.12), colour)
    top_w, bot_w = 0.26, 0.23 + flare
    return f.part(poly([(0.5 - top_w, TORSO_TOP + 0.05), (0.5 - top_w + 0.06, TORSO_TOP),
                        (0.5 + top_w - 0.06, TORSO_TOP), (0.5 + top_w, TORSO_TOP + 0.05),
                        (0.5 + bot_w, TORSO_BOT - 0.03), (0.5 + bot_w - 0.04, TORSO_BOT),
                        (0.5 - bot_w + 0.04, TORSO_BOT), (0.5 - bot_w, TORSO_BOT - 0.03)]), colour)


def arms(f, sleeve, skin, view, front=True):
    """front=False draws only the arm hidden behind the body (side view)."""
    if view == "e":
        if not front:
            f.part(rrect(0.36, 0.52, 0.48, 0.82, 0.06), darker(sleeve, 0.8))
            return
        f.part(rrect(0.46, 0.52, 0.6, 0.84, 0.07), sleeve)
        f.part(ell(0.53, 0.86, 0.055, 0.05), skin)
        return
    for sx in (-1, 1):
        x = 0.5 + sx * 0.255
        f.part(rrect(x - 0.065, 0.5, x + 0.065, 0.83, 0.065), sleeve)
        f.part(ell(x, 0.86, 0.058, 0.052), skin)


def head(f, skin, view):
    cx, cy, rx, ry = HEAD
    if view == "e":
        f.part(ell(cx + 0.01, cy, rx * 0.9, ry), skin)
        f.part(ell(cx + rx * 0.85, cy + 0.03, 0.035, 0.03), skin, shade=0.1, light=0)          # nose
        f.part(ell(cx - 0.04, cy + 0.01, 0.035, 0.045), darker(skin, 0.85), shade=0, light=0)  # ear
    else:
        f.part(ell(cx, cy, rx, ry), skin)
        if view == "s":
            for sx in (-1, 1):
                f.part(ell(cx + sx * rx * 0.98, cy + 0.02, 0.03, 0.045), skin, shade=0.1, light=0)


def face(f, view, glasses=False, frown=False):
    cx, cy, rx, ry = HEAD
    ink = dict(shade=0, light=0, outline=False)
    if view == "s":
        for sx in (-1, 1):
            f.part(ell(cx + sx * 0.075, cy + 0.025, 0.022, 0.028), OUTLINE, **ink)
        mouth = [(cx - 0.04, cy + 0.11), (cx + 0.04, cy + 0.11)] if not frown else \
            [(cx - 0.045, cy + 0.12), (cx, cy + 0.105), (cx + 0.045, cy + 0.12)]
        f.part(line(mouth, 0.014), (70, 50, 44), **ink)
        if glasses:
            for sx in (-1, 1):
                f.part(lambda d, sx=sx: d.ellipse([P(cx + sx * 0.075 - 0.05, cy - 0.02),
                                                   P(cx + sx * 0.075 + 0.05, cy + 0.07)], outline=255,
                                                  width=int(0.013 * S)), OUTLINE, **ink)
            f.part(line([(cx - 0.025, cy + 0.02), (cx + 0.025, cy + 0.02)], 0.012), OUTLINE, **ink)
    elif view == "e":
        f.part(ell(cx + rx * 0.5, cy + 0.025, 0.02, 0.028), OUTLINE, **ink)
        f.part(line([(cx + rx * 0.45, cy + 0.11), (cx + rx * 0.7, cy + 0.11)], 0.013), (70, 50, 44), **ink)
        if glasses:
            f.part(lambda d: d.ellipse([P(cx + rx * 0.5 - 0.05, cy - 0.02), P(cx + rx * 0.5 + 0.05, cy + 0.07)],
                                       outline=255, width=int(0.013 * S)), OUTLINE, **ink)
            f.part(line([(cx + rx * 0.45, cy + 0.02), (cx - 0.05, cy + 0.0)], 0.01), OUTLINE, **ink)


def hair(f, colour, style, view):
    """style 0 short crop, 1 side-swept, 2 long/bob, 3 buzz."""
    cx, cy, rx, ry = HEAD
    hm = f.mask(ell(cx, cy, rx + 0.012, ry + 0.012))
    if view == "n":
        low = {0: 0.13, 1: 0.14, 2: 0.2, 3: 0.08}[style]
        if style == 2:
            f.part(rrect(cx - rx - 0.01, cy - 0.02, cx + rx + 0.01, cy + 0.2, 0.08), colour)
        f.part(lambda d: d.ellipse([P(cx - rx - 0.012, cy - ry - 0.015), P(cx + rx + 0.012, cy + low)], fill=255),
               colour)
        return
    if view == "e":
        # Rounded cap following the skull: covers the crown and the back of the head,
        # stops above the eye at the front
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S
        head_m = f.mask(ell(cx + 0.01, cy, rx * 0.9 + 0.018, ry + 0.018))
        front_line = cy - 0.045 + np.clip((cx - 0.02 - xx) / (rx * 0.9), 0, 1) * {0: 0.16, 1: 0.15, 2: 0.22,
                                                                                   3: 0.1}[style]
        cap_m = head_m * (yy < front_line)
        if style == 2:
            f.part(rrect(cx - rx * 0.92, cy - 0.04, cx - 0.02, cy + 0.2, 0.07), colour)
        m = cap_m.astype(np.float32)
        f.part(lambda d: d.rectangle([0, 0, S, S], fill=255), colour, clip=m)
        if style == 1:
            f.part(poly([(cx + 0.02, cy - ry * 0.75), (cx + rx * 0.75, cy - ry * 0.55), (cx + rx * 0.55, cy - 0.04),
                         (cx + 0.05, cy - 0.07)]), colour, shade=0.1, clip=head_m)
        return
    # Front
    if style == 3:
        f.part(lambda d: d.chord([P(cx - rx, cy - ry), P(cx + rx, cy + ry * 0.6)], 180, 360, fill=255), colour,
               clip=hm)
        return
    if style == 2:
        for sx in (-1, 1):
            f.part(rrect(cx + sx * rx - 0.05, cy - 0.05, cx + sx * rx + 0.05, cy + 0.2, 0.05), colour)
    fringe = {0: [(cx - rx - 0.01, cy - 0.01), (cx - rx * 0.6, cy - ry * 0.6), (cx, cy - ry * 0.55),
                  (cx + rx * 0.6, cy - ry * 0.6), (cx + rx + 0.01, cy - 0.01), (cx + rx + 0.03, cy - ry - 0.02),
                  (cx - rx - 0.03, cy - ry - 0.02)],
              1: [(cx - rx - 0.01, cy + 0.02), (cx - rx * 0.5, cy - ry * 0.35), (cx + rx * 0.3, cy - ry * 0.75),
                  (cx + rx + 0.01, cy - 0.02), (cx + rx + 0.03, cy - ry - 0.02), (cx - rx - 0.03, cy - ry - 0.02)],
              2: [(cx - rx - 0.01, cy + 0.04), (cx - rx * 0.4, cy - ry * 0.5), (cx + rx * 0.4, cy - ry * 0.5),
                  (cx + rx + 0.01, cy + 0.04), (cx + rx + 0.03, cy - ry - 0.02), (cx - rx - 0.03, cy - ry - 0.02)]}
    top = f.mask(lambda d: d.ellipse([P(cx - rx - 0.015, cy - ry - 0.02), P(cx + rx + 0.015, cy + 0.15)], fill=255))
    f.part(poly(fringe[style]), colour, clip=top)


# ---------------------------------------------------------------- roles

def dclass(v, view):
    f = Fig()
    skin = SKIN[v]
    jump = (232, 118, 34)
    flat = dict(shade=0, light=0, outline=False)
    if view == "e":
        arms(f, jump, skin, view, front=False)
    torso(f, jump, view)
    if view == "s":
        f.part(poly([(0.42, 0.47), (0.5, 0.56), (0.58, 0.47)]), darker(jump, 0.8), shade=0)       # collar
        f.part(rrect(0.54, 0.6, 0.68, 0.67, 0.01), (235, 232, 220), shade=0.05)                    # number tag
        f.part(line([(0.565, 0.635), (0.655, 0.635)], 0.012), OUTLINE, **flat)
        f.part(line([(0.5, 0.56), (0.5, 0.92)], 0.01), darker(jump, 0.7), **flat)
    elif view == "n":
        f.part(rrect(0.37, 0.56, 0.63, 0.78, 0.02), (235, 232, 220), shade=0.05)
        f.part(line([(0.44, 0.6), (0.44, 0.74), (0.5, 0.74), (0.55, 0.7), (0.55, 0.64), (0.5, 0.6), (0.44, 0.6)],
                    0.022), OUTLINE, **flat)                                                          # stencilled D
    arms(f, jump, skin, view)
    head(f, skin, view)
    face(f, view, frown=True)
    hair(f, HAIR[0] if v != 2 else (30, 24, 20), 3, view)
    return f


def researcher(v, view):
    f = Fig()
    skin = SKIN[v]
    coat = (238, 238, 232)
    flat = dict(shade=0, light=0, outline=False)
    if view == "e":
        arms(f, coat, skin, view, front=False)
    torso(f, coat, view, flare=0.03)
    if view == "s":
        f.part(poly([(0.43, 0.47), (0.57, 0.47), (0.53, 0.7), (0.47, 0.7)]), (150, 186, 222), shade=0.1)   # shirt
        f.part(poly([(0.485, 0.5), (0.515, 0.5), (0.525, 0.66), (0.5, 0.7), (0.475, 0.66)]), (170, 36, 40),
               shade=0.1, light=0)                                                                      # tie
        for sx in (-1, 1):
            f.part(poly([(0.5 + sx * 0.07, 0.47), (0.5 + sx * 0.01, 0.72), (0.5 + sx * 0.12, 0.6)]), coat,
                   shade=0.08)                                                                          # lapels
        f.part(rrect(0.31, 0.62, 0.41, 0.66, 0.01), darker(coat, 0.85), shade=0, light=0)                # pocket
        f.part(line([(0.33, 0.6), (0.33, 0.64)], 0.012), (40, 70, 160), **flat)
    elif view == "n":
        f.part(line([(0.5, 0.75), (0.5, 0.93)], 0.01), darker(coat, 0.8), **flat)
    arms(f, coat, skin, view)
    if view == "e":
        # Clipboard held in front
        f.part(rrect(0.56, 0.6, 0.72, 0.8, 0.01), (150, 105, 60), shade=0.1)
        f.part(rrect(0.58, 0.63, 0.7, 0.78, 0.005), (245, 245, 238), shade=0, light=0)
    head(f, skin, view)
    face(f, view, glasses=v != 1)
    hair(f, HAIR[(v + 1) % 3] if v != 2 else (150, 150, 150), [1, 2, 0][v], view)
    return f


def janitor(v, view):
    f = Fig()
    skin = SKIN[v]
    shirt = (160, 160, 150)
    overall = (58, 102, 128)
    if view == "e":
        arms(f, shirt, skin, view, front=False)
    torso(f, shirt, view)
    if view == "e":
        f.part(rrect(0.34, 0.6, 0.66, 0.93, 0.1), overall)
    else:
        f.part(poly([(0.31, 0.6), (0.69, 0.6), (0.72, 0.9), (0.68, 0.93), (0.32, 0.93), (0.28, 0.9)]), overall)
        for sx in (-1, 1):
            f.part(line([(0.5 + sx * 0.12, 0.47), (0.5 + sx * 0.12, 0.62)], 0.04), overall, shade=0, light=0)
        if view == "s":
            f.part(rrect(0.41, 0.66, 0.59, 0.76, 0.015), darker(overall, 0.85), shade=0, light=0)       # bib pocket
            for sx in (-1, 1):
                f.part(ell(0.5 + sx * 0.12, 0.61, 0.016, 0.016), (210, 190, 120), shade=0, light=0)
    arms(f, shirt, skin, view)
    head(f, skin, view)
    face(f, view)
    hair(f, HAIR[v], 0, view)
    # Cap, brim to the front (or pointing forward in the side view)
    cx, cy, rx, ry = HEAD
    cap_c = (48, 84, 112)
    f.part(lambda d: d.chord([P(cx - rx - 0.01, cy - ry - 0.03), P(cx + rx + 0.01, cy + ry * 0.4)], 180, 360,
                             fill=255), cap_c)
    if view == "s":
        f.part(ell(cx, cy - 0.04, rx * 0.85, 0.035), darker(cap_c, 0.8), shade=0)
    elif view == "e":
        f.part(rrect(cx + 0.06, cy - 0.06, cx + rx + 0.1, cy - 0.02, 0.02), darker(cap_c, 0.8), shade=0)
    return f


def guard(v, view):
    f = Fig()
    skin = SKIN[v]
    uni = (40, 48, 62)
    vest = (28, 30, 34)
    if view == "e":
        arms(f, uni, skin, view, front=False)
    torso(f, uni, view)
    if view == "e":
        f.part(rrect(0.32, 0.5, 0.68, 0.84, 0.08), vest)
    else:
        f.part(poly([(0.28, 0.52), (0.72, 0.52), (0.71, 0.84), (0.29, 0.84)]), vest)
        if view == "s":
            for x in (0.36, 0.5, 0.64):
                f.part(rrect(x - 0.05, 0.68, x + 0.05, 0.78, 0.01), darker(vest, 1.3), shade=0.1)        # pouches
            f.part(rrect(0.34, 0.56, 0.46, 0.6, 0.005), (215, 215, 205), shade=0, light=0)               # name strip
        else:
            f.part(rrect(0.34, 0.58, 0.66, 0.64, 0.005), (215, 215, 205), shade=0, light=0)              # back strip
    f.part(rrect(0.27 if view != "e" else 0.33, 0.84, 0.73 if view != "e" else 0.67, 0.88, 0.01), (20, 20, 22),
           shade=0)                                                                                     # belt
    arms(f, uni, skin, view)
    if view != "n":
        # Rifle held across the body
        gun = (22, 22, 25)
        if view == "s":
            f.part(poly([(0.26, 0.76), (0.3, 0.72), (0.74, 0.6), (0.76, 0.64)]), gun, shade=0.1)
        else:
            f.part(rrect(0.44, 0.64, 0.86, 0.7, 0.01), gun, shade=0.1)
            f.part(rrect(0.5, 0.69, 0.56, 0.78, 0.01), gun, shade=0)
    head(f, skin, view)
    face(f, view)
    if view == "n":
        hair(f, HAIR[v] if v != 2 else (30, 24, 20), 3, view)
    # Helmet with a visor
    cx, cy, rx, ry = HEAD
    helm = (52, 56, 60)
    f.part(lambda d: d.chord([P(cx - rx - 0.03, cy - ry - 0.05), P(cx + rx + 0.03, cy + ry * 0.55)], 180, 360,
                             fill=255), helm)
    f.part(rrect(cx - rx - 0.03, cy - 0.04, cx + rx + 0.03, cy - 0.005, 0.01), darker(helm, 0.8), shade=0)
    if view == "s":
        f.part(rrect(cx - 0.11, cy - 0.12, cx + 0.11, cy - 0.06, 0.02), (90, 120, 150), shade=0.2, light=0.4)
    return f


ROLES = {"dclass": dclass, "researcher": researcher, "janitor": janitor, "guard": guard}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    # Old single-direction sprites from the overhead style are no longer used
    for old in os.listdir(OUT):
        if old.count("_") == 1 and old.endswith(".png"):
            os.remove(os.path.join(OUT, old))
    for name, fn in ROLES.items():
        for v in range(3):
            for view in ("s", "n", "e"):
                fn(v, view).save("%s_%d_%s" % (name, v, view))
        print("wrote", name)
