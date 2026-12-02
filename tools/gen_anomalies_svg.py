#!/usr/bin/env python3
"""Anomaly sprites (assets/anomalies/<id>.png) in the same flat, outlined style as the
personnel (tools/gen_people_svg.py). Original designs drawn from the written SCP
descriptions (SCP Wiki, CC BY-SA 3.0), not from any existing artwork.

    python3 tools/gen_anomalies_svg.py [id ...]

192x192 (914: 448x448), ground line at 93% of the height, centred; the game scales each
by its "draw" size in Containment.BEHAVIOUR.
"""
import math
import os
import random
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
from gen_people_svg import INK, OL, IL, S, shade  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "anomalies")
W = 192
G = 178.5


def bell(cx, top, base_y, hs, hb):
    """Bell body like the personnel's, any size."""
    return ("M%.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f "
            "C%.1f,%.1f %.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
                cx - hb, base_y - 2,
                cx - hb - 2, (top + base_y) / 2 + 10, cx - hs - 4, top + 8, cx - hs + 6, top + 2,
                cx - 8, top - 4, cx + 8, top - 4, cx + hs - 6, top + 2,
                cx + hs + 4, top + 8, cx + hb + 2, (top + base_y) / 2 + 10, cx + hb, base_y - 2,
                cx, base_y + 6, cx - hb, base_y - 2))


def shaded(s, d, col, light=True, dark=0.22, mat="fCloth"):
    """Fill with soft form shading and a material texture (fCloth, fSkin, fHard)."""
    i0 = len(s.parts)
    s.path(d, col, sw=0)
    cid = s.clip(d)
    inner = ['<path d="M108,0 Q128,100 148,200 L260,200 L260,0 Z" fill="#1b1432" opacity="%.2f" filter="url(#fSoft)"/>' % (dark + 0.08),
             '<rect x="0" y="%.1f" width="260" height="40" fill="#1b1432" opacity="0.18" filter="url(#fSoft)"/>' % (G - 16)]
    if light:
        inner.append('<path d="M70,60 Q60,110 64,150" fill="none" stroke="#fff6e6" stroke-width="10" opacity="0.2" '
                     'stroke-linecap="round" filter="url(#fSoft)"/>')
    s.group(cid, inner)
    s.parts[i0:] = ['<g filter="url(#%s)">%s</g>' % (mat, "".join(s.parts[i0:]))]
    return cid


def ground_shadow(s, rx=50, op=0.24, cx=96):
    s.ellipse(cx, G + 2, rx, 9, "#000", sw=0, op=op)


# ---------------------------------------------------------------- SCP-173

def scp173():
    # A crude figure cast from concrete around rebar: a tall slab-like body, a lumpy head with
    # two hollow pits, rebar ends poking out, drips and smears of old paint, cracks.
    s = S()
    rng = random.Random(173)
    ground_shadow(s, 44)
    concrete = "#a8a49a"
    d = bell(96, 70, G, 26, 38)
    cid = shaded(s, d, concrete, mat="fHard")
    speck = "".join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" opacity="0.5"/>' % (
        rng.uniform(56, 136), rng.uniform(66, 178), rng.uniform(0.8, 2.2), rng.choice(["#7d7a72", "#c9c5bb"]))
        for _ in range(90))
    s.group(cid, [speck,
                  '<path d="M84,96 Q86,120 82,150 L88,152 Q92,118 90,98 Z" fill="#5b7a3c" opacity="0.75"/>',     # green drip
                  '<path d="M104,110 q8,-4 12,4 q-2,8 -10,6 q-6,-4 -2,-10 Z" fill="#8a3324" opacity="0.8"/>',      # red-brown smear
                  '<path d="M108,120 L110,146" stroke="#8a3324" stroke-width="3" opacity="0.6"/>'])
    # arms as rough ridges, the body's seam
    s.line("M70,86 Q64,120 66,152", INK, IL, 0.55)
    s.line("M122,86 Q128,120 126,152", INK, IL, 0.55)
    s.line("M96,124 L100,140 L95,152 L99,168", "#4d4a44", 2.0, 0.8)           # crack
    s.path(d, "none")
    # rebar ends at the shoulders
    for x0, y0, x1, y1 in ((74, 78, 64, 66), (118, 80, 130, 70)):
        s.line("M%.1f,%.1f L%.1f,%.1f" % (x0, y0, x1, y1), "#5a3e2a", 5)
        s.line("M%.1f,%.1f L%.1f,%.1f" % (x0, y0, x1, y1), "#8a5a38", 2.4)
    # lumpy head
    hd = "M74,46 Q72,22 92,18 Q114,16 118,36 Q122,56 108,64 Q90,70 80,62 Q72,56 74,46 Z"
    hc = shaded(s, hd, shade(concrete, 1.04), mat="fHard")
    s.group(hc, ['<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#7d7a72" opacity="0.5"/>' % (rng.uniform(76, 116), rng.uniform(20, 64),
                                                                                         rng.uniform(1, 2)) for _ in range(20)])
    s.path(hd, "none")
    # uneven hollows where a face should be, and a long drip of old paint down one side
    s.path("M82,36 Q86,31 92,35 Q93,43 86,45 Q81,42 82,36 Z", "#2a2724", sw=2.0)
    s.path("M101,40 Q107,36 111,41 Q109,47 103,47 Z", "#2a2724", sw=2.0)
    s.line("M112,30 Q114,44 110,58", "#5b7a3c", 3.0, 0.8)
    s.line("M86,56 L99,52", "#4d4a44", 2.0, 0.8)                            # crack
    s.line("M112,22 L120,10", "#5a3e2a", 4.5)
    s.line("M112,22 L120,10", "#8a5a38", 2.0)
    return s


# ---------------------------------------------------------------- SCP-106

def scp106():
    # A stooped, decaying old man in a slick dark body, black corrosion running off him and
    # pooling on the floor.
    s = S()
    rng = random.Random(106)
    pool = "M30,%.1f Q40,%.1f 70,%.1f Q96,%.1f 130,%.1f Q162,%.1f 164,%.1f Q158,%.1f 120,%.1f Q90,%.1f 60,%.1f Q34,%.1f 30,%.1f Z" % (
        G, G - 10, G - 9, G - 12, G - 9, G - 8, G + 1, G + 11, G + 12, G + 14, G + 12, G + 9, G)
    s.path(pool, "#0d0b0a", sw=0)
    s.path("M60,%.1f Q96,%.1f 136,%.1f" % (G - 4, G - 8, G - 4), "none", stroke="#3b3430", sw=2.2)
    body_c = "#3d3530"
    d = bell(100, 76, G - 2, 22, 34)
    cid = shaded(s, d, body_c, dark=0.3)
    drips = "".join('<path d="M%.1f,%.1f q-3,%.1f 0,%.1f q3,-%.1f 0,-%.1f Z" fill="#0d0b0a" opacity="0.85"/>' % (
        x, y, h * 0.6, h, h * 0.4, h) for x, y, h in ((78, 92, 40), (90, 110, 50), (112, 98, 36), (122, 120, 44), (100, 140, 30)))
    stains = "".join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#5a4a3e" opacity="0.6"/>' % (
        rng.uniform(70, 130), rng.uniform(80, 170), rng.uniform(2, 5)) for _ in range(18))
    s.group(cid, [stains, drips])
    s.line("M80,92 Q70,128 72,160", INK, IL, 0.6)
    s.line("M120,92 Q130,128 128,160", INK, IL, 0.6)
    s.path(d, "none")
    for x, y in ((72, 162), (128, 162)):                                    # long grey fingers
        s.path("M%.1f,%.1f q-3,8 -1,14 M%.1f,%.1f q0,9 2,14 M%.1f,%.1f q3,7 4,12" % (x - 3, y, x, y, x + 3, y),
               "none", stroke="#8a8078", sw=3.2)
        s.circle(x, y, 7, "#8a8078", sw=3)
    # hunched head, low and forward
    s.circle(104, 58, 25, "#8a8078", sw=0)
    hc = s.clip("M79,58 a25,25 0 1,0 50,0 a25,25 0 1,0 -50,0")
    s.group(hc, ['<circle cx="118" cy="72" r="26" fill="#1b1432" opacity="0.25"/>',
                 '<path d="M80,40 Q100,30 128,46 L130,30 L78,30 Z" fill="#2a2420"/>',
                 '<path d="M86,62 q4,10 0,22 M120,60 q-2,12 2,22" stroke="#0d0b0a" stroke-width="3" fill="none" opacity="0.8"/>'] +
            ['<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#4a3e36" opacity="0.6"/>' % (rng.uniform(82, 126), rng.uniform(36, 80),
                                                                                    rng.uniform(1.5, 3.5)) for _ in range(12)])
    s.circle(104, 58, 25, "none")
    for x in (95, 113):
        s.circle(x, 58, 3.6, "#e8e2c8", sw=0)
        s.circle(x, 58, 1.4, "#1a1410", sw=0)
    s.path("M93,70 Q104,76 116,69", "none", stroke="#0d0b0a", sw=3)          # grin
    return s


# ---------------------------------------------------------------- SCP-096

def scp096():
    # Very tall, pale and starved, arms far too long, both hands pressed over its face.
    s = S()
    ground_shadow(s, 34)
    skin = "#ece6dc"
    d = bell(96, 52, G, 16, 24)
    cid = shaded(s, d, skin, mat="fSkin")
    s.group(cid, ['<path d="M84,70 Q96,76 108,70 M84,82 Q96,88 108,82 M84,94 Q96,100 108,94" stroke="#b5ab9c" '
                  'stroke-width="2.2" fill="none"/>'])                     # ribs
    s.path(d, "none")
    # legs hint
    s.line("M92,150 L90,176", "#b5ab9c", 2.4, 0.8)
    s.line("M100,150 L102,176", "#b5ab9c", 2.4, 0.8)
    # head
    s.circle(96, 30, 17, skin, sw=OL)
    # long arms bent up to the face
    for sx in (-1, 1):
        s.path("M%.1f,62 Q%.1f,98 %.1f,122 Q%.1f,96 %.1f,48" % (96 + sx * 14, 96 + sx * 34, 96 + sx * 30, 96 + sx * 22, 96 + sx * 10),
               "none", stroke=INK, sw=10.5)
        s.path("M%.1f,62 Q%.1f,98 %.1f,122 Q%.1f,96 %.1f,48" % (96 + sx * 14, 96 + sx * 34, 96 + sx * 30, 96 + sx * 22, 96 + sx * 10),
               "none", stroke=skin, sw=5.5)
    # hands over the face, long fingers
    for sx in (-1, 1):
        hx = 96 + sx * 7
        s.ellipse(hx, 33, 9, 12, skin, sw=3.2, rot=sx * 12)
        for k in range(3):
            s.line("M%.1f,%.1f L%.1f,%.1f" % (hx + sx * (k * 3 - 3), 24, hx + sx * (k * 3 - 4), 14 - k), INK, 4.4)
            s.line("M%.1f,%.1f L%.1f,%.1f" % (hx + sx * (k * 3 - 3), 24, hx + sx * (k * 3 - 4), 14 - k), skin, 2.0)
    s.path("M86,44 Q96,49 106,44", "none", stroke="#2a1a1a", sw=2.4)       # mouth under the hands
    return s


# ---------------------------------------------------------------- SCP-049

def scp049():
    # A robed physician: wide dark robe, hood, a pale beaked mask with round dark lenses,
    # a leather bag in one hand.
    s = S()
    ground_shadow(s, 52)
    robe = "#2a2628"
    d = bell(96, 70, G, 30, 50)
    cid = shaded(s, d, robe, dark=0.28)
    s.group(cid, ['<path d="M96,74 L96,180" stroke="#141214" stroke-width="3"/>',
                  '<path d="M74,100 Q70,140 66,178 M118,100 Q122,140 126,178" stroke="#3e393c" stroke-width="2.4" fill="none"/>',
                  '<rect x="60" y="126" width="72" height="6" fill="#3a2a20"/>'])           # belt
    s.path(d, "none")
    s.line("M70,88 Q60,124 60,150", INK, IL, 0.55)
    s.line("M122,88 Q132,124 134,148", INK, IL, 0.55)
    # bag
    s.rect(128, 142, 26, 22, "#6a4628", rx=5, sw=3.2)
    s.path("M134,142 Q141,130 148,142", "none", stroke=INK, sw=3)
    s.line("M128,152 L154,152", "#4a3018", 2, 0.8)
    s.circle(134, 140, 7, "#1e1c1e", sw=3)                                  # gloved hand
    s.circle(60, 152, 7, "#1e1c1e", sw=3)
    # hood and mask
    s.path("M66,58 Q64,14 96,12 Q128,14 126,58 Q112,72 96,72 Q80,72 66,58 Z", robe)
    s.ellipse(96, 44, 20, 22, "#e6dcc6", sw=3.6)
    for x in (88, 104):
        s.circle(x, 40, 5.6, "#1a1416", sw=2.6)
        s.circle(x - 1.6, 38.6, 1.6, "#ffffff", sw=0, op=0.7)
    s.path("M90,50 Q96,47 102,50 L97,80 Q96,83 95,80 Z", "#d8ccb2", sw=3.2)   # beak
    s.line("M96,52 L96,76", "#a89a80", 1.8)
    return s


# ---------------------------------------------------------------- small and safe ones

def scp131():
    # Two little teardrop pods, one eye each.
    s = S()
    for cx, col, tilt in ((70, "#f0b23a", -10), (124, "#4a8ad8", 12)):
        s.ellipse(cx, G + 1, 22, 6, "#000", sw=0, op=0.22)
        d = "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
            cx + tilt * 0.4, 108, cx + 26, 150, cx + 16, G - 2, cx, G + 4, cx - 16, G - 2, cx - 26, 150, cx + tilt * 0.4, 108)
        cid = shaded(s, d, col)
        s.path(d, "none")
        s.circle(cx, 156, 11, "#ffffff", sw=3)
        s.circle(cx + 2, 157, 5.5, "#1a1a1e", sw=0)
        s.circle(cx + 0, 154, 1.8, "#ffffff", sw=0)
    return s


def scp999():
    # A happy orange slime.
    s = S()
    ground_shadow(s, 70, 0.2)
    d = ("M24,172 Q22,138 50,120 Q46,98 60,94 Q72,96 70,110 Q96,96 122,110 Q120,96 132,94 Q146,98 142,120 "
         "Q170,138 168,172 Q96,186 24,172 Z")
    col = "#f29a2e"
    s.path(d, col, sw=0)
    cid = s.clip(d)
    s.group(cid, ['<path d="M40,170 Q96,160 160,170 L170,190 L20,190 Z" fill="#c0631a" opacity="0.6"/>',
                  '<ellipse cx="66" cy="124" rx="16" ry="8" fill="#fff" opacity="0.35"/>',
                  '<circle cx="138" cy="150" r="40" fill="#1b1432" opacity="0.12"/>'])
    s.path(d, "none")
    for x in (78, 114):
        s.ellipse(x, 140, 6, 8, "#2a1a10", sw=0)
        s.circle(x - 2, 137, 2, "#ffffff", sw=0)
    s.path("M84,156 Q96,168 108,156", "none", stroke="#2a1a10", sw=3.4)
    for x in (66, 126):
        s.ellipse(x, 152, 8, 4, "#ff7a5a", sw=0, op=0.55)
    return s


def scp500():
    # A small steel stand with a jar of red pills on it.
    s = S()
    ground_shadow(s, 40, 0.2)
    s.rect(66, 118, 60, 60, "#b4b8bc", rx=4, sw=OL)
    s.rect(70, 140, 52, 8, "#8e9296", rx=2, sw=2)
    s.rect(88, 130, 16, 5, "#6a6e72", rx=2, sw=1.6)
    s.rect(62, 110, 68, 12, "#cfd2d6", rx=3, sw=OL - 1)
    # jar
    s.rect(80, 74, 32, 38, "#e8e2d2", rx=6, sw=OL - 1)
    s.rect(78, 66, 36, 12, "#c93a2e", rx=4, sw=OL - 1)
    s.rect(84, 86, 24, 16, "#ffffff", rx=2, sw=2)
    s.line("M92,94 L100,94 M96,90 L96,98", "#c93a2e", 2.6)
    for k in range(3):
        s.ellipse(74 + k * 18, 104 + (k % 2) * 2, 5, 3, "#d8402e", sw=1.8)
    return s


def scp529():
    # A grey tabby standing side-on that simply ends halfway along its body: head, chest and
    # front legs, then a clean straight edge where the back half should be.
    s = S()
    ground_shadow(s, 34, 0.2, cx=86)
    fur, stripe = "#9c9890", "#5e5a54"
    cut = 116
    d = "M60,122 Q66,108 90,110 L%d,110 L%d,152 L92,152 Q70,154 60,140 Z" % (cut, cut)
    cid = shaded(s, d, fur)
    s.group(cid, ['<path d="M%.1f,108 Q%.1f,130 %.1f,154" stroke="%s" stroke-width="5" fill="none"/>' % (x, x + 3, x - 1, stripe)
                  for x in (84, 96, 108)])
    s.path(d, "none")
    s.line("M%d,110 L%d,152" % (cut, cut), "#1e1a1c", 3.4)                   # the edge where it stops
    for x in (70, 84):                                                        # front legs
        s.path("M%d,148 L%d,%.1f L%d,%.1f L%d,148 Z" % (x - 5, x - 5, G - 4, x + 5, G - 4, x + 5), fur, sw=3.4)
        s.ellipse(x + 1, G - 3, 7, 4, fur, sw=3)
    # head, looking out to the left
    s.circle(58, 104, 19, fur, sw=OL)
    for ex, sx in ((46, -1), (68, 1)):
        s.path("M%.1f,94 L%.1f,76 L%.1f,92 Z" % (ex - 6 * sx, ex + 1 * sx, ex + 9 * sx), fur, sw=3.6)
        s.path("M%.1f,92 L%.1f,82 L%.1f,91 Z" % (ex - 2 * sx, ex + 1 * sx, ex + 5 * sx), "#e3a8a0", sw=0)
    for k in range(3):
        s.line("M%.1f,88 L%.1f,95" % (52 + k * 6, 52 + k * 6), stripe, 2.6)
    for x in (51, 64):
        s.ellipse(x, 104, 3.4, 4.2, "#6ab04a", sw=1.8)
        s.ellipse(x, 104, 1.2, 3.6, "#1a1a1a", sw=0)
    s.path("M55,112 L57,114 L59,112", "none", stroke=INK, sw=2)
    s.line("M50,114 L36,112 M50,116 L37,118 M64,114 L76,112", "#e8e4dc", 1.4)
    return s


def unknown():
    # A sealed delivery crate: nobody knows what's inside yet.
    s = S()
    ground_shadow(s, 52, 0.22)
    s.rect(44, 96, 104, 80, "#b08a58", rx=4, sw=OL)
    for y in (112, 136, 160):
        s.line("M48,%.1f L144,%.1f" % (y, y), "#8a6a40", 2.2, 0.8)
    s.path("M44,96 L148,176 M148,96 L44,176", "none", stroke="#8a6a40", sw=3)
    s.rect(60, 118, 72, 36, "#ece6d6", rx=3, sw=2.6)
    s.path("M96,122 L112,148 L80,148 Z", "#d63a2e", sw=2.4)
    s.text(96, 146, "!", 18, "#ffffff")
    for k in range(6):
        s.rect(46 + k * 17, 168, 9, 7, "#f0c020" if k % 2 == 0 else "#202020", rx=0, sw=0)
    s.rect(40, 88, 112, 12, "#9a7648", rx=3, sw=OL - 1)
    return s


# ---------------------------------------------------------------- SCP-914 (448x448)

def scp914():
    # A large wooden-and-brass clockwork machine: an intake booth on the left, an output booth
    # on the right, the central works between them with a big setting dial, a key and gears,
    # copper pipes running across.
    s = S()
    GY = 440
    s.ellipse(224, GY, 214, 10, "#000", sw=0, op=0.2)
    wood, wood_d = "#8a5a34", "#6a4226"
    brass, brass_d = "#c9a04a", "#8e6a28"
    # pipes behind
    for y in (352, 372):
        s.rect(110, y, 228, 12, "#b5703a", rx=6, sw=3.4)
        for x in (150, 200, 250, 300):
            s.rect(x, y - 2, 8, 16, brass_d, rx=2, sw=2)
    # booths
    for bx, label in ((24, "INTAKE"), (322, "OUTPUT")):
        s.rect(bx, 318, 102, 122, wood, rx=6, sw=OL)
        s.rect(bx - 4, 310, 110, 16, wood_d, rx=4, sw=OL - 1)
        for k in range(4):
            s.line("M%.1f,330 L%.1f,436" % (bx + 18 + k * 22, bx + 18 + k * 22), wood_d, 2.2, 0.7)
        s.rect(bx + 28, 356, 46, 80, "#1e1a18", rx=3, sw=3.4)                 # opening
        s.rect(bx + 28, 356, 46, 10, brass, rx=2, sw=2)
        s.rect(bx + 20, 334, 62, 16, "#ece2c8", rx=2, sw=2.4)
        s.text(bx + 51, 346, label, 11, "#3a2a1a")
    # central works
    s.rect(160, 300, 128, 140, wood, rx=8, sw=OL)
    s.rect(156, 292, 136, 16, wood_d, rx=4, sw=OL - 1)
    s.rect(172, 316, 104, 112, "#5a3c24", rx=6, sw=3)
    # gears visible through the casing
    for gx, gy, r, n in ((196, 404, 20, 10), (252, 408, 16, 8), (228, 420, 10, 6)):
        pts = []
        for k in range(n * 2):
            a = math.pi * k / n
            rr = r if k % 2 == 0 else r * 0.78
            pts.append((gx + math.cos(a) * rr, gy + math.sin(a) * rr))
        s.path("M" + " L".join("%.1f,%.1f" % p for p in pts) + " Z", brass, sw=2.6)
        s.circle(gx, gy, r * 0.3, brass_d, sw=2)
    # dial with five settings and a pointer
    s.circle(224, 356, 34, "#f0e6cc", sw=OL - 1)
    s.circle(224, 356, 34, "none", stroke=brass_d, sw=3)
    for k in range(5):
        a = math.radians(-150 + k * 30)
        s.line("M%.1f,%.1f L%.1f,%.1f" % (224 + math.cos(a) * 24, 356 + math.sin(a) * 24, 224 + math.cos(a) * 31,
                                           356 + math.sin(a) * 31), "#3a2a1a", 2.6)
    s.line("M224,356 L%.1f,%.1f" % (224 + math.cos(math.radians(-90)) * 26, 356 + math.sin(math.radians(-90)) * 26), "#b0302a", 4)
    s.circle(224, 356, 5, brass_d, sw=2)
    # key
    s.rect(266, 340, 8, 26, brass, rx=2, sw=2.2)
    s.circle(270, 336, 8, brass, sw=2.6)
    s.circle(270, 336, 3, "#5a3c24", sw=0)
    return s


ITEMS = {"173": scp173, "106": scp106, "096": scp096, "049": scp049, "131": scp131, "999": scp999, "500": scp500,
         "529": scp529, "unknown": unknown, "914": scp914}


def render(s, path, size):
    svg = s.svg().replace('viewBox="0 0 192 192" width="192" height="192"',
                          'viewBox="0 0 %d %d" width="%d" height="%d"' % (size, size, size, size))
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as fh:
        fh.write(svg)
        tmp = fh.name
    subprocess.run(["rsvg-convert", tmp, "-w", str(size), "-h", str(size), "-o", path], check=True)
    os.unlink(tmp)


if __name__ == "__main__":
    out = OUT
    args = sys.argv[1:]
    if args and args[0] == "--out":
        out, args = args[1], args[2:]
    os.makedirs(out, exist_ok=True)
    for k, fn in ITEMS.items():
        if args and k not in args:
            continue
        render(fn(), os.path.join(out, "%s.png" % k), 448 if k == "914" else 192)
        print("wrote", k)
