#!/usr/bin/env python3
"""Generates the personnel sprites in assets/people/.

    python3 tools/gen_people.py

Top-down figures facing the bottom of the image (the game rotates them to
their walking direction). Uses the height-lit renderer from gen_furniture, so
heads, shoulders and helmets get proper light and shade. Feet are drawn in
game so they can step. Each role has a few variants (skin, hair).
"""
import os

import numpy as np

import gen_furniture as gf
from gen_furniture import Sprite, ell, lines, poly, rrect, mat_fabric, mat_plastic, mat_metal

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "people")

SKIN = [(0.87, 0.7, 0.58), (0.68, 0.5, 0.36), (0.42, 0.29, 0.2)]
HAIR = [(0.12, 0.09, 0.07), (0.38, 0.25, 0.14), (0.55, 0.53, 0.5)]


def body(s, cloth, seed, shoulder_w=0.25, sleeve=None):
    """Shoulders and upper arms, seen from above."""
    sleeve = cloth if sleeve is None else sleeve
    for sx in (-1, 1):
        s.part(ell(0.5 + sx * (shoulder_w - 0.02), 0.52, 0.065, 0.1), mat_fabric(s, sleeve, seed + 1, 0.008),
               0.62, round=0.06, dome=True)
    torso = s.part(ell(0.5, 0.5, shoulder_w, 0.13), mat_fabric(s, cloth, seed, 0.008), 0.72, round=0.1, dome=True)
    return torso


def hands(s, skin, fwd=0.62, spread=0.22):
    for sx in (-1, 1):
        s.part(ell(0.5 + sx * spread, fwd, 0.04), skin, 0.7, round=0.04, dome=True, spec=0.15)


def head(s, skin, hair, seed, hair_cover=1.0, glasses=False, bald=False):
    """Head from above: hair over the crown and back (top), face edge toward the bottom."""
    s.part(ell(0.5, 0.49, 0.105, 0.115), skin, 1.0, round=0.1, dome=True, spec=0.15)
    s.part(ell(0.5, 0.585, 0.025, 0.02), [c * 0.92 for c in skin], 0.93, round=0.02, dome=True)   # nose
    for sx in (-1, 1):
        s.part(ell(0.5 + sx * 0.105, 0.5, 0.018, 0.028), [c * 0.9 for c in skin], 0.92, round=0.015, dome=True)
    if not bald:
        yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32) / gf.T
        cover = s.mask(ell(0.5, 0.48, 0.108, 0.115)) * (yy < 0.4 + hair_cover * 0.15 - 0.03 * np.abs(xx - 0.5) / 0.1)
        hm = s.part(cover.astype(np.float32), mat_fabric(s, hair, seed, 0.004), 1.04, round=0.08, dome=True,
                    spec=0.25, gloss=25)
        strands = gf._n(s, 1.0, seed + 5, 1.0, 8.0)
        s.bump(hm, 0.02, strands)
    if glasses:
        for sx in (-1, 1):
            s.part(gf.ring(0.5 + sx * 0.045, 0.585, 0.012, 0.02), (0.1, 0.1, 0.1), 1.02, round=0.0, spec=0.6)
        s.part(lines([(0.485, 0.585), (0.515, 0.585)], 0.006), (0.1, 0.1, 0.1), 1.02, round=0.0)


def dclass(v):
    s = Sprite(1, 1)
    orange = (0.86, 0.42, 0.12)
    body(s, orange, 10 + v)
    # Stencilled number patch on the back (top)
    s.part(rrect(0.42, 0.4, 0.58, 0.44, 0.005), (0.9, 0.88, 0.8), 0.74, round=0.0, set_alpha=False)
    hands(s, SKIN[v])
    head(s, SKIN[v], [c * 0.8 + 0.08 for c in HAIR[v % 2]], 20 + v, hair_cover=0.9)      # buzz cut
    s.save_to(OUT, "dclass_%d" % v)


def researcher(v):
    s = Sprite(1, 1)
    coat = (0.9, 0.9, 0.88)
    body(s, coat, 30 + v, shoulder_w=0.255)
    # Open lab coat: shirt and tie showing at the front (bottom)
    s.part(poly([(0.44, 0.56), (0.56, 0.56), (0.53, 0.63), (0.47, 0.63)]), (0.55, 0.65, 0.78), 0.74, round=0.01)
    s.part(lines([(0.5, 0.57), (0.5, 0.63)], 0.016), (0.45, 0.08, 0.1), 0.75, round=0.006)
    # Clipboard in the right hand
    s.part(rrect(0.62, 0.6, 0.78, 0.74, 0.008), (0.55, 0.4, 0.25), 0.78, round=0.006)
    s.part(rrect(0.64, 0.62, 0.76, 0.73, 0.004), (0.94, 0.94, 0.9), 0.79, round=0.0)
    s.part(rrect(0.67, 0.6, 0.73, 0.62, 0.003), (0.7, 0.7, 0.72), 0.8, round=0.0, spec=0.7)
    hands(s, SKIN[v], 0.62, 0.21)
    head(s, SKIN[v], HAIR[(v + 1) % 3], 40 + v, glasses=v != 1)
    s.save_to(OUT, "researcher_%d" % v)


def janitor(v):
    s = Sprite(1, 1)
    cover = (0.22, 0.3, 0.36)
    body(s, cover, 50 + v)
    # Mop held forward and to the side
    s.part(lines([(0.68, 0.56), (0.62, 0.92)], 0.02), (0.62, 0.55, 0.42), 0.8, round=0.01, spec=0.3)
    s.part(ell(0.61, 0.94, 0.07, 0.04), mat_fabric(s, (0.75, 0.73, 0.65), 51), 0.25, round=0.03, dome=True)
    hands(s, SKIN[v], 0.6, 0.2)
    # Cap with the brim toward the front
    head(s, SKIN[v], HAIR[v], 60 + v, hair_cover=0.9)
    s.part(ell(0.5, 0.47, 0.1, 0.1), mat_fabric(s, (0.18, 0.24, 0.3), 61, 0.005), 1.1, round=0.08, dome=True)
    s.part(lambda d, P: d.chord([P(0.41, 0.48), P(0.59, 0.64)], 0, 180, fill=255), (0.16, 0.21, 0.27), 1.05,
           round=0.02)
    s.save_to(OUT, "janitor_%d" % v)


def guard(v):
    s = Sprite(1, 1)
    black = (0.13, 0.14, 0.15)
    body(s, black, 70 + v, shoulder_w=0.27)
    # Tactical vest with pouches and a shoulder light
    s.part(ell(0.5, 0.5, 0.2, 0.11), mat_fabric(s, (0.2, 0.21, 0.2), 71, 0.01), 0.78, round=0.06, dome=True)
    for x in (0.38, 0.46, 0.54, 0.62):
        s.part(rrect(x - 0.03, 0.57, x + 0.03, 0.61, 0.006), (0.17, 0.18, 0.17), 0.8, round=0.01)
    s.part(rrect(0.3, 0.42, 0.36, 0.46, 0.005), (0.85, 0.85, 0.8), 0.82, round=0.005, spec=0.6)
    # Rifle held across the front
    gun = mat_metal(s, (0.08, 0.08, 0.09), 72, brushed=False)
    s.part(poly([(0.36, 0.6), (0.4, 0.58), (0.66, 0.78), (0.62, 0.8)]), gun, 0.82, round=0.01, spec=0.5)
    s.part(lines([(0.62, 0.77), (0.7, 0.86)], 0.012), gun, 0.83, round=0.005, spec=0.6)
    hands(s, SKIN[v], 0.62, 0.15)
    # Helmet with a visor at the front
    s.part(ell(0.5, 0.48, 0.125, 0.13), mat_plastic(s, (0.16, 0.17, 0.17), 73), 1.12, round=0.12, dome=True,
           spec=0.4, gloss=25)
    s.part(lambda d, P: d.chord([P(0.4, 0.5), P(0.6, 0.63)], 0, 180, fill=255), (0.05, 0.06, 0.08), 1.08,
           round=0.01, spec=0.9, gloss=80)
    s.part(rrect(0.47, 0.37, 0.53, 0.4, 0.004), (0.7, 0.7, 0.66), 1.2, round=0.0)
    s.save_to(OUT, "guard_%d" % v)


def _save_to(self, out, name):
    from PIL import Image
    os.makedirs(out, exist_ok=True)
    rgba = np.dstack([np.clip(self.render(), 0, 1), np.clip(self.a, 0, 1)])
    img = Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA")
    img = img.resize((self.w * gf.TILE, self.h * gf.TILE), Image.LANCZOS)
    img.save(os.path.join(out, name + ".png"))
    print("wrote", name)


Sprite.save_to = _save_to


if __name__ == "__main__":
    for v in range(3):
        for fn in (dclass, researcher, janitor, guard):
            fn(v)
            gf._cache.clear()
