#!/usr/bin/env python3
"""Generates the furniture sprites in assets/furniture/.

    python3 tools/gen_furniture.py

Top-down drawings, light from the top-left, front of each item facing the
bottom of the image (rotation 0 in game). 128 px per tile, drawn 4x larger and
downsampled. Electronics get an extra <name>_on.png with screens and LEDs lit.
Drop shadows are added in game, so they always fall the right way after rotation.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from gen_textures import noise, smoothstep

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "furniture")
TILE = 128
K = 4
T = TILE * K                 # canvas pixels per tile


class Sprite:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.H, self.W = h * T, w * T
        self.rgb = np.zeros((self.H, self.W, 3), np.float32)
        self.a = np.zeros((self.H, self.W), np.float32)

    # --- coordinates: (x, y) in tiles -> canvas pixels
    def P(self, x, y):
        return (x * T, y * T)

    def mask(self, fn):
        img = Image.new("L", (self.W, self.H), 0)
        fn(ImageDraw.Draw(img), self.P)
        return np.asarray(img, np.float32) / 255.0

    def put(self, m, colour, alpha=1.0):
        c = np.asarray(colour, np.float32)
        if c.ndim == 1:
            c = c[None, None, :]
        m = m * alpha
        self.rgb = self.rgb * (1 - m[..., None]) + c * m[..., None]
        self.a = np.maximum(self.a, m)

    def shade(self, m, colour, alpha=1.0):
        """Darken (colour < 1) or tint an existing area without touching alpha."""
        c = np.asarray(colour, np.float32)
        if c.ndim == 1:
            c = c[None, None, :]
        self.rgb = self.rgb * (1 - m[..., None] * alpha) + self.rgb * c * (m[..., None] * alpha)

    def add(self, m, colour):
        self.rgb += np.asarray(colour, np.float32)[None, None, :] * m[..., None]

    def bevel(self, m, width=0.02, strength=0.25):
        """Highlight on top-left edges, shadow on bottom-right edges of a shape."""
        px = max(1, int(width * T))
        soft = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(px * 0.6)),
                          np.float32) / 255.0
        hi = np.clip(soft - np.roll(np.roll(soft, px, 0), px, 1), 0, 1)
        lo = np.clip(soft - np.roll(np.roll(soft, -px, 0), -px, 1), 0, 1)
        self.rgb += (hi * strength * m)[..., None]
        self.rgb -= (lo * strength * 1.4 * m)[..., None]

    def noise_mul(self, m, amount, beta=2.0, seed=0, ax=1.0, ay=1.0):
        n = noise(self.H, self.W, beta, seed, ax, ay)
        self.rgb *= (1 + (n - 0.5) * 2 * amount * m)[..., None]

    def save(self, name):
        os.makedirs(OUT, exist_ok=True)
        rgba = np.dstack([np.clip(self.rgb, 0, 1), np.clip(self.a, 0, 1)])
        img = Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA")
        img = img.resize((self.w * TILE, self.h * TILE), Image.LANCZOS)
        img.save(os.path.join(OUT, name + ".png"))
        print("wrote", name)


# ---------------------------------------------------------------- shape helpers

def rrect(x0, y0, x1, y1, r):
    return lambda d, P: d.rounded_rectangle([P(x0, y0), P(x1, y1)], radius=r * T, fill=255)


def ell(cx, cy, rx, ry=None):
    ry = rx if ry is None else ry
    return lambda d, P: d.ellipse([P(cx - rx, cy - ry), P(cx + rx, cy + ry)], fill=255)


def poly(pts):
    return lambda d, P: d.polygon([P(*p) for p in pts], fill=255)


def lines(pts, width):
    return lambda d, P: d.line([P(*p) for p in pts], fill=255, width=int(width * T), joint="curve")


def box(s, x0, y0, x1, y1, colour, r=0.03, bevel=0.25, tex=0.0, seed=0, ax=1.0, ay=1.0, bw=0.02):
    m = s.mask(rrect(x0, y0, x1, y1, r))
    s.put(m, colour)
    if tex:
        s.noise_mul(m, tex, 2.0, seed, ax, ay)
    s.bevel(m, bw, bevel)
    return m


def paper(s, cx, cy, w, h, angle, seed, colour=(0.9, 0.89, 0.84)):
    c, sn = np.cos(angle), np.sin(angle)
    pts = [(cx + dx * c - dy * sn, cy + dx * sn + dy * c) for dx, dy in
           [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]]
    m = s.mask(poly(pts))
    s.put(m, colour)
    # Lines of text
    rng = np.random.default_rng(seed)
    for i in range(int(h / 0.035) - 2):
        ly = -h / 2 + 0.05 + i * 0.035
        lw = w * rng.uniform(0.5, 0.8)
        a = (cx + (-w / 2 + 0.04) * c - ly * sn, cy + (-w / 2 + 0.04) * sn + ly * c)
        b = (a[0] + lw * c, a[1] + lw * sn)
        s.put(s.mask(lines([a, b], 0.008)), (0.45, 0.45, 0.47), 0.7)
    s.bevel(m, 0.006, 0.12)


def wood(s, m, base, seed, ax=1.0, ay=14.0):
    s.put(m, base)
    s.noise_mul(m, 0.18, 1.6, seed, ax=ay, ay=ax)   # grain along x
    s.noise_mul(m, 0.08, 2.4, seed + 1)


# ---------------------------------------------------------------- items

def desk():
    s = Sprite(2, 1)
    m = s.mask(rrect(0.05, 0.1, 1.95, 0.92, 0.02))
    wood(s, m, (0.46, 0.36, 0.26), 11)
    s.bevel(m, 0.02, 0.22)
    # Darker front edge
    s.shade(s.mask(rrect(0.05, 0.86, 1.95, 0.92, 0.01)), (0.6, 0.6, 0.6))
    # Blotter, papers, folder, mug, pen
    box(s, 0.6, 0.35, 1.3, 0.8, (0.18, 0.24, 0.2), 0.01, 0.1, tex=0.1, seed=12)
    paper(s, 0.85, 0.55, 0.32, 0.4, -0.12, 1)
    paper(s, 1.05, 0.58, 0.3, 0.38, 0.15, 2)
    box(s, 1.45, 0.2, 1.85, 0.48, (0.78, 0.66, 0.38), 0.01, 0.15)          # manila folder
    s.put(s.mask(rrect(1.45, 0.2, 1.85, 0.24, 0.005)), (0.6, 0.48, 0.25))
    paper(s, 0.28, 0.4, 0.26, 0.34, 0.3, 3)
    mug = s.mask(ell(1.62, 0.7, 0.085))
    s.put(mug, (0.82, 0.82, 0.8))
    s.bevel(mug, 0.012, 0.3)
    s.put(s.mask(ell(1.62, 0.7, 0.06)), (0.18, 0.1, 0.05))
    s.put(s.mask(lines([(1.7, 0.67), (1.74, 0.66)], 0.025)), (0.82, 0.82, 0.8))
    s.put(s.mask(lines([(0.4, 0.7), (0.55, 0.78)], 0.012)), (0.1, 0.12, 0.35))
    s.save("desk")


def chair():
    s = Sprite(1, 1)
    # Star base, wheels
    for k in range(5):
        a = -np.pi / 2 + k * 2 * np.pi / 5 + 0.3
        e = (0.5 + np.cos(a) * 0.4, 0.52 + np.sin(a) * 0.4)
        s.put(s.mask(lines([(0.5, 0.52), e], 0.05)), (0.12, 0.12, 0.13))
        w = s.mask(ell(e[0], e[1], 0.045))
        s.put(w, (0.08, 0.08, 0.08))
    # Seat
    seat = box(s, 0.24, 0.32, 0.76, 0.84, (0.2, 0.21, 0.24), 0.12, 0.3, tex=0.25, seed=21, bw=0.04)
    s.shade(s.mask(ell(0.5, 0.6, 0.18, 0.16)), (1.12, 1.12, 1.12), 0.6)
    # Armrests
    for x in (0.2, 0.8):
        box(s, x - 0.045, 0.38, x + 0.045, 0.7, (0.12, 0.12, 0.13), 0.03, 0.3)
    # Backrest at the top (chair faces down)
    back = s.mask(lambda d, P: d.chord([P(0.18, 0.08), P(0.82, 0.5)], 180, 360, fill=255))
    back *= s.mask(rrect(0.0, 0.0, 1.0, 0.3, 0.0))
    s.put(back, (0.16, 0.17, 0.19))
    s.noise_mul(back, 0.2, 2.0, 22)
    s.bevel(back, 0.03, 0.35)
    s.save("chair")


def table():
    s = Sprite(2, 2)
    m = box(s, 0.12, 0.12, 1.88, 1.88, (0.6, 0.61, 0.6), 0.08, 0.3, tex=0.06, seed=31, bw=0.03)
    s.put(s.mask(rrect(0.12, 0.12, 1.88, 1.88, 0.08)) - s.mask(rrect(0.16, 0.16, 1.84, 1.84, 0.07)),
          (0.32, 0.33, 0.34))
    # Coffee ring stains, a tray with cups, a stray paper
    for cx, cy, r in [(0.55, 0.6, 0.07), (1.4, 1.3, 0.065)]:
        ring = s.mask(ell(cx, cy, r)) - s.mask(ell(cx, cy, r - 0.012))
        s.shade(ring, (0.7, 0.62, 0.5), 0.7)
    box(s, 0.8, 0.8, 1.2, 1.15, (0.35, 0.3, 0.26), 0.03, 0.25)
    for cx in (0.9, 1.1):
        cup = s.mask(ell(cx, 0.97, 0.06))
        s.put(cup, (0.9, 0.9, 0.88))
        s.bevel(cup, 0.01, 0.3)
        s.put(s.mask(ell(cx, 0.97, 0.042)), (0.25, 0.14, 0.07))
    paper(s, 1.45, 0.55, 0.3, 0.4, 0.4, 4)
    s.save("table")


def computer(on):
    s = Sprite(1, 1)
    m = s.mask(rrect(0.03, 0.08, 0.97, 0.95, 0.02))
    wood(s, m, (0.42, 0.42, 0.42), 41)
    s.bevel(m, 0.02, 0.2)
    if on:
        # Screen light spilling onto the desk in front of the monitor
        glow = s.mask(ell(0.5, 0.58, 0.38, 0.22))
        glow = np.asarray(Image.fromarray((glow * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(40)),
                          np.float32) / 255.0
        s.add(glow * m, (0.05, 0.3, 0.12))
    # CRT: deep beige box, narrower at the back
    crt = s.mask(poly([(0.24, 0.12), (0.76, 0.12), (0.84, 0.48), (0.16, 0.48)]))
    s.put(crt, (0.72, 0.69, 0.6))
    s.noise_mul(crt, 0.06, 2.0, 42)
    s.bevel(crt, 0.025, 0.3)
    for y in (0.2, 0.25, 0.3):           # vents on the top
        s.put(s.mask(lines([(0.36, y), (0.64, y)], 0.012)), (0.45, 0.43, 0.38))
    bezel = s.mask(rrect(0.16, 0.46, 0.84, 0.52, 0.01))
    s.put(bezel, (0.55, 0.53, 0.46))
    screen = s.mask(rrect(0.22, 0.49, 0.78, 0.52, 0.005))
    s.put(screen, (0.25, 1.0, 0.45) if on else (0.08, 0.1, 0.09))
    # Keyboard and mouse
    kb = box(s, 0.2, 0.62, 0.8, 0.82, (0.74, 0.71, 0.62), 0.02, 0.25)
    for r in range(4):
        for c in range(12):
            x = 0.235 + c * 0.045
            y = 0.645 + r * 0.042
            k = s.mask(rrect(x, y, x + 0.035, y + 0.032, 0.005))
            s.put(k, (0.82, 0.8, 0.72))
            s.bevel(k, 0.004, 0.15)
    mouse = s.mask(ell(0.88, 0.75, 0.04, 0.06))
    s.put(mouse, (0.74, 0.71, 0.62))
    s.bevel(mouse, 0.01, 0.3)
    s.put(s.mask(lines([(0.88, 0.69), (0.86, 0.5), (0.8, 0.45)], 0.008)), (0.2, 0.2, 0.2))
    s.save("computer_on" if on else "computer")


def cabinet():
    s = Sprite(1, 1)
    m = box(s, 0.14, 0.08, 0.86, 0.9, (0.45, 0.47, 0.46), 0.02, 0.3, tex=0.08, seed=51, bw=0.03)
    s.shade(s.mask(rrect(0.14, 0.84, 0.86, 0.9, 0.01)), (0.65, 0.65, 0.65))
    for x in (0.38, 0.62):
        s.put(s.mask(rrect(x - 0.05, 0.855, x + 0.05, 0.875, 0.005)), (0.78, 0.78, 0.75))
    s.put(s.mask(lines([(0.18, 0.3), (0.82, 0.3)], 0.006)), (0.35, 0.36, 0.36))
    paper(s, 0.5, 0.5, 0.3, 0.36, 0.2, 5, colour=(0.85, 0.75, 0.5))
    s.save("cabinet")


def bed():
    s = Sprite(1, 2)
    box(s, 0.1, 0.06, 0.9, 1.94, (0.34, 0.36, 0.37), 0.03, 0.35, bw=0.03)          # frame
    mat = box(s, 0.15, 0.11, 0.85, 1.89, (0.62, 0.62, 0.58), 0.05, 0.2, tex=0.08, seed=61)
    pil = box(s, 0.22, 0.17, 0.78, 0.45, (0.86, 0.86, 0.82), 0.1, 0.3, tex=0.1, seed=62, bw=0.04)
    blanket = s.mask(poly([(0.12, 0.62), (0.88, 0.58), (0.9, 1.92), (0.1, 1.92)]))
    s.put(blanket, (0.6, 0.36, 0.18))     # faded orange
    s.noise_mul(blanket, 0.25, 1.6, 63, ax=1.0, ay=6.0)  # folds
    s.bevel(blanket, 0.03, 0.25)
    s.put(s.mask(lines([(0.12, 0.66), (0.88, 0.62)], 0.05)), (0.75, 0.72, 0.66))   # sheet turned over
    s.save("bed")


def locker():
    s = Sprite(1, 1)
    for x0 in (0.06, 0.51):
        box(s, x0, 0.1, x0 + 0.43, 0.9, (0.3, 0.36, 0.42), 0.015, 0.3, tex=0.08, seed=71 + int(x0 * 10), bw=0.03)
        for y in (0.78, 0.81, 0.84):
            s.put(s.mask(lines([(x0 + 0.1, y), (x0 + 0.33, y)], 0.01)), (0.15, 0.18, 0.21))
        s.put(s.mask(rrect(x0 + 0.17, 0.86, x0 + 0.26, 0.88, 0.005)), (0.7, 0.7, 0.68))
    s.save("locker")


def server(on):
    s = Sprite(1, 1)
    box(s, 0.12, 0.05, 0.88, 0.94, (0.09, 0.09, 0.1), 0.015, 0.3, tex=0.1, seed=81, bw=0.03)
    for r in range(9):
        for c in range(7):
            s.put(s.mask(ell(0.25 + c * 0.083, 0.15 + r * 0.07, 0.022)), (0.03, 0.03, 0.03))
    s.put(s.mask(rrect(0.12, 0.82, 0.88, 0.94, 0.01)), (0.14, 0.14, 0.15))
    rng = np.random.default_rng(82)
    for i in range(10):
        x = 0.18 + i * 0.065
        col = (0.08, 0.1, 0.08)
        if on:
            col = [(0.2, 1.0, 0.3), (1.0, 0.7, 0.1), (0.2, 1.0, 0.3)][rng.integers(3)] if rng.random() > 0.25 \
                else (0.1, 0.15, 0.1)
        led = s.mask(ell(x, 0.885, 0.017))
        s.put(led, col)
        if on:
            halo = np.asarray(Image.fromarray((led * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)),
                              np.float32) / 255.0
            s.add(halo * s.a, np.array(col) * 0.6)
    s.save("server_on" if on else "server")


def plant():
    s = Sprite(1, 1)
    pot = s.mask(ell(0.5, 0.5, 0.26))
    s.put(pot, (0.55, 0.3, 0.2))
    s.bevel(pot, 0.03, 0.3)
    s.put(s.mask(ell(0.5, 0.5, 0.21)), (0.2, 0.14, 0.09))
    rng = np.random.default_rng(91)
    for i in range(16):
        a = rng.uniform(0, 2 * np.pi)
        ln = rng.uniform(0.22, 0.42)
        cx, cy = 0.5 + np.cos(a) * ln * 0.55, 0.5 + np.sin(a) * ln * 0.55
        c, sn = np.cos(a), np.sin(a)
        pts = [(0.5 + c * 0.03, 0.5 + sn * 0.03), (cx - sn * 0.06, cy + c * 0.06),
               (0.5 + c * ln, 0.5 + sn * ln), (cx + sn * 0.06, cy - c * 0.06)]
        leaf = s.mask(poly(pts))
        g = rng.uniform(0.75, 1.15)
        s.put(leaf, (0.16 * g, 0.4 * g, 0.14 * g))
        s.bevel(leaf, 0.01, 0.3)
        s.put(s.mask(lines([(0.5, 0.5), (0.5 + c * ln * 0.9, 0.5 + sn * ln * 0.9)], 0.006)), (0.3, 0.5, 0.2), 0.6)
    s.save("plant")


def vending(on):
    s = Sprite(1, 1)
    box(s, 0.08, 0.06, 0.92, 0.88, (0.42, 0.08, 0.07), 0.02, 0.3, tex=0.08, seed=101, bw=0.03)
    s.put(s.mask(rrect(0.14, 0.12, 0.86, 0.24, 0.01)), (0.12, 0.12, 0.13))
    for y in (0.4, 0.5, 0.6):
        s.put(s.mask(lines([(0.2, y), (0.8, y)], 0.01)), (0.28, 0.05, 0.05))
    front = s.mask(rrect(0.08, 0.84, 0.92, 0.94, 0.01))
    s.put(front, (0.85, 0.9, 0.95) if on else (0.18, 0.2, 0.22))
    if on:
        glow = np.asarray(Image.fromarray((front * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(26)),
                          np.float32) / 255.0
        g = glow * (1 - s.a) * 0.9
        s.rgb = s.rgb * (1 - g[..., None]) + np.array([0.6, 0.8, 1.0])[None, None, :] * g[..., None]
        s.a = np.maximum(s.a, g * 0.6)
    s.save("vending_on" if on else "vending")


def lab_bench():
    s = Sprite(2, 1)
    m = box(s, 0.04, 0.08, 1.96, 0.92, (0.1, 0.1, 0.11), 0.02, 0.25, tex=0.12, seed=111, bw=0.03)
    # Sink
    sink = box(s, 1.45, 0.25, 1.85, 0.75, (0.62, 0.63, 0.64), 0.04, 0.3)
    s.put(s.mask(rrect(1.5, 0.3, 1.8, 0.7, 0.03)), (0.42, 0.43, 0.44))
    s.put(s.mask(ell(1.65, 0.55, 0.025)), (0.15, 0.15, 0.15))
    s.put(s.mask(lines([(1.65, 0.18), (1.65, 0.38)], 0.025)), (0.75, 0.76, 0.78))
    # Microscope
    box(s, 0.2, 0.25, 0.5, 0.65, (0.88, 0.88, 0.86), 0.05, 0.3)
    s.put(s.mask(ell(0.35, 0.38, 0.07)), (0.2, 0.2, 0.22))
    s.put(s.mask(ell(0.35, 0.38, 0.035)), (0.05, 0.05, 0.06))
    s.put(s.mask(lines([(0.35, 0.45), (0.35, 0.62)], 0.05)), (0.7, 0.7, 0.7))
    # Glassware with coloured liquids, a test tube rack
    for cx, cy, r, col in [(0.75, 0.35, 0.08, (0.3, 0.6, 0.9)), (0.95, 0.6, 0.06, (0.4, 0.85, 0.4)),
                           (1.12, 0.32, 0.07, (0.9, 0.55, 0.2))]:
        g = s.mask(ell(cx, cy, r))
        s.put(g, (0.8, 0.85, 0.88), 0.55)
        s.put(s.mask(ell(cx, cy, r * 0.7)), col, 0.75)
        s.put(s.mask(ell(cx - r * 0.35, cy - r * 0.35, r * 0.22)), (1, 1, 1), 0.7)
    box(s, 0.65, 0.72, 1.25, 0.84, (0.85, 0.85, 0.84), 0.01, 0.2)
    for i in range(7):
        s.put(s.mask(ell(0.71 + i * 0.08, 0.78, 0.025)), [(0.8, 0.2, 0.2), (0.2, 0.5, 0.9), (0.3, 0.8, 0.3)][i % 3])
    paper(s, 1.3, 0.5, 0.2, 0.28, -0.2, 6)
    s.save("lab_bench")


def crate():
    s = Sprite(1, 1)
    m = s.mask(rrect(0.1, 0.1, 0.9, 0.9, 0.01))
    wood(s, m, (0.56, 0.44, 0.28), 121)
    for i in range(1, 5):
        s.put(s.mask(lines([(0.1, 0.1 + i * 0.16), (0.9, 0.1 + i * 0.16)], 0.008)), (0.3, 0.22, 0.12))
    for a, b in [((0.1, 0.1), (0.9, 0.9)), ((0.9, 0.1), (0.1, 0.9))]:
        brace = s.mask(lines([a, b], 0.08))
        s.put(brace, (0.62, 0.5, 0.33))
        s.bevel(brace, 0.01, 0.2)
    frame = s.mask(rrect(0.1, 0.1, 0.9, 0.9, 0.01)) - s.mask(rrect(0.18, 0.18, 0.82, 0.82, 0.01))
    s.put(frame, (0.6, 0.48, 0.31))
    s.bevel(m, 0.025, 0.3)
    for x, y in [(0.14, 0.14), (0.86, 0.14), (0.14, 0.86), (0.86, 0.86)]:
        s.put(s.mask(ell(x, y, 0.012)), (0.2, 0.2, 0.2))
    s.save("crate")


def sofa():
    s = Sprite(2, 1)
    leather = (0.33, 0.2, 0.13)
    box(s, 0.05, 0.08, 1.95, 0.92, leather, 0.08, 0.3, tex=0.15, seed=131, bw=0.04)
    box(s, 0.08, 0.1, 1.92, 0.36, (0.28, 0.17, 0.11), 0.08, 0.35, tex=0.15, seed=132, bw=0.04)   # back
    for x0 in (0.05, 1.75):
        box(s, x0, 0.12, x0 + 0.2, 0.9, (0.28, 0.17, 0.11), 0.07, 0.35, bw=0.04)                 # arms
    for x0 in (0.27, 1.0):
        c = box(s, x0, 0.36, x0 + 0.73, 0.88, (0.36, 0.22, 0.14), 0.06, 0.3, tex=0.12, seed=133 + int(x0 * 10),
                bw=0.035)
        s.shade(s.mask(ell(x0 + 0.36, 0.62, 0.2, 0.14)), (1.15, 1.15, 1.15), 0.6)
    s.save("sofa")


def toilet():
    s = Sprite(1, 1)
    box(s, 0.25, 0.08, 0.75, 0.32, (0.72, 0.74, 0.76), 0.04, 0.3, bw=0.03)       # tank
    bowl = s.mask(ell(0.5, 0.6, 0.22, 0.28))
    s.put(bowl, (0.74, 0.76, 0.78))
    s.bevel(bowl, 0.03, 0.35)
    s.put(s.mask(ell(0.5, 0.63, 0.14, 0.19)), (0.45, 0.5, 0.52))
    s.put(s.mask(ell(0.5, 0.66, 0.09, 0.12)), (0.35, 0.45, 0.5))
    s.put(s.mask(ell(0.5, 0.2, 0.03)), (0.85, 0.85, 0.85))
    s.save("toilet")


def shelf():
    s = Sprite(2, 1)
    frame = s.mask(rrect(0.05, 0.18, 1.95, 0.82, 0.01))
    s.put(frame, (0.38, 0.4, 0.42))
    s.bevel(frame, 0.02, 0.25)
    rng = np.random.default_rng(141)
    x = 0.1
    while x < 1.85:
        w = rng.uniform(0.25, 0.45)
        w = min(w, 1.9 - x)
        h0 = rng.uniform(0.22, 0.3)
        col = rng.choice([0, 1, 2])
        c = [(0.62, 0.48, 0.3), (0.55, 0.42, 0.26), (0.72, 0.72, 0.68)][col]
        bx = box(s, x, h0, x + w - 0.03, 0.78 - rng.uniform(0, 0.08), c, 0.01, 0.3, tex=0.1, seed=int(x * 100))
        s.put(s.mask(lines([(x, (h0 + 0.75) / 2), (x + w - 0.03, (h0 + 0.75) / 2)], 0.02)), (0.78, 0.72, 0.55), 0.6)
        x += w
    for xx in (0.05, 1.0, 1.95):
        s.put(s.mask(rrect(xx - 0.03, 0.15, xx + 0.03, 0.85, 0.005)), (0.3, 0.32, 0.34))
    s.save("shelf")


def med_bed():
    s = Sprite(1, 2)
    box(s, 0.12, 0.1, 0.88, 1.9, (0.82, 0.83, 0.84), 0.04, 0.3, bw=0.03)
    for x in (0.1, 0.86):
        s.put(s.mask(rrect(x, 0.7, x + 0.04, 1.4, 0.01)), (0.55, 0.57, 0.6))     # side rails
    box(s, 0.18, 0.15, 0.82, 1.85, (0.58, 0.72, 0.66), 0.05, 0.2, tex=0.08, seed=151)
    box(s, 0.24, 0.2, 0.76, 0.46, (0.93, 0.94, 0.94), 0.1, 0.3, tex=0.06, seed=152, bw=0.04)
    sheet = s.mask(poly([(0.16, 0.62), (0.84, 0.6), (0.86, 1.86), (0.14, 1.86)]))
    s.put(sheet, (0.5, 0.66, 0.6))
    s.noise_mul(sheet, 0.2, 1.6, 153, ay=6.0)
    s.bevel(sheet, 0.03, 0.2)
    # IV stand in the corner: pole base and a bag
    s.put(s.mask(ell(0.86, 0.12, 0.08)), (0.4, 0.42, 0.44), 0.8)
    bag = s.mask(rrect(0.8, 0.05, 0.93, 0.22, 0.03))
    s.put(bag, (0.85, 0.9, 0.95), 0.8)
    s.bevel(bag, 0.01, 0.3)
    s.save("med_bed")


def console(on):
    s = Sprite(2, 1)
    m = box(s, 0.04, 0.12, 1.96, 0.94, (0.16, 0.17, 0.18), 0.02, 0.25, tex=0.08, seed=161, bw=0.03)
    for i, cx in enumerate((0.45, 1.0, 1.55)):
        mon = s.mask(poly([(cx - 0.22, 0.14), (cx + 0.22, 0.14), (cx + 0.25, 0.42), (cx - 0.25, 0.42)]))
        s.put(mon, (0.1, 0.1, 0.11))
        s.bevel(mon, 0.02, 0.3)
        scr = s.mask(rrect(cx - 0.23, 0.39, cx + 0.23, 0.43, 0.005))
        s.put(scr, (0.55, 0.75, 0.9) if on else (0.06, 0.07, 0.08))
        if on:
            glow = np.asarray(Image.fromarray((s.mask(ell(cx, 0.55, 0.25, 0.14)) * 255).astype(np.uint8))
                              .filter(ImageFilter.GaussianBlur(30)), np.float32) / 255.0
            s.add(glow * m, (0.06, 0.1, 0.14))
    # Button panel, keyboard, phone, mic
    box(s, 0.15, 0.6, 0.75, 0.86, (0.25, 0.26, 0.27), 0.01, 0.25)
    rng = np.random.default_rng(162)
    for r in range(3):
        for c in range(8):
            col = [(0.7, 0.15, 0.1), (0.2, 0.6, 0.25), (0.8, 0.7, 0.2), (0.6, 0.6, 0.6)][rng.integers(4)]
            if not on:
                col = tuple(v * 0.5 for v in col)
            b = s.mask(rrect(0.19 + c * 0.068, 0.63 + r * 0.075, 0.24 + c * 0.068, 0.68 + r * 0.075, 0.005))
            s.put(b, col)
    kb = box(s, 0.85, 0.62, 1.4, 0.84, (0.22, 0.22, 0.23), 0.01, 0.25)
    for r in range(4):
        for c in range(11):
            k = s.mask(rrect(0.875 + c * 0.047, 0.64 + r * 0.048, 0.91 + c * 0.047, 0.675 + r * 0.048, 0.004))
            s.put(k, (0.32, 0.32, 0.33))
    box(s, 1.55, 0.62, 1.85, 0.84, (0.12, 0.12, 0.12), 0.03, 0.3)          # phone
    s.put(s.mask(rrect(1.58, 0.64, 1.82, 0.69, 0.02)), (0.2, 0.2, 0.2))
    s.save("console_on" if on else "console")


def cooler():
    s = Sprite(1, 1)
    box(s, 0.22, 0.18, 0.78, 0.82, (0.86, 0.86, 0.84), 0.05, 0.3, bw=0.03)
    bottle = s.mask(ell(0.5, 0.48, 0.22))
    s.put(bottle, (0.45, 0.65, 0.85), 0.85)
    s.bevel(bottle, 0.03, 0.35)
    s.put(s.mask(ell(0.5, 0.48, 0.07)), (0.35, 0.55, 0.78))
    s.put(s.mask(ell(0.43, 0.41, 0.05)), (1, 1, 1), 0.6)
    s.put(s.mask(rrect(0.4, 0.78, 0.6, 0.84, 0.01)), (0.25, 0.4, 0.75))
    s.save("cooler")


def barrel():
    s = Sprite(1, 1)
    drum = s.mask(ell(0.5, 0.5, 0.38))
    s.put(drum, (0.78, 0.62, 0.1))
    s.noise_mul(drum, 0.15, 2.0, 191)
    s.bevel(drum, 0.04, 0.35)
    for r in (0.3, 0.2):
        ring = s.mask(ell(0.5, 0.5, r)) - s.mask(ell(0.5, 0.5, r - 0.015))
        s.put(ring, (0.5, 0.38, 0.05))
    # Black hazard band segments around the rim
    band = s.mask(ell(0.5, 0.5, 0.37)) - s.mask(ell(0.5, 0.5, 0.32))
    yy, xx = np.mgrid[0:s.H, 0:s.W].astype(np.float32)
    ang = np.arctan2(yy - s.H / 2, xx - s.W / 2)
    stripes = (np.sin(ang * 12) > 0).astype(np.float32)
    s.put(band * stripes, (0.08, 0.08, 0.08))
    s.put(s.mask(ell(0.62, 0.4, 0.045)), (0.3, 0.3, 0.3))
    rust = smoothstep(0.65, 0.85, noise(s.H, s.W, 2.0, 192))
    s.shade(drum * rust, (0.6, 0.4, 0.25), 0.8)
    s.save("barrel")


if __name__ == "__main__":
    desk()
    chair()
    table()
    computer(False)
    computer(True)
    cabinet()
    bed()
    locker()
    server(False)
    server(True)
    plant()
    vending(False)
    vending(True)
    lab_bench()
    crate()
    sofa()
    toilet()
    shelf()
    med_bed()
    console(False)
    console(True)
    cooler()
    barrel()
