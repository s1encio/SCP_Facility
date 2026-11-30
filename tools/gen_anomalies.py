#!/usr/bin/env python3
"""Generates the anomaly sprites in assets/anomalies/.

    python3 tools/gen_anomalies.py

Original designs in the same extremely simplified style as the personnel
(gen_people.py): flat colours, thick black outline, no detail. They are generic
interpretations of the written SCP descriptions, not copies of any artwork.

Files: <id>.png (192x192, feet at about 93% of the height) plus unknown.png.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import gen_people as gp  # noqa: E402
from gen_people import Fig, ell, rrect, poly, line, darker, lighter  # noqa: E402

gp.OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "anomalies")


def sculpture():
    """Concrete figure with crude paint marks (SCP-173)."""
    f = Fig()
    stone = (178, 172, 160)
    f.part(poly([(0.34, 0.95), (0.36, 0.42), (0.42, 0.36), (0.58, 0.36), (0.64, 0.42), (0.66, 0.95)]), stone, tex="hard")
    f.part(ell(0.5, 0.26, 0.15, 0.14), stone, tex="hard")
    # Rebar sticking out of the base
    f.part(line([(0.4, 0.95), (0.38, 0.99)], 0.02), (110, 70, 50), drop=0)
    # Spray paint: green and red smears, crude face
    f.ink(line([(0.4, 0.24), (0.46, 0.22)], 0.025), (40, 120, 60))
    f.ink(line([(0.54, 0.22), (0.6, 0.24)], 0.025), (40, 120, 60))
    f.ink(ell(0.5, 0.31, 0.05, 0.02), (150, 30, 30))
    f.ink(line([(0.4, 0.55), (0.6, 0.6), (0.44, 0.7)], 0.02), (150, 30, 30))
    f.ink(line([(0.56, 0.75), (0.62, 0.85)], 0.018), (40, 120, 60))
    f.save("173")


def old_man():
    """Hunched, decayed figure dripping black corrosion (SCP-106)."""
    f = Fig()
    f.part(ell(0.5, 0.92, 0.36, 0.07), (20, 18, 16), outline=False)        # black puddle
    f.part(poly([(0.3, 0.92), (0.33, 0.48), (0.44, 0.38), (0.6, 0.4), (0.68, 0.5), (0.7, 0.92)]), (46, 40, 34), tex="skin")
    f.part(ell(0.48, 0.3, 0.13, 0.12), (62, 54, 44), tex="skin")
    for x, y0, y1 in [(0.38, 0.6, 0.8), (0.55, 0.5, 0.75), (0.64, 0.62, 0.9), (0.46, 0.36, 0.48)]:
        f.ink(line([(x, y0), (x + 0.01, y1)], 0.018), (14, 12, 10))
    f.ink(ell(0.43, 0.29, 0.02), (230, 225, 200))
    f.ink(ell(0.53, 0.29, 0.02), (230, 225, 200))
    f.ink(line([(0.44, 0.35), (0.48, 0.37), (0.53, 0.35)], 0.012), (14, 12, 10))
    f.save("106")


def shy_guy():
    """Very tall, thin, pale figure, face hidden in its hands (SCP-096)."""
    f = Fig()
    pale = (232, 228, 222)
    f.part(poly([(0.42, 0.95), (0.43, 0.3), (0.57, 0.3), (0.58, 0.95)]), pale, tex="skin")
    f.part(ell(0.5, 0.17, 0.09, 0.12), pale, tex="skin")
    # Long arms raised to cover the face
    f.part(line([(0.43, 0.34), (0.38, 0.24), (0.46, 0.16)], 0.045), darker(pale, 0.95), drop=0.2)
    f.part(line([(0.57, 0.34), (0.62, 0.24), (0.54, 0.16)], 0.045), darker(pale, 0.95), drop=0.2)
    f.ink(line([(0.47, 0.95), (0.47, 0.62)], 0.01), darker(pale, 0.7))
    f.save("096")


def plague_doctor():
    """Robed figure in a beaked mask with a black bag (SCP-049)."""
    f = Fig()
    robe = (34, 30, 30)
    gp.body(f, robe, "s")
    f.part(ell(0.5, 0.25, 0.15, 0.15), robe, tex="cloth")            # hood
    f.part(poly([(0.44, 0.24), (0.56, 0.24), (0.5, 0.44)]), (222, 214, 196), tex="hard")   # beak mask
    f.ink(ell(0.45, 0.24, 0.025), (30, 26, 24))
    f.ink(ell(0.55, 0.24, 0.025), (30, 26, 24))
    f.ink(ell(0.45, 0.24, 0.012), (200, 170, 90))
    f.ink(ell(0.55, 0.24, 0.012), (200, 170, 90))
    f.part(rrect(0.6, 0.62, 0.76, 0.76, 0.03), (60, 40, 30), tex="hard")    # doctor's bag
    f.ink(line([(0.64, 0.62), (0.66, 0.57), (0.7, 0.57), (0.72, 0.62)], 0.012))
    f.save("049")


def clockworks():
    """Big brass machine with two booths and a dial (SCP-914)."""
    f = Fig()
    brass = (170, 130, 60)
    f.part(rrect(0.08, 0.42, 0.92, 0.95, 0.03), (80, 70, 60), tex="hard")
    f.part(rrect(0.12, 0.5, 0.36, 0.93, 0.02), (110, 100, 88), tex="hard")
    f.part(rrect(0.64, 0.5, 0.88, 0.93, 0.02), (110, 100, 88), tex="hard")
    for x in (0.24, 0.76):
        f.ink(rrect(x - 0.06, 0.6, x + 0.06, 0.9, 0.01), (30, 28, 26))
    for cx, cy, r in [(0.5, 0.36, 0.13), (0.34, 0.3, 0.08), (0.66, 0.3, 0.08)]:
        f.part(ell(cx, cy, r), brass, tex="hard")
        f.ink(ell(cx, cy, r * 0.35), darker(brass, 0.6))
    f.part(ell(0.5, 0.68, 0.07), (220, 210, 180), tex="hard")              # dial
    f.ink(line([(0.5, 0.68), (0.54, 0.63)], 0.012))
    f.save("914")


def eye_pods():
    """Two small teardrop creatures with one big eye each (SCP-131)."""
    f = Fig()
    for cx, col in [(0.36, (230, 150, 60)), (0.64, (90, 150, 220))]:
        f.part(poly([(cx, 0.52), (cx + 0.12, 0.8), (cx + 0.1, 0.9), (cx - 0.1, 0.9), (cx - 0.12, 0.8)]), col, tex="hard")
        f.part(ell(cx, 0.82, 0.12, 0.09), col, tex="hard")
        f.ink(ell(cx, 0.94, 0.07, 0.025), (40, 40, 44))
        f.part(ell(cx, 0.76, 0.06), (250, 250, 245), drop=0)
        f.ink(ell(cx + 0.01, 0.77, 0.03), (20, 20, 24))
    f.save("131")


def tickle_monster():
    """Orange gelatinous blob (SCP-999)."""
    f = Fig()
    orange = (240, 140, 40)
    f.part(lambda d: d.ellipse([gp.P(0.18, 0.5), gp.P(0.82, 0.96)], fill=255), orange, tex="hard")
    f.part(ell(0.42, 0.62, 0.08, 0.05), lighter(orange, 1.3), outline=False)
    f.ink(ell(0.42, 0.72, 0.025))
    f.ink(ell(0.58, 0.72, 0.025))
    f.ink(lambda d: d.arc([gp.P(0.42, 0.72), gp.P(0.58, 0.84)], 20, 160, fill=255, width=int(0.014 * gp.S)))
    f.save("999")


def panacea():
    """Small pill jar on a pedestal (SCP-500)."""
    f = Fig()
    f.part(rrect(0.3, 0.7, 0.7, 0.95, 0.02), (120, 120, 126), tex="hard")
    f.part(rrect(0.4, 0.46, 0.6, 0.7, 0.03), (200, 210, 220), tex="hard")
    f.part(rrect(0.38, 0.42, 0.62, 0.49, 0.02), (60, 60, 64), tex="hard")
    for x, y in [(0.45, 0.62), (0.52, 0.58), (0.55, 0.65), (0.47, 0.55)]:
        f.ink(ell(x, y, 0.025, 0.015), (200, 30, 30))
    f.save("500")


def unknown():
    """Sealed crate for anomalies that are not on the map yet."""
    f = Fig()
    f.part(rrect(0.22, 0.5, 0.78, 0.95, 0.02), (90, 92, 84), tex="hard")
    for y in (0.62, 0.8):
        f.ink(line([(0.22, y), (0.78, y)], 0.012))
    f.part(rrect(0.36, 0.64, 0.64, 0.78, 0.01), (230, 190, 40), drop=0)
    f.ink(line([(0.5, 0.66), (0.5, 0.73)], 0.02))
    f.ink(ell(0.5, 0.76, 0.012))
    f.save("unknown")


if __name__ == "__main__":
    for fn in [sculpture, old_man, shy_guy, plague_doctor, clockworks, eye_pods, tickle_monster, panacea, unknown]:
        fn()
    print("done")
