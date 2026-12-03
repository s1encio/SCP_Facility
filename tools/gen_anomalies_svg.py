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


# ---------------------------------------------------------------- shared materials

from gen_people_svg import item, rr, person, body, HEAD, hw_final, half_at  # noqa: E402
import gen_people_svg as gp  # noqa: E402

MAT = (
    # brass: bright band, warm shadow
    '<linearGradient id="aBrass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff0b8"/>'
    '<stop offset="0.25" stop-color="#e2b850"/><stop offset="0.6" stop-color="#b08430"/><stop offset="1" stop-color="#6a4a16"/></linearGradient>'
    + '<linearGradient id="aBrassH" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7a5518"/>'
      '<stop offset="0.3" stop-color="#f4d070"/><stop offset="0.55" stop-color="#c49638"/><stop offset="1" stop-color="#6a4a16"/></linearGradient>'
    # steel
    + '<linearGradient id="aSteel" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#6c7178"/>'
      '<stop offset="0.25" stop-color="#d8dde2"/><stop offset="0.5" stop-color="#a7adb4"/><stop offset="1" stop-color="#5a5f66"/></linearGradient>'
    # glass / jelly volume
    + '<radialGradient id="aGlass" cx="0.35" cy="0.3" r="0.8"><stop offset="0" stop-color="#fff" stop-opacity="0.55"/>'
      '<stop offset="0.25" stop-color="#fff" stop-opacity="0.08"/><stop offset="0.8" stop-color="#000" stop-opacity="0.08"/>'
      '<stop offset="1" stop-color="#000" stop-opacity="0.3"/></radialGradient>'
    + '<radialGradient id="aJelly" cx="0.5" cy="0.62" r="0.6"><stop offset="0" stop-color="#ffd27a" stop-opacity="0.85"/>'
      '<stop offset="0.6" stop-color="#ffb04a" stop-opacity="0.2"/><stop offset="1" stop-color="#c05a10" stop-opacity="0"/></radialGradient>'
    # tar: wet black with a cool sheen
    + '<linearGradient id="aTar" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#1a1614"/>'
      '<stop offset="0.3" stop-color="#3e3833"/><stop offset="0.55" stop-color="#25201d"/><stop offset="1" stop-color="#0c0a09"/></linearGradient>'
    # cast form lighting (any colour underneath)
    + '<linearGradient id="aForm" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff8ea" stop-opacity="0.28"/>'
      '<stop offset="0.35" stop-color="#fff8ea" stop-opacity="0.04"/><stop offset="0.6" stop-color="#1b1432" stop-opacity="0.06"/>'
      '<stop offset="1" stop-color="#1b1432" stop-opacity="0.45"/></linearGradient>'
    + '<linearGradient id="aVert" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0.1"/>'
      '<stop offset="0.55" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#1b1432" stop-opacity="0.35"/></linearGradient>'
    + '<radialGradient id="aBall" cx="0.34" cy="0.28" r="0.8"><stop offset="0" stop-color="#fff" stop-opacity="0.5"/>'
      '<stop offset="0.25" stop-color="#fff" stop-opacity="0.08"/><stop offset="0.7" stop-color="#1b1432" stop-opacity="0.1"/>'
      '<stop offset="1" stop-color="#1b1432" stop-opacity="0.5"/></radialGradient>'
    + '<pattern id="aGrain" width="40" height="6" patternUnits="userSpaceOnUse"><path d="M0,1.5 Q10,0.5 20,1.8 T40,1.4" '
      'stroke="#000" stroke-width="0.7" fill="none" opacity="0.3"/><path d="M0,4.4 Q12,3.6 22,4.8 T40,4.2" stroke="#fff" '
      'stroke-width="0.5" fill="none" opacity="0.15"/></pattern>'
)


def new_s():
    s = S()
    s.defs.append(MAT)
    return s


def lit(s, d, col, extra="", edge=True, ball=False, sw=None):
    """Fill d with col, cast form lighting (or ball lighting), optional extra inner SVG
    clipped to the shape, then the outline."""
    s.add('<path d="%s" fill="%s"/>' % (d, col))
    cid = s.clip(d)
    light = '<path d="%s" fill="url(#aBall)"/>' % d if ball else '<path d="%s" fill="url(#aForm)"/><path d="%s" fill="url(#aVert)"/>' % (d, d)
    s.add('<g clip-path="url(#%s)">%s%s</g>' % (cid, extra, light))
    if edge:
        s.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linejoin="round"/>' % (d, INK, sw or (OL - 0.6)))
    return cid


def specks(rng, n, x0, x1, y0, y1, cols, rmin, rmax, op=0.6):
    return "".join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" opacity="%.2f"/>' % (
        rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(rmin, rmax), rng.choice(cols), op) for _ in range(n))


def blotches(rng, n, x0, x1, y0, y1, col, rmin, rmax, op):
    return "".join('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="%s" opacity="%.2f" filter="url(#fSoft2)"/>' % (
        rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(rmin, rmax), rng.uniform(rmin, rmax) * 0.7, col, op) for _ in range(n))


def crack(s, pts, w=1.6):
    d = "M" + " L".join("%.1f,%.1f" % p for p in pts)
    s.add('<path d="%s" stroke="#fff" stroke-width="%.1f" fill="none" opacity="0.35" transform="translate(0.8,0.8)"/>' % (d, w * 0.7))
    s.add('<path d="%s" stroke="#2a2622" stroke-width="%.1f" fill="none" stroke-linejoin="round"/>' % (d, w))


def rebar(s, x0, y0, x1, y1):
    d = "M%.1f,%.1f L%.1f,%.1f" % (x0, y0, x1, y1)
    s.add('<path d="%s" stroke="#1e140c" stroke-width="6" stroke-linecap="round"/>' % d)
    s.add('<path d="%s" stroke="#8a4e24" stroke-width="4" stroke-linecap="round"/>' % d)
    s.add('<path d="%s" stroke="#c07a3c" stroke-width="1.4" stroke-linecap="round" opacity="0.8" transform="translate(-0.8,-0.8)"/>' % d)
    s.add('<path d="%s" stroke="#4a2a12" stroke-width="4" stroke-dasharray="1 2.2" opacity="0.8"/>' % d)     # ribs


def contact(s, cx, rx, op=0.32):
    s.add('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="8" fill="#000" opacity="%.2f" filter="url(#fRim)"/>' % (cx, G + 2, rx, op))


# ---------------------------------------------------------------- SCP-173

def scp173():
    # A crude figure cast from concrete around rebar: slab-like body, lumpy head with two
    # deep hollows, rebar ends, old paint drips, cracks and chips. Not based on any artwork.
    s = new_s()
    rng = random.Random(173)
    contact(s, 96, 44)
    # rubble at the base
    for _ in range(9):
        x, w = rng.uniform(58, 134), rng.uniform(3, 7)
        s.add('<path d="%s" fill="#8f8b82" stroke="#3a3833" stroke-width="1"/>' % rr(x, G - 3 - rng.uniform(0, 2), x + w, G + 1, 1.5))
    concrete = "#aaa59a"
    d = bell(96, 72, G, 25, 37)
    inner = (blotches(rng, 8, 60, 132, 80, 176, "#6e6a60", 6, 14, 0.35)          # water stains
             + specks(rng, 160, 56, 136, 70, 178, ["#7d7a72", "#c9c5bb", "#8e8a80", "#d8d4ca"], 0.5, 1.8, 0.7)
             + '<path d="M84,96 Q86,120 82,150 L88,152 Q92,118 90,98 Z" fill="#5b7a3c" opacity="0.7"/>'
             + '<path d="M86,150 q-1,6 1,10 q2,-4 1,-10 Z" fill="#5b7a3c" opacity="0.6"/>'
             + '<path d="M104,110 q8,-4 12,4 q-2,8 -10,6 q-6,-4 -2,-10 Z" fill="#7a2e20" opacity="0.75"/>'
             + '<path d="M109,120 L110.5,146 M113,118 L113.6,134" stroke="#7a2e20" stroke-width="2" opacity="0.6"/>')
    lit(s, d, concrete, inner)
    crack(s, [(96, 122), (100, 138), (95, 150), (99, 168)])
    crack(s, [(120, 100), (114, 112), (117, 124)], 1.2)
    # chipped edges: light fresh concrete where pieces broke off
    for x, y in ((63, 150), (129, 140), (72, 92)):
        s.add('<path d="M%.1f,%.1f l5,-2 l2,5 l-4,3 Z" fill="#cfcabf" stroke="#4a4740" stroke-width="0.9"/>' % (x, y))
    rebar(s, 74, 80, 62, 66)
    rebar(s, 118, 82, 131, 70)
    # head
    hd = "M74,46 Q72,22 92,18 Q114,16 118,36 Q122,56 108,64 Q90,70 80,62 Q72,56 74,46 Z"
    lit(s, hd, "#b0ab9f", specks(rng, 50, 72, 120, 16, 68, ["#7d7a72", "#c9c5bb", "#8e8a80"], 0.5, 1.6, 0.7)
        + blotches(rng, 3, 78, 116, 22, 62, "#6e6a60", 5, 9, 0.35), ball=True)
    for hp in ("M82,36 Q86,31 92,35 Q93,43 86,45 Q81,42 82,36 Z", "M101,40 Q107,36 111,41 Q109,47 103,47 Z"):
        s.add('<path d="%s" fill="#1a1816"/>' % hp)
        s.add('<path d="%s" fill="none" stroke="#e2ddd2" stroke-width="0.9" opacity="0.6" transform="translate(0.6,0.8)"/>' % hp)
    s.add('<path d="M112,30 Q114,44 110,58" stroke="#5b7a3c" stroke-width="3" fill="none" opacity="0.75"/>')
    crack(s, [(84, 24), (88, 30), (86, 34)], 1.1)
    rebar(s, 112, 22, 120, 10)
    return s


# ---------------------------------------------------------------- SCP-106

def scp106():
    # A stooped, decaying old man coated in wet black corrosion that runs off him into a
    # glossy puddle eating into the floor.
    s = new_s()
    rng = random.Random(106)
    # corroded floor ring and the puddle with reflections and ripples
    s.add('<ellipse cx="98" cy="%.1f" rx="72" ry="16" fill="#5a3e24" opacity="0.45" filter="url(#fSoft2)"/>' % (G + 2))
    pool = ("M30,%.1f Q40,%.1f 70,%.1f Q96,%.1f 130,%.1f Q162,%.1f 164,%.1f Q158,%.1f 120,%.1f Q90,%.1f 60,%.1f Q34,%.1f 30,%.1f Z"
            % (G, G - 10, G - 9, G - 12, G - 9, G - 8, G + 1, G + 11, G + 12, G + 14, G + 12, G + 9, G))
    s.add('<path d="%s" fill="#0b0908"/>' % pool)
    pc = s.clip(pool)
    s.add('<g clip-path="url(#%s)"><ellipse cx="70" cy="%.1f" rx="26" ry="3" fill="#8a8e96" opacity="0.4"/>'
          '<ellipse cx="128" cy="%.1f" rx="16" ry="2" fill="#8a8e96" opacity="0.3"/>'
          '<ellipse cx="98" cy="%.1f" rx="50" ry="8" fill="none" stroke="#3a3632" stroke-width="1"/>'
          '<ellipse cx="98" cy="%.1f" rx="62" ry="10" fill="none" stroke="#2a2622" stroke-width="1"/></g>' % (pc, G - 5, G + 6, G + 2, G + 3))
    body_d = bell(100, 78, G - 2, 21, 33)
    drips = "".join('<path d="M%.1f,%.1f q-3,%.1f 0,%.1f q3,-%.1f 0,-%.1f Z" fill="#0b0908" opacity="0.9"/>' % (
        x, y, h * 0.6, h, h * 0.4, h) for x, y, h in ((78, 92, 40), (90, 110, 50), (112, 98, 36), (122, 120, 44), (100, 140, 30)))
    inner = ('<path d="%s" fill="url(#aTar)"/>' % body_d
             + blotches(rng, 10, 70, 130, 84, 170, "#5a4a3e", 4, 9, 0.5)
             + drips
             + '<path d="M78,96 Q74,130 80,170" stroke="#e8eef8" stroke-width="2" fill="none" opacity="0.35"/>'
             + '<path d="M86,104 Q84,120 86,140" stroke="#e8eef8" stroke-width="1" fill="none" opacity="0.5"/>')
    lit(s, body_d, "#2a2420", inner)
    for x0, y0, x1, y1 in ((80, 94, 72, 160), (120, 94, 128, 160)):
        s.add('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#000" stroke-width="2" fill="none" opacity="0.5"/>' % (x0, y0, (x0 + x1) / 2 - 6, (y0 + y1) / 2, x1, y1))
    # long grey fingers dripping
    for x, y, sx in ((72, 162, -1), (128, 162, 1)):
        s.circle(x, y, 7, "#7a7068", sw=2.4)
        for k in range(3):
            s.add('<path d="M%.1f,%.1f q%.1f,8 %.1f,14" stroke="#211c1e" stroke-width="4.4" fill="none" stroke-linecap="round"/>'
                  '<path d="M%.1f,%.1f q%.1f,8 %.1f,14" stroke="#857a70" stroke-width="2.6" fill="none" stroke-linecap="round"/>'
                  % (x - 3 + k * 3, y + 2, sx * 1.5, sx * 2 + k - 1, x - 3 + k * 3, y + 2, sx * 1.5, sx * 2 + k - 1))
    # hunched head, low and forward: wrinkled grey skin, sunken eyes, a wide dark grin
    hd = "M79,58 a25,25 0 1,0 50,0 a25,25 0 1,0 -50,0"
    lit(s, hd, "#857a70", blotches(rng, 6, 82, 126, 36, 80, "#4a3e36", 3, 6, 0.6)
        + '<path d="M80,40 Q100,30 128,46 L130,30 L78,30 Z" fill="#1a1614"/>'
        + '<path d="M86,62 q4,10 0,22 M120,60 q-2,12 2,22 M104,82 q1,6 -1,10" stroke="#0b0908" stroke-width="3" fill="none" opacity="0.85"/>'
        + '<path d="M90,50 Q95,48 99,50 M109,50 Q114,48 118,50 M98,62 Q104,64 110,62" stroke="#3a302a" stroke-width="1" fill="none"/>', ball=True)
    for x in (95, 113):
        s.add('<ellipse cx="%.1f" cy="58" rx="5.5" ry="4.5" fill="#1a1410"/>' % x)
        s.circle(x, 58, 2.8, "#d8d2b8", sw=0)
        s.circle(x, 58, 1.1, "#3a2a20", sw=0)
    s.add('<path d="M91,70 Q104,78 117,69 Q104,73 91,70 Z" fill="#0b0908" stroke="#0b0908" stroke-width="1.6"/>')
    for x in (97, 101, 105, 109):
        s.add('<path d="M%.1f,71.5 L%.1f,74" stroke="#a89a78" stroke-width="1"/>' % (x, x + 0.4))
    return s


# ---------------------------------------------------------------- SCP-096

def scp096():
    # Very tall, pale and starved, joints and ribs showing, arms far too long, both hands
    # pressed over its face.
    s = new_s()
    contact(s, 96, 30)
    skin = "#e6e0d6"
    d = bell(96, 54, G, 15, 22)
    inner = ''.join('<path d="M%.1f,%.1f Q96,%.1f %.1f,%.1f" stroke="#a89e90" stroke-width="2" fill="none"/>'
                    '<path d="M%.1f,%.1f Q96,%.1f %.1f,%.1f" stroke="#fff" stroke-width="1" fill="none" opacity="0.6"/>'
                    % (84, y, y + 5, 108, y, 84, y - 2, y + 3, 108, y - 2) for y in (72, 82, 92, 102))
    inner += '<path d="M82,62 Q96,68 110,62" stroke="#a89e90" stroke-width="2.2" fill="none"/>'                     # collarbones
    inner += '<path d="M92,112 Q96,120 100,112" stroke="#a89e90" stroke-width="1.6" fill="none"/>'                  # navel
    inner += '<path d="M90,150 L88,176 M102,150 L104,176" stroke="#a89e90" stroke-width="2.2"/>'
    lit(s, d, skin, inner)
    # head
    lit(s, "M79,30 a17,17 0 1,0 34,0 a17,17 0 1,0 -34,0", skin, ball=True)
    # long arms bent up to the face: bony, knobbed elbows
    for sx in (-1, 1):
        arm = "M%.1f,62 Q%.1f,98 %.1f,122 Q%.1f,96 %.1f,48" % (96 + sx * 14, 96 + sx * 34, 96 + sx * 30, 96 + sx * 22, 96 + sx * 10)
        s.add('<path d="%s" stroke="%s" stroke-width="10.5" fill="none" stroke-linecap="round"/>' % (arm, INK))
        s.add('<path d="%s" stroke="%s" stroke-width="6" fill="none" stroke-linecap="round"/>' % (arm, skin))
        s.add('<path d="%s" stroke="#a89e90" stroke-width="1.6" fill="none" opacity="0.7" transform="translate(%.1f,1)"/>' % (arm, sx * 1.4))
        s.circle(96 + sx * 30, 121, 4.2, skin, sw=2.4)
    for sx in (-1, 1):
        hx = 96 + sx * 7
        s.ellipse(hx, 33, 9, 12, skin, sw=2.8, rot=sx * 12)
        s.add('<ellipse cx="%.1f" cy="36" rx="7" ry="8" fill="#a89e90" opacity="0.35" transform="rotate(%d %.1f 33)"/>' % (hx + sx, sx * 12, hx))
        for k in range(4):
            x0, x1 = hx + sx * (k * 2.8 - 4), hx + sx * (k * 2.8 - 5)
            s.add('<path d="M%.1f,26 L%.1f,%.1f" stroke="%s" stroke-width="4.2" stroke-linecap="round"/>'
                  '<path d="M%.1f,26 L%.1f,%.1f" stroke="%s" stroke-width="2.2" stroke-linecap="round"/>' % (x0, x1, 15 - k, INK, x0, x1, 15 - k, skin))
    s.path("M86,45 Q96,50 106,45", "none", stroke="#3a1a1a", sw=2.2)
    return s


# ---------------------------------------------------------------- SCP-049

def scp049():
    # A robed physician: heavy dark robe with deep folds, hood, a pale beaked mask with
    # round glass lenses in brass rims, leather belt and a doctor's bag.
    s = new_s()
    contact(s, 96, 50)
    robe = "#26232a"
    d = bell(96, 70, G, 30, 50)
    folds = "".join('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="%s" stroke-width="%.1f" fill="none" opacity="%.2f" filter="url(#fSoft2)"/>'
                    % (x0, 96, x0 + dx, 140, x0 + dx * 1.6, 182, c, w, o)
                    for x0, dx, c, w, o in ((72, -4, "#000", 5, 0.5), (78, -2, "#5a5560", 2, 0.5), (96, 0, "#000", 4, 0.45),
                                            (101, 1, "#5a5560", 2, 0.45), (118, 4, "#000", 5, 0.5), (123, 5, "#5a5560", 2, 0.4)))
    lit(s, d, robe, folds)
    # belt with a brass buckle, gloved hands, bag
    s.add('<path d="M58,128 Q96,134 134,128 L134,134 Q96,140 58,134 Z" fill="#4a3220" stroke="%s" stroke-width="1.2"/>' % INK)
    s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="1"/>' % (rr(91, 128.5, 101, 137.5, 1.5), INK))
    s.add('<path d="%s" fill="#4a3220"/>' % rr(94, 131, 98, 135, 0.5))
    bag = "M126,146 L156,146 Q158,146 158,149 L158,166 Q158,169 155,169 L127,169 Q124,169 124,166 L124,149 Q124,146 126,146 Z"
    lit(s, bag, "#6a4428", '<path d="M124,154 L158,154" stroke="#3a2414" stroke-width="1.2"/>'
        '<path d="M126,157 L156,157" stroke="#c8a070" stroke-width="0.6" stroke-dasharray="1.5 1.5" opacity="0.8"/>')
    s.add('<path d="M132,146 Q141,132 150,146" stroke="%s" stroke-width="4" fill="none"/><path d="M132,146 Q141,132 150,146" '
          'stroke="#6a4428" stroke-width="2.2" fill="none"/>' % INK)
    s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="0.9"/>' % (rr(138, 151, 144, 157, 1), INK))
    for x, y in ((134, 140), (60, 152)):
        s.add('<path d="M%.1f,%.1f a7,7 0 1,0 14,0 a7,7 0 1,0 -14,0" fill="#151416"/>' % (x - 7, y))
        s.add('<circle cx="%.1f" cy="%.1f" r="7" fill="url(#aBall)"/><circle cx="%.1f" cy="%.1f" r="7" fill="none" stroke="%s" stroke-width="2.4"/>' % (x, y, x, y, INK))
    # hood
    hood = "M66,58 Q64,14 96,12 Q128,14 126,58 Q112,72 96,72 Q80,72 66,58 Z"
    lit(s, hood, robe, '<ellipse cx="96" cy="46" rx="24" ry="26" fill="#0a090b"/>')
    # mask: pale, slightly cracked, stitched at the sides
    mk = "M76,44 a20,22 0 1,0 40,0 a20,22 0 1,0 -40,0"
    lit(s, mk, "#e2d8c2", '<path d="M104,26 L101,34 L104,40" stroke="#9a8e78" stroke-width="0.9" fill="none"/>'
        '<path d="M78,46 L80,46 M78,50 L80,50 M112,46 L114,46 M112,50 L114,50" stroke="#6a5e4a" stroke-width="1"/>', ball=True, sw=2.8)
    for x in (88, 104):
        s.add('<circle cx="%.1f" cy="40" r="6.4" fill="url(#aBrass)" stroke="%s" stroke-width="1.2"/>' % (x, INK))
        s.add('<circle cx="%.1f" cy="40" r="4.6" fill="#101014"/>' % x)
        s.add('<circle cx="%.1f" cy="40" r="4.6" fill="url(#aGlass)"/>' % x)
        s.circle(x - 1.8, 38.2, 1.3, "#ffffff", sw=0, op=0.85)
    beak = "M90,50 Q96,47 102,50 L97.5,82 Q96,85 94.5,82 Z"
    lit(s, beak, "#d6caae", '<path d="M96,52 L96,80" stroke="#a89a80" stroke-width="1.2"/>', ball=True, sw=2.4)
    for y in (58, 66):
        s.add('<circle cx="94.4" cy="%d" r="0.8" fill="#6a5e4a"/>' % y)
    return s


# ---------------------------------------------------------------- small and safe ones

def scp131():
    # Two little teardrop pods, one big eye each, glossy shells.
    s = new_s()
    for cx, col, tilt, iris in ((70, "#f0b23a", -10, "#4a8a3a"), (124, "#4a8ad8", 12, "#7a4a2a")):
        contact(s, cx, 20)
        d = "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
            cx + tilt * 0.4, 108, cx + 26, 150, cx + 16, G - 2, cx, G + 4, cx - 16, G - 2, cx - 26, 150, cx + tilt * 0.4, 108)
        lit(s, d, col, '<ellipse cx="%.1f" cy="%.1f" rx="16" ry="6" fill="#000" opacity="0.18" filter="url(#fSoft2)"/>' % (cx, G - 4), ball=True)
        s.add('<path d="M%.1f,128 Q%.1f,122 %.1f,120" stroke="#fff" stroke-width="2.4" fill="none" opacity="0.7" stroke-linecap="round"/>' % (cx - 12, cx - 8, cx - 3))
        s.circle(cx, 156, 11.5, "#f6f4ee", sw=2.6)
        s.add('<circle cx="%.1f" cy="156" r="11.5" fill="url(#aBall)" opacity="0.6"/>' % cx)
        s.circle(cx + 2, 157, 6.4, iris, sw=0)
        s.circle(cx + 2, 157, 3.4, "#0e0e10", sw=0)
        s.circle(cx - 0.5, 154, 2.0, "#ffffff", sw=0)
        s.circle(cx + 4, 160, 0.9, "#ffffff", sw=0, op=0.7)
    return s


def scp999():
    # A happy orange slime: translucent jelly with a warm inner glow, bubbles and a glossy
    # surface.
    s = new_s()
    contact(s, 96, 68, 0.25)
    d = ("M24,172 Q22,138 50,120 Q46,98 60,94 Q72,96 70,110 Q96,96 122,110 Q120,96 132,94 Q146,98 142,120 "
         "Q170,138 168,172 Q96,186 24,172 Z")
    s.add('<path d="%s" fill="#ec8a26"/>' % d)
    cid = s.clip(d)
    s.add('<g clip-path="url(#%s)"><path d="%s" fill="url(#aJelly)"/>'
          '<path d="M30,172 Q96,158 164,172 L170,190 L20,190 Z" fill="#a8480e" opacity="0.6"/>'
          '%s'
          '<ellipse cx="64" cy="122" rx="18" ry="8" fill="#fff" opacity="0.5"/>'
          '<ellipse cx="58" cy="120" rx="6" ry="3" fill="#fff" opacity="0.9"/>'
          '<path d="M140,128 Q154,140 158,160" stroke="#fff" stroke-width="2" fill="none" opacity="0.5"/></g>'
          % (cid, d, "".join('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#fff4d8" opacity="0.35" stroke="#fff" stroke-width="0.6"/>'
                             % (x, y, r) for x, y, r in ((50, 150, 3), (132, 156, 2.4), (118, 128, 1.8), (76, 164, 1.6), (150, 146, 1.4)))))
    s.add('<path d="%s" fill="none" stroke="#7a3608" stroke-width="%.1f" stroke-linejoin="round"/>' % (d, OL - 0.6))
    for x in (78, 114):
        s.ellipse(x, 140, 6, 8, "#2a1408", sw=0)
        s.circle(x - 2, 137, 2.2, "#ffffff", sw=0)
        s.circle(x + 1.5, 143, 1, "#ffffff", sw=0, op=0.7)
    s.path("M84,156 Q96,168 108,156", "none", stroke="#2a1408", sw=3.2)
    for x in (64, 128):
        s.add('<ellipse cx="%.1f" cy="152" rx="9" ry="4.5" fill="#ff6a5a" opacity="0.45" filter="url(#fSoft2)"/>' % x)
    return s


def scp500():
    # A small steel stand with a glass jar of red pills on it.
    s = new_s()
    contact(s, 96, 40, 0.25)
    # stand: brushed steel, bevelled top, drawer with a handle, screws
    s.add('<path d="%s" fill="url(#aSteel)" stroke="%s" stroke-width="%.1f"/>' % (rr(66, 118, 126, 178, 4), INK, OL - 0.6))
    s.add('<path d="%s" fill="url(#aVert)"/>' % rr(66, 118, 126, 178, 4))
    s.add('<path d="%s" fill="#8e949a" stroke="%s" stroke-width="1.4"/>' % (rr(72, 138, 120, 152, 2), INK))
    s.add('<path d="%s" fill="url(#aSteel)" stroke="%s" stroke-width="1"/>' % (rr(88, 143, 104, 147, 1.5), INK))
    for x, y in ((70, 122), (122, 122), (70, 174), (122, 174)):
        s.circle(x, y, 1.4, "#c8ccd2", stroke=INK, sw=0.7)
    s.add('<path d="%s" fill="url(#aSteel)" stroke="%s" stroke-width="%.1f"/>' % (rr(62, 110, 130, 122, 3), INK, OL - 1))
    s.add('<path d="M64,112 L128,112" stroke="#fff" stroke-width="1" opacity="0.7"/>')
    # jar: glass with pills inside, red cap, label
    jar = rr(78, 72, 114, 112, 8)
    s.add('<path d="%s" fill="#e8f0f2" opacity="0.55"/>' % jar)
    jc = s.clip(jar)
    rng = random.Random(500)
    pills = "".join('<ellipse cx="%.1f" cy="%.1f" rx="3.4" ry="2" fill="#d23a2a" stroke="#7a1a10" stroke-width="0.6" '
                    'transform="rotate(%d %.1f %.1f)"/>' % (x, y, rng.randint(-60, 60), x, y)
                    for x, y in [(rng.uniform(82, 110), rng.uniform(92, 110)) for _ in range(26)])
    s.add('<g clip-path="url(#%s)">%s<path d="%s" fill="url(#aGlass)"/>'
          '<rect x="82" y="76" width="4" height="32" rx="2" fill="#fff" opacity="0.6"/></g>' % (jc, pills, jar))
    s.add('<path d="%s" fill="#f4f0e6" stroke="%s" stroke-width="1"/>' % (rr(84, 82, 108, 96, 1.5), INK))
    s.add('<path d="M93,89 L99,89 M96,86 L96,92" stroke="#c43028" stroke-width="2.2"/>')
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f"/>' % (jar, INK, OL - 1.2))
    cap = rr(76, 62, 116, 75, 3.5)
    lit(s, cap, "#c43028", "".join('<path d="M%d,63 L%d,74" stroke="#7a1a10" stroke-width="1" opacity="0.6"/>' % (x, x)
                                   for x in range(80, 114, 3)), sw=OL - 1.2)
    return s


def scp529():
    # A grey tabby standing side-on that simply ends halfway along its body: head, chest and
    # front legs, then a clean straight edge where the back half should be.
    s = new_s()
    contact(s, 88, 32, 0.25)
    fur, stripe = "#a09a92", "#5e5852"
    cut = 116
    d = "M60,122 Q66,108 90,110 L%d,110 L%d,152 L92,152 Q70,154 60,140 Z" % (cut, cut)
    stripes = "".join('<path d="M%.1f,108 Q%.1f,130 %.1f,154" stroke="%s" stroke-width="%.1f" fill="none"/>' % (x, x + 3, x - 1, stripe, w)
                      for x, w in ((80, 4), (90, 5), (101, 4.5), (111, 4)))
    belly = '<path d="M64,140 Q80,154 110,152 L110,160 L60,160 Z" fill="#e8e2d6" opacity="0.8"/>'
    fur_lines = "".join('<path d="M%.1f,%.1f l2,3" stroke="#fff" stroke-width="0.6" opacity="0.4"/>' % (x, y)
                        for x in range(64, 114, 5) for y in range(114, 150, 6))
    lit(s, d, fur, stripes + belly + fur_lines)
    s.add('<path d="M%d,110 L%d,152" stroke="#141214" stroke-width="3"/>' % (cut, cut))
    for x in (70, 84):
        leg = "M%d,148 L%d,%.1f L%d,%.1f L%d,148 Z" % (x - 5, x - 5, G - 4, x + 5, G - 4, x + 5)
        lit(s, leg, fur, '<path d="M%d,160 L%d,160 M%d,166 L%d,166" stroke="%s" stroke-width="2"/>' % (x - 5, x + 5, x - 5, x + 5, stripe), sw=2.8)
        s.add('<ellipse cx="%.1f" cy="%.1f" rx="7" ry="4" fill="#e8e2d6" stroke="%s" stroke-width="2.4"/>' % (x + 1, G - 3, INK))
    # head
    for ex, sx in ((46, -1), (68, 1)):
        ear = "M%.1f,94 L%.1f,76 L%.1f,92 Z" % (ex - 6 * sx, ex + 1 * sx, ex + 9 * sx)
        lit(s, ear, fur, sw=2.8)
        s.add('<path d="M%.1f,92 L%.1f,82 L%.1f,91 Z" fill="#e3a8a0"/>' % (ex - 2 * sx, ex + 1 * sx, ex + 5 * sx))
    lit(s, "M39,104 a19,19 0 1,0 38,0 a19,19 0 1,0 -38,0", fur,
        "".join('<path d="M%.1f,87 L%.1f,95" stroke="%s" stroke-width="2.4"/>' % (52 + k * 6, 52 + k * 6, stripe) for k in range(3))
        + '<ellipse cx="58" cy="112" rx="10" ry="6" fill="#e8e2d6" opacity="0.85"/>', ball=True)
    for x in (51, 64):
        s.add('<ellipse cx="%.1f" cy="104" rx="3.6" ry="4.4" fill="#7ab84a" stroke="%s" stroke-width="1.4"/>' % (x, INK))
        s.add('<ellipse cx="%.1f" cy="104" rx="1.2" ry="3.6" fill="#101010"/>' % x)
        s.circle(x - 1.2, 102.6, 0.9, "#ffffff", sw=0)
    s.add('<path d="M55.6,110 L58,112 L60.4,110 Z" fill="#d08a88" stroke="%s" stroke-width="0.8"/>' % INK)
    s.add('<path d="M58,112 L58,114 M55,115 Q58,117 61,115" stroke="%s" stroke-width="1" fill="none"/>' % INK)
    s.add('<path d="M50,113 L34,110 M50,115 L35,117 M66,113 L80,110 M66,115 L79,117" stroke="#f4f0e8" stroke-width="1"/>')
    return s


def unknown():
    # A sealed delivery crate: nobody knows what's inside yet.
    s = new_s()
    contact(s, 96, 54, 0.3)
    wood, wood_d = "#b08a58", "#7a5a34"
    box = rr(44, 96, 148, 176, 2)
    planks = "".join('<rect x="44" y="%d" width="104" height="19" fill="%s"/>' % (y, c)
                     for y, c in ((96, "#b48e5c"), (116, "#a8824f"), (136, "#b28c5a"), (156, "#a47e4c")))
    planks += '<rect x="44" y="96" width="104" height="80" fill="url(#aGrain)"/>'
    planks += "".join('<path d="M44,%d L148,%d" stroke="#5a4024" stroke-width="1.2"/>' % (y, y) for y in (115.5, 135.5, 155.5))
    planks += '<ellipse cx="70" cy="146" rx="3" ry="1.8" fill="#6a4a28"/><ellipse cx="124" cy="104" rx="2.4" ry="1.4" fill="#6a4a28"/>'
    lit(s, box, wood, planks)
    for x0, y0, x1, y1 in ((48, 100, 144, 172), (144, 100, 48, 172)):
        s.add('<path d="M%d,%d L%d,%d" stroke="%s" stroke-width="7" stroke-linecap="square"/><path d="M%d,%d L%d,%d" '
              'stroke="#c49a66" stroke-width="5"/>' % (x0, y0, x1, y1, wood_d, x0, y0, x1, y1))
    for x, y in ((44, 96), (148, 96), (44, 176), (148, 176)):                                  # steel corners
        s.add('<path d="M%d,%d l%d,0 l0,%d l%d,0 l0,%d Z" fill="url(#aSteel)" stroke="%s" stroke-width="1"/>'
              % (x, y, 10 if x < 96 else -10, 3 if y < 136 else -3, -7 if x < 96 else 7, 7 if y < 136 else -7, INK))
    s.add('<path d="%s" fill="#ece6d6" stroke="%s" stroke-width="1.6"/>' % (rr(60, 120, 132, 152, 2), INK))
    s.add('<path d="M96,124 L111,148 L81,148 Z" fill="#d63a2e" stroke="%s" stroke-width="1.6"/>' % INK)
    s.text(96, 146, "!", 16, "#ffffff")
    s.text(96, 117, "SCP-???", 7.5, "#3a2a1a")
    for k in range(13):
        s.add('<path d="M%d,168 l8,0 l-4,8 l-8,0 Z" fill="%s"/>' % (44 + k * 8, "#f0c020" if k % 2 == 0 else "#202020"))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f"/>' % (box, INK, OL - 0.6))
    lid = rr(40, 88, 152, 100, 3)
    lit(s, lid, "#9a7648", '<rect x="40" y="88" width="112" height="12" fill="url(#aGrain)"/>')
    for x in (50, 96, 142):
        s.circle(x, 94, 1.4, "#c8ccd2", stroke=INK, sw=0.6)
    return s


# ---------------------------------------------------------------- SCP-914 (448x448)

def scp914():
    # A large wooden-and-brass clockwork machine: intake booth, output booth and the
    # central works between them with a big setting dial, a key, gears and copper pipes.
    s = new_s()
    GY = 440
    s.add('<ellipse cx="224" cy="%d" rx="214" ry="10" fill="#000" opacity="0.28" filter="url(#fRim)"/>' % GY)
    wood, wood_d = "#8a5a34", "#5e3a20"
    # copper pipes behind
    for y in (352, 372):
        s.add('<path d="%s" fill="#b5703a" stroke="%s" stroke-width="2.4"/>' % (rr(110, y, 338, y + 12, 6), INK))
        s.add('<path d="M112,%d L336,%d" stroke="#f0b080" stroke-width="2" opacity="0.7"/>' % (y + 3, y + 3))
        s.add('<path d="M112,%d L336,%d" stroke="#6a3a18" stroke-width="2" opacity="0.6"/>' % (y + 10, y + 10))
        for x in (150, 200, 250, 300):
            s.add('<path d="%s" fill="url(#aBrassH)" stroke="%s" stroke-width="1.4"/>' % (rr(x, y - 2, x + 8, y + 14, 2), INK))
    def panel(x0, y0, x1, y1, col):
        d = rr(x0, y0, x1, y1, 6)
        lit(s, d, col, '<rect x="%d" y="%d" width="%d" height="%d" fill="url(#aGrain)" transform="rotate(90 %d %d)"/>'
            % (x0 - 60, y0 + 30, (y1 - y0) + 120, (x1 - x0) + 60, (x0 + x1) / 2, (y0 + y1) / 2))
    for bx, label in ((24, "INTAKE"), (322, "OUTPUT")):
        panel(bx, 318, bx + 102, 440, wood)
        for k in range(4):
            s.add('<path d="M%d,330 L%d,436" stroke="%s" stroke-width="1.6" opacity="0.7"/>' % (bx + 18 + k * 22, bx + 18 + k * 22, wood_d))
        s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="2.4"/>' % (rr(bx - 4, 310, bx + 106, 326, 4), INK))
        s.add('<path d="%s" fill="#140f0c" stroke="%s" stroke-width="2.4"/>' % (rr(bx + 28, 356, bx + 74, 436, 3), INK))
        s.add('<path d="%s" fill="#000" opacity="0.5"/>' % rr(bx + 30, 358, bx + 72, 372, 2))
        s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="1.4"/>' % (rr(bx + 26, 352, bx + 76, 360, 2), INK))
        s.add('<path d="%s" fill="#ece2c8" stroke="%s" stroke-width="1.6"/>' % (rr(bx + 20, 334, bx + 82, 350, 2), INK))
        s.text(bx + 51, 346, label, 11, "#3a2a1a")
        for x, y in ((bx + 8, 330), (bx + 94, 330), (bx + 8, 430), (bx + 94, 430)):
            s.add('<circle cx="%d" cy="%d" r="3" fill="url(#aBrass)" stroke="%s" stroke-width="1"/>' % (x, y, INK))
    panel(160, 300, 288, 440, wood)
    s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="2.4"/>' % (rr(156, 292, 292, 308, 4), INK))
    s.add('<path d="%s" fill="#3a2414" stroke="%s" stroke-width="2"/>' % (rr(172, 316, 276, 428, 6), INK))
    s.add('<path d="%s" fill="#000" opacity="0.35"/>' % rr(174, 318, 274, 330, 4))
    # gears behind glass
    for gx, gy, r, n in ((196, 404, 20, 10), (252, 408, 16, 8), (228, 420, 10, 6)):
        pts = []
        for k in range(n * 2):
            a = math.pi * k / n
            rr_ = r if k % 2 == 0 else r * 0.78
            pts.append((gx + math.cos(a) * rr_, gy + math.sin(a) * rr_))
        gd = "M" + " L".join("%.1f,%.1f" % p for p in pts) + " Z"
        s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="1.6"/>' % (gd, INK))
        s.add('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="none" stroke="#6a4a16" stroke-width="1.2"/>' % (gx, gy, r * 0.55))
        for k in range(4):
            a = math.pi / 2 * k + 0.4
            s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#6a4a16" stroke-width="1.6"/>' % (gx, gy, gx + math.cos(a) * r * 0.55, gy + math.sin(a) * r * 0.55))
        s.add('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="url(#aSteel)" stroke="%s" stroke-width="1"/>' % (gx, gy, r * 0.22, INK))
    s.add('<path d="%s" fill="url(#aGlass)" opacity="0.6"/>' % rr(174, 380, 274, 426, 4))
    # dial: enamel face under glass, brass bezel, five settings, pointer
    s.add('<circle cx="224" cy="356" r="37" fill="url(#aBrass)" stroke="%s" stroke-width="2"/>' % INK)
    s.add('<circle cx="224" cy="356" r="31" fill="#f2ead4" stroke="#6a4a16" stroke-width="1.2"/>')
    labels = ["R", "C", "1:1", "F", "VF"]
    for k in range(5):
        a = math.radians(-150 + k * 30)
        s.line("M%.1f,%.1f L%.1f,%.1f" % (224 + math.cos(a) * 22, 356 + math.sin(a) * 22, 224 + math.cos(a) * 29,
                                           356 + math.sin(a) * 29), "#3a2a1a", 2.2)
    s.add('<path d="M224,356 L224,330" stroke="#8a1a14" stroke-width="3.2" stroke-linecap="round"/>')
    s.add('<circle cx="224" cy="356" r="5" fill="url(#aBrass)" stroke="%s" stroke-width="1.2"/>' % INK)
    s.add('<circle cx="224" cy="356" r="31" fill="url(#aGlass)" opacity="0.7"/>')
    # key
    s.add('<path d="%s" fill="url(#aBrassH)" stroke="%s" stroke-width="1.4"/>' % (rr(266, 340, 274, 366, 2), INK))
    s.add('<circle cx="270" cy="336" r="8" fill="url(#aBrass)" stroke="%s" stroke-width="1.6"/>' % INK)
    s.add('<circle cx="270" cy="336" r="3" fill="#3a2414"/>')
    return s


# ---------------------------------------------------------------- humanoid SCPs on the staff rig
# Same proportions, lighting and materials as the personnel (tools/gen_people_svg.py): a big
# round head on a short bell body, top-left key light, soft contact shadow. Front view only.

def _lk(skin):
    return {"skin": skin, "hair": "#000", "style": 3, "beard": 0, "brows": 0, "rng": random.Random(1)}


def scp173_v2():
    # Concrete cast round rebar: speckled aggregate, water stains, old paint drips, cracks,
    # chipped edges and rusted rods; a lumpy head with two deep hollows. Rubble at its base.
    rng = random.Random(173)
    concrete = "#aca79c"

    def outfit(s, view, stage):
        if stage == "base":
            under = [blotches(rng, 7, 58, 134, 80, 176, "#6e6a60", 6, 13, 0.35),
                     specks(rng, 170, 50, 142, 62, 180, ["#7d7a72", "#c9c5bb", "#8e8a80", "#d8d4ca"], 0.6, 2.0, 0.75),
                     '<path d="M80,84 Q82,120 78,168 L85,170 Q88,118 86,86 Z" fill="#5b7a3c" opacity="0.7"/>',
                     '<path d="M108,96 q10,-5 15,5 q-3,10 -13,7 q-7,-5 -2,-12 Z" fill="#7a2e20" opacity="0.75"/>',
                     '<path d="M114,110 L116,150 M119,108 L120,130" stroke="#7a2e20" stroke-width="2.4" opacity="0.6"/>']
            d, cid = body(s, view, concrete, 1.0, None, under=under)
            outfit.d = d
            return d
        crack(s, [(96, 100), (101, 124), (94, 146), (100, 172)], 2.2)
        crack(s, [(124, 86), (116, 104), (120, 120)], 1.8)
        for x, y in ((58, 150), (132, 136), (70, 90)):
            s.add('<path d="M%.1f,%.1f l7,-3 l3,7 l-6,4 Z" fill="#d4cfc4" stroke="#4a4740" stroke-width="1"/>' % (x, y))
        return outfit.d

    def kit(s, view):
        for _ in range(8):
            x, w = rng.uniform(56, 134), rng.uniform(3, 6)
            s.add('<path d="%s" fill="#958f86" stroke="#3a3833" stroke-width="0.9"/>' % rr(x, G - 3 - rng.uniform(0, 2), x + w, G + 1, 1.4))
        rebar(s, 70, 112, 58, 100)
        rebar(s, 122, 114, 135, 102)

    def face_fn(s, view, hcid):
        cx, cy, r = HEAD["s"]
        s.add('<g clip-path="url(#%s)"><rect x="0" y="0" width="192" height="120" fill="%s"/>%s%s</g>'
              % (hcid, concrete, specks(rng, 60, cx - r, cx + r, cy - r, cy + r, ["#7d7a72", "#c9c5bb", "#8e8a80"], 0.4, 1.4, 0.75),
                 blotches(rng, 3, cx - 18, cx + 18, cy - 18, cy + 18, "#6e6a60", 4, 8, 0.35)))
        for hp in ("M%.1f,%.1f q4,-5 9,-1 q1,7 -6,9 q-5,-2 -3,-8 Z" % (cx - 14, cy - 1), "M%.1f,%.1f q6,-4 9,1 q-2,6 -8,6 Z" % (cx + 4, cy + 1)):
            s.add('<path d="%s" fill="#161412"/><path d="%s" fill="none" stroke="#e6e1d6" stroke-width="0.8" opacity="0.6" transform="translate(0.6,0.8)"/>' % (hp, hp))
        s.add('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#5b7a3c" stroke-width="2.6" fill="none" opacity="0.75"/>' % (cx + 16, cy - 16, cx + 18, cy, cx + 14, cy + 16))
        crack(s, [(cx - 10, cy - 22), (cx - 6, cy - 14), (cx - 8, cy - 9)], 1.2)

    def hat(s, view):
        cx, cy, r = HEAD["s"]
        rebar(s, cx + 10, cy - r + 4, cx + 16, cy - r - 8)

    return person("s", _lk(concrete), outfit, face_fn=face_fn, hat=hat, kit=kit)


def scp106_v2():
    # A stooped, rotting old man coated in wet black corrosion that drips into a glossy
    # puddle eating into the floor; grey cracked skin, sunken pale eyes, a wide dark grin.
    rng = random.Random(106)

    def outfit(s, view, stage):
        if stage == "base":
            drips = "".join('<path d="M%.1f,%.1f q-3,%.1f 0,%.1f q3,-%.1f 0,-%.1f Z" fill="#0b0908" opacity="0.9"/>' % (
                x, y, h * 0.6, h, h * 0.4, h) for x, y, h in ((74, 80, 46), (88, 100, 56), (110, 86, 40), (122, 112, 50), (98, 130, 36)))
            under = [blotches(rng, 10, 60, 134, 74, 176, "#5a4a3e", 5, 10, 0.5), drips,
                     '<path d="M70,84 Q66,130 72,172" stroke="#e8eef8" stroke-width="2.6" fill="none" opacity="0.32"/>',
                     '<path d="M80,96 Q78,120 80,146" stroke="#e8eef8" stroke-width="1.2" fill="none" opacity="0.5"/>']
            d, cid = body(s, view, "#2a2420", 1.0, None, under=under)
            outfit.d = d
            return d
        return outfit.d

    def kit(s, view):
        # long grey fingers hanging at the sides, dripping
        for x, sx in ((56, -1), (136, 1)):
            s.circle(x, 152, 6.5, "#7a7068", sw=2.4)
            for k in range(3):
                s.add('<path d="M%.1f,155 q%.1f,7 %.1f,12" stroke="#211c1e" stroke-width="4" fill="none" stroke-linecap="round"/>'
                      '<path d="M%.1f,155 q%.1f,7 %.1f,12" stroke="#857a70" stroke-width="2.2" fill="none" stroke-linecap="round"/>'
                      % (x - 3 + k * 3, sx * 1.2, sx * 1.6 + k - 1, x - 3 + k * 3, sx * 1.2, sx * 1.6 + k - 1))

    def face_fn(s, view, hcid):
        cx, cy, r = HEAD["s"]
        s.add('<g clip-path="url(#%s)"><rect x="0" y="0" width="192" height="120" fill="#857a70"/>%s'
              '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" fill="#1a1614"/>'
              '<path d="M%.1f,%.1f q4,10 0,22 M%.1f,%.1f q-2,12 2,22" stroke="#0b0908" stroke-width="2.6" fill="none" opacity="0.85"/>'
              '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#3a302a" stroke-width="1" fill="none"/></g>'
              % (hcid, blotches(rng, 6, cx - 22, cx + 22, cy - 20, cy + 22, "#4a3e36", 3, 6, 0.6),
                 cx - r, cy - 12, cx, cy - 22, cx + r, cy - 10, cx + r, cy - r - 2, cx - r, cy - r - 2,
                 cx - 18, cy + 2, cx + 18, cy,
                 cx - 14, cy - 8, cx - 9, cy - 10, cx - 4, cy - 8, cx + 4, cy - 8, cx + 9, cy - 10, cx + 14, cy - 8))
        for x in (cx - 9, cx + 9):
            s.add('<ellipse cx="%.1f" cy="%.1f" rx="5.2" ry="4.4" fill="#120e0c"/>' % (x, cy + 1))
            s.circle(x, cy + 1, 2.4, "#d8d2b8", sw=0)
            s.circle(x, cy + 1, 0.9, "#3a2a20", sw=0)
        s.add('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" fill="#0b0908"/>' % (cx - 12, cy + 11, cx, cy + 19, cx + 12, cy + 10, cx, cy + 14, cx - 12, cy + 11))
        for x in range(-7, 9, 4):
            s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#9a8c6c" stroke-width="1"/>' % (cx + x, cy + 12.6, cx + x + 0.3, cy + 15))

    sp = person("s", _lk("#857a70"), outfit, face_fn=face_fn, kit=kit)
    # puddle under everything, replacing the plain shadow
    pool = ("M30,%.1f Q40,%.1f 70,%.1f Q96,%.1f 130,%.1f Q162,%.1f 164,%.1f Q158,%.1f 120,%.1f Q90,%.1f 60,%.1f Q34,%.1f 30,%.1f Z"
            % (G, G - 10, G - 9, G - 12, G - 9, G - 8, G + 1, G + 11, G + 12, G + 14, G + 12, G + 9, G))
    sp.defs.append(MAT)
    sp.defs.append('<clipPath id="pool106"><path d="%s"/></clipPath>' % pool)
    sp.parts[0] = ('<ellipse cx="98" cy="%.1f" rx="72" ry="16" fill="#5a3e24" opacity="0.45" filter="url(#fSoft2)"/>'
                   '<path d="%s" fill="#0b0908"/><g clip-path="url(#pool106)"><ellipse cx="66" cy="%.1f" rx="24" ry="3" fill="#8a8e96" opacity="0.4"/>'
                   '<ellipse cx="132" cy="%.1f" rx="14" ry="2" fill="#8a8e96" opacity="0.3"/>'
                   '<ellipse cx="98" cy="%.1f" rx="56" ry="9" fill="none" stroke="#3a3632" stroke-width="1"/></g>'
                   % (G + 2, pool, G - 5, G + 6, G + 3))
    return sp


def scp096_v2():
    # Pale and starved, ribs and collarbones showing, long bony hands pressed over its face.
    skin = "#e8e2d8"

    def outfit(s, view, stage):
        if stage == "base":
            ribs = "".join('<path d="M%.1f,%.1f Q96,%.1f %.1f,%.1f" stroke="#a89e90" stroke-width="2.6" fill="none"/>'
                           '<path d="M%.1f,%.1f Q96,%.1f %.1f,%.1f" stroke="#fff" stroke-width="1.2" fill="none" opacity="0.6"/>'
                           % (78, y, y + 6, 114, y, 78, y - 2.4, y + 3.6, 114, y - 2.4) for y in (90, 104, 118, 132))
            under = ['<path d="M70,74 Q96,84 122,74" stroke="#a89e90" stroke-width="3" fill="none"/>', ribs,
                     '<path d="M90,150 Q96,160 102,150" stroke="#a89e90" stroke-width="2" fill="none"/>']
            d, cid = body(s, view, skin, 0.86, None, under=under)
            outfit.d = d
            return d
        return outfit.d

    def face_fn(s, view, hcid):
        cx, cy, r = HEAD["s"]
        s.add('<g clip-path="url(#%s)"><ellipse cx="%.1f" cy="%.1f" rx="5" ry="3.2" fill="#2a1212"/></g>' % (hcid, cx, cy + 19))

    def hat(s, view):
        # both hands pressed over the face, long bony fingers spread up over the brow
        cx, cy, r = HEAD["s"]
        for sx in (-1, 1):
            hx = cx + sx * 8
            s.add('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="%s" stroke-width="9" fill="none" stroke-linecap="round"/>'
                  '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="%s" stroke-width="5.4" fill="none" stroke-linecap="round"/>'
                  % (cx + sx * (r + 4), cy + r + 6, cx + sx * (r - 2), cy + 14, hx, cy + 8, INK,
                     cx + sx * (r + 4), cy + r + 6, cx + sx * (r - 2), cy + 14, hx, cy + 8, skin))
            palm = "M%.1f,%.1f a9,11 0 1,0 18,0 a9,11 0 1,0 -18,0" % (hx - 9, cy + 2)
            s.add('<path d="%s" fill="%s" stroke="%s" stroke-width="2.4" transform="rotate(%d %.1f %.1f)"/>' % (palm, skin, INK, sx * 10, hx, cy + 2))
            s.add('<ellipse cx="%.1f" cy="%.1f" rx="6" ry="7" fill="#a89e90" opacity="0.35"/>' % (hx + sx, cy + 5))
            for k in range(4):
                x0, x1 = hx + sx * (k * 3 - 4.5), hx + sx * (k * 3 - 5.5)
                s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="%s" stroke-width="4.2" stroke-linecap="round"/>'
                      '<path d="M%.1f,%.1f L%.1f,%.1f" stroke="%s" stroke-width="2.2" stroke-linecap="round"/>'
                      % (x0, cy - 7, x1, cy - 20 + k, INK, x0, cy - 7, x1, cy - 20 + k, skin))
                s.circle(x1 + (x0 - x1) * 0.45, cy - 13 + k * 0.5, 0.9, "#a89e90", sw=0)

    return person("s", _lk(skin), outfit, face_fn=face_fn, hat=hat, bulk=0.86)


def scp049_v2():
    # A robed physician: heavy dark robe with folds, belt with a brass buckle, a leather
    # doctor's bag; under the hood a pale beaked mask with brass-rimmed glass lenses.
    robe = "#27242b"

    def outfit(s, view, stage):
        if stage == "base":
            folds = "".join('<path d="M%.1f,70 Q%.1f,130 %.1f,184" stroke="%s" stroke-width="%.1f" fill="none" opacity="%.2f" filter="url(#fSoft2)"/>'
                            % (x0, x0 + dx, x0 + dx * 1.6, c, w, o)
                            for x0, dx, c, w, o in ((70, -5, "#000", 6, 0.55), (76, -3, "#5a5560", 2.4, 0.5), (96, 0, "#000", 5, 0.45),
                                                    (101, 1, "#5a5560", 2.4, 0.45), (122, 5, "#000", 6, 0.55), (127, 6, "#5a5560", 2.4, 0.4)))
            d, cid = body(s, view, robe, 1.06, None, under=[folds])
            outfit.d = d
            return d
        return outfit.d

    def kit(s, view):
        y0 = 136
        hw = hw_final("s", y0, 1.06)
        s.add('<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" fill="#4a3220" stroke="%s" stroke-width="1.2"/>'
              % (96 - hw + 1, y0, 96 + hw - 1, y0, 96 + hw - 1, y0 + 5, 96 - hw + 1, y0 + 5, INK))
        s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="1"/>' % (rr(91, y0 - 1, 101, y0 + 6, 1.5), INK))
        bag = rr(118, 150, 148, 172, 3)
        s.add('<path d="M124,150 Q133,138 142,150" stroke="%s" stroke-width="3.6" fill="none"/><path d="M124,150 Q133,138 142,150" stroke="#6a4428" stroke-width="2" fill="none"/>' % INK)
        item(s, bag, "#6a4428")
        s.add('<path d="M118,158 L148,158" stroke="#3a2414" stroke-width="1.2"/>'
              '<path d="M120,161 L146,161" stroke="#c8a070" stroke-width="0.6" stroke-dasharray="1.5 1.5" opacity="0.8"/>')
        s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="0.9"/>' % (rr(130, 155, 136, 161, 1), INK))
        s.add('<path d="M121,147 a5.5,5.5 0 1,0 11,0 a5.5,5.5 0 1,0 -11,0" fill="#151416" stroke="%s" stroke-width="2"/>' % INK)

    def face_fn(s, view, hcid):
        cx, cy, r = HEAD["s"]
        # inside of the hood is dark; the mask sits in the middle
        s.add('<g clip-path="url(#%s)"><rect x="0" y="0" width="192" height="120" fill="#0b0a0c"/></g>' % hcid)
        mk = "M%.1f,%.1f a%.1f,%.1f 0 1,0 %.1f,0 a%.1f,%.1f 0 1,0 %.1f,0" % (cx - 17, cy + 2, 17, 19, 34, 17, 19, -34)
        lit(s, mk, "#e2d8c2", '<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f" stroke="#9a8e78" stroke-width="0.9" fill="none"/>'
            % (cx + 8, cy - 14, cx + 5, cy - 7, cx + 8, cy - 2), ball=True, sw=2.2)
        for x in (cx - 7.5, cx + 7.5):
            s.add('<circle cx="%.1f" cy="%.1f" r="5.6" fill="url(#aBrass)" stroke="%s" stroke-width="1.1"/>' % (x, cy - 2, INK))
            s.add('<circle cx="%.1f" cy="%.1f" r="4" fill="#101014"/><circle cx="%.1f" cy="%.1f" r="4" fill="url(#aGlass)"/>' % (x, cy - 2, x, cy - 2))
            s.circle(x - 1.5, cy - 3.6, 1.1, "#ffffff", sw=0, op=0.85)

    def hat(s, view):
        cx, cy, r = HEAD["s"]
        # hood: a cowl round the head, open at the face
        hood = ("M%.1f,%.1f a%.1f,%.1f 0 1,0 %.1f,0 a%.1f,%.1f 0 1,0 %.1f,0 Z M%.1f,%.1f a%.1f,%.1f 0 1,1 %.1f,0 a%.1f,%.1f 0 1,1 %.1f,0 Z"
                % (cx - r - 5, cy + 2, r + 5, r + 6, 2 * r + 10, r + 5, r + 6, -2 * r - 10,
                   cx - 19, cy + 3, 19, 22, 38, 19, 22, -38))
        s.add('<path d="%s" fill="%s" fill-rule="evenodd"/>' % (hood, robe))
        s.add('<path d="%s" fill="url(#aBall)" fill-rule="evenodd"/>' % hood)
        s.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" fill-rule="evenodd"/>' % (hood, INK, OL - 0.6))
        beak = "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
            cx - 5.5, cy + 6, cx, cy + 3.5, cx + 5.5, cy + 6, cx + 1.4, cy + 34, cx, cy + 37, cx - 1.4, cy + 34)
        lit(s, beak, "#d6caae", '<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#a89a80" stroke-width="1"/>' % (cx, cy + 7, cx, cy + 32), ball=True, sw=2.0)

    sp = person("s", _lk("#e2d8c2"), outfit, face_fn=face_fn, hat=hat, kit=kit, bulk=1.06)
    sp.defs.append(MAT)
    return sp


# ---------------------------------------------------------------- SCPs v3: own shapes, staff rendering
# Each SCP has its own silhouette, but is drawn exactly like the personnel: chunky proportions
# with a big head, flat colours, top-left key light (aForm/aVert on bodies, gSphere on heads),
# a cool rim light, a soft contact shadow and the same dark outline. Final sprite coordinates.

def head_ball(s, cx, cy, r, col, extra=""):
    """Head lit like the staff's: sphere shading, cool rim on the lower right, outline."""
    d = "M%.1f,%.1f a%.1f,%.1f 0 1,0 %.1f,0 a%.1f,%.1f 0 1,0 %.1f,0" % (cx - r, cy, r, r, 2 * r, r, r, -2 * r)
    s.add('<path d="%s" fill="%s"/>' % (d, col))
    cid = s.clip(d)
    s.add('<g clip-path="url(#%s)">%s<circle cx="%.1f" cy="%.1f" r="%.1f" fill="url(#gSphere)"/>'
          '<path d="M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f" fill="none" stroke="#a9c2ff" stroke-width="5" opacity="0.3" filter="url(#fRim)"/></g>'
          % (cid, extra, cx, cy, r, cx + r * 0.95, cy - r * 0.1, r, r, cx + r * 0.1, cy + r * 0.96))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f"/>' % (d, INK, OL))
    return cid


def body_lit(s, d, col, extra=""):
    """Body lit like the staff's: fill, extra detail, form light, cool rim, floor contact."""
    s.add('<path d="%s" fill="%s"/>' % (d, col))
    cid = s.clip(d)
    s.add('<g clip-path="url(#%s)">%s<path d="%s" fill="url(#aForm)"/><path d="%s" fill="url(#aVert)"/>'
          '<rect x="0" y="%.1f" width="192" height="20" fill="#1b1432" opacity="0.28" filter="url(#fRim)"/></g>'
          % (cid, extra, d, d, G - 6))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linejoin="round"/>' % (d, INK, OL))
    return cid


def floor_shadow(s, rx, cx=96, op=0.24):
    s.add('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="9" fill="#000" opacity="%.2f"/>' % (cx, G + 2, rx, op))


def scp173_v3():
    # A crude concrete statue: a squat, faceted slab of a body tapering up to a lumpy head,
    # rusted rebar poking out, a few cracks, old green and rust-red paint runs.
    s = new_s()
    rng = random.Random(1730)
    floor_shadow(s, 44)
    for x, w in ((60, 6), (72, 4), (118, 5), (128, 6)):
        s.add('<path d="%s" fill="#9a958b" stroke="%s" stroke-width="1.2"/>' % (rr(x, G - 4, x + w, G + 1, 1.5), INK))
    body = "M66,%.1f L60,140 L68,104 L82,96 L110,96 L124,104 L132,140 L126,%.1f Q96,%.1f 66,%.1f Z" % (G - 1, G - 1, G + 4, G - 1)
    detail = (specks(rng, 40, 60, 132, 96, 178, ["#8e8a80", "#c6c1b6"], 0.8, 1.8, 0.6)
              + '<path d="M80,110 L82,170 L87,170 L85,112 Z" fill="#5d7c40" opacity="0.75"/>'
              + '<path d="M106,118 q8,-3 11,4 q-3,7 -10,5 Z" fill="#83301f" opacity="0.8"/>'
              + '<path d="M110,128 L111,152" stroke="#83301f" stroke-width="2.4" opacity="0.7"/>'
              + '<path d="M68,104 L82,96 L82,178 L66,178 Z" fill="#fff" opacity="0.08"/>')                # facet
    body_lit(s, body, "#aea99e", detail)
    crack(s, [(96, 112), (100, 130), (94, 146), (99, 166)], 2.0)
    for x0, y0, x1, y1 in ((72, 106, 60, 94), (120, 106, 133, 96)):
        rebar(s, x0, y0, x1, y1)
    # lumpy head on a thick neck
    s.add('<path d="M84,98 L84,90 L108,90 L108,98 Z" fill="#a19c91" stroke="%s" stroke-width="%.1f"/>' % (INK, OL))
    hd = "M62,66 Q58,40 82,32 Q104,26 122,40 Q134,58 126,80 Q116,98 94,98 Q70,96 62,66 Z"
    s.add('<path d="%s" fill="#b2ad a2"/>'.replace("b2ad a2", "b2ada2") % hd)
    hc = s.clip(hd)
    s.add('<g clip-path="url(#%s)">%s<path d="%s" fill="url(#gSphere)"/>'
          '<path d="M128,60 A36,36 0 0 1 96,98" fill="none" stroke="#a9c2ff" stroke-width="5" opacity="0.3" filter="url(#fRim)"/></g>'
          % (hc, specks(rng, 26, 60, 130, 28, 98, ["#8e8a80", "#c6c1b6"], 0.8, 1.6, 0.6), hd))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linejoin="round"/>' % (hd, INK, OL))
    for hp in ("M78,60 q6,-6 13,-2 q2,9 -7,12 q-7,-2 -6,-10 Z", "M102,62 q8,-5 13,1 q-2,8 -10,8 q-5,-3 -3,-9 Z"):
        s.add('<path d="%s" fill="#141210"/><path d="%s" fill="none" stroke="#e6e1d6" stroke-width="1" opacity="0.55" transform="translate(0.8,1)"/>' % (hp, hp))
    s.add('<path d="M118,46 Q121,62 116,80" stroke="#5d7c40" stroke-width="3" fill="none" opacity="0.8"/>')
    crack(s, [(76, 40), (82, 48), (79, 54)], 1.4)
    rebar(s, 106, 34, 114, 18)
    return s


def scp106_v3():
    # A hunched, rotting old man melting into a puddle of black corrosion: a heavy, slumped
    # body with no clear base, long grey hands, a big sagging head pushed forward.
    s = new_s()
    rng = random.Random(1060)
    pool = ("M24,%.1f Q36,%.1f 70,%.1f Q96,%.1f 130,%.1f Q166,%.1f 170,%.1f Q162,%.1f 122,%.1f Q90,%.1f 58,%.1f Q28,%.1f 24,%.1f Z"
            % (G, G - 11, G - 10, G - 13, G - 10, G - 9, G + 1, G + 12, G + 13, G + 15, G + 13, G + 10, G))
    s.add('<ellipse cx="98" cy="%.1f" rx="76" ry="17" fill="#5a3e24" opacity="0.45" filter="url(#fSoft2)"/>' % (G + 2))
    s.add('<path d="%s" fill="#0b0908" stroke="%s" stroke-width="2"/>' % (pool, INK))
    pc = s.clip(pool)
    s.add('<g clip-path="url(#%s)"><ellipse cx="64" cy="%.1f" rx="24" ry="3" fill="#8a8e96" opacity="0.45"/>'
          '<ellipse cx="134" cy="%.1f" rx="14" ry="2" fill="#8a8e96" opacity="0.3"/></g>' % (pc, G - 6, G + 6))
    # slumped body that melts into the puddle (dripping lower edge)
    body = ("M54,%.1f Q50,140 64,116 Q80,98 100,100 Q124,102 136,122 Q146,146 140,%.1f "
            "Q134,%.1f 128,%.1f Q122,%.1f 114,%.1f Q106,%.1f 98,%.1f Q88,%.1f 80,%.1f Q70,%.1f 62,%.1f Q58,%.1f 54,%.1f Z"
            % (G - 2, G - 2, G + 4, G - 1, G + 5, G - 1, G + 6, G - 2, G + 5, G - 1, G + 4, G - 2, G + 3, G - 2))
    drips = "".join('<path d="M%.1f,%.1f q-3,%.1f 0,%.1f q3,-%.1f 0,-%.1f Z" fill="#0b0908" opacity="0.9"/>' % (
        x, y, h * 0.6, h, h * 0.4, h) for x, y, h in ((72, 112, 40), (90, 108, 50), (112, 106, 42), (126, 120, 40)))
    body_lit(s, body, "#2c2622", blotches(rng, 7, 60, 136, 104, 176, "#5a4a3e", 5, 9, 0.5) + drips
             + '<path d="M66,120 Q62,150 68,174" stroke="#e8eef8" stroke-width="2.4" fill="none" opacity="0.35"/>')
    # long grey hands hanging in front
    for x, sx in ((62, -1), (130, 1)):
        s.add('<path d="M%.1f,148 a8,8 0 1,0 16,0 a8,8 0 1,0 -16,0" fill="#7d736a" stroke="%s" stroke-width="2.6"/>' % (x - 8, INK))
        for k in range(3):
            s.add('<path d="M%.1f,152 q%.1f,9 %.1f,16" stroke="%s" stroke-width="4.6" fill="none" stroke-linecap="round"/>'
                  '<path d="M%.1f,152 q%.1f,9 %.1f,16" stroke="#8a7e74" stroke-width="2.6" fill="none" stroke-linecap="round"/>'
                  % (x - 4 + k * 4, sx * 1.4, sx * 2 + k - 1, INK, x - 4 + k * 4, sx * 1.4, sx * 2 + k - 1))
    # big sagging head, low and forward
    cx, cy, r = 98, 86, 32
    extra = (blotches(rng, 6, cx - 26, cx + 26, cy - 24, cy + 24, "#4a3e36", 4, 7, 0.6)
             + '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" fill="#1a1614"/>' % (cx - r, cy - 14, cx, cy - 26, cx + r, cy - 12, cx + r, cy - r - 2, cx - r, cy - r - 2)
             + '<path d="M%.1f,%.1f q4,12 0,26 M%.1f,%.1f q-2,14 2,26" stroke="#0b0908" stroke-width="3" fill="none" opacity="0.85"/>' % (cx - 13, cy + 4, cx + 13, cy + 3))
    head_ball(s, cx, cy, r, "#857a70", extra)
    for x in (cx - 11, cx + 11):
        s.add('<ellipse cx="%.1f" cy="%.1f" rx="6.4" ry="5.4" fill="#120e0c"/>' % (x, cy - 1))
        s.circle(x, cy - 1, 2.8, "#d8d2b8", sw=0)
        s.circle(x, cy - 1, 1.1, "#3a2a20", sw=0)
    s.add('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" fill="#0b0908"/>' % (cx - 14, cy + 12, cx, cy + 22, cx + 14, cy + 11, cx, cy + 16, cx - 14, cy + 12))
    return s


def scp096_v3():
    # Pale, starved and too tall: a narrow body, knobbly shoulders, very long arms bent up so
    # both bony hands cover its face.
    s = new_s()
    floor_shadow(s, 32)
    skin = "#e8e2d8"
    body = "M74,%.1f Q70,140 76,104 Q84,86 96,86 Q108,86 116,104 Q122,140 118,%.1f Q96,%.1f 74,%.1f Z" % (G - 1, G - 1, G + 4, G - 1)
    ribs = "".join('<path d="M80,%.1f Q96,%.1f 112,%.1f" stroke="#ab9f90" stroke-width="2.4" fill="none"/>'
                   '<path d="M80,%.1f Q96,%.1f 112,%.1f" stroke="#fff" stroke-width="1.1" fill="none" opacity="0.6"/>'
                   % (y, y + 5, y, y - 2.2, y + 2.8, y - 2.2) for y in (110, 120, 130, 140))
    body_lit(s, body, skin, '<path d="M80,96 Q96,102 112,96" stroke="#ab9f90" stroke-width="2.6" fill="none"/>' + ribs
             + '<path d="M92,160 Q96,166 100,160" stroke="#ab9f90" stroke-width="1.8" fill="none"/>')
    # head
    cx, cy, r = 96, 60, 27
    head_ball(s, cx, cy, r, skin)
    s.add('<ellipse cx="%.1f" cy="%.1f" rx="5" ry="3.4" fill="#2a1212"/>' % (cx, cy + 19))
    # very long arms: from the shoulders down past the waist, then up to the face
    for sx in (-1, 1):
        arm = "M%.1f,96 Q%.1f,138 %.1f,150 Q%.1f,128 %.1f,%.1f" % (96 + sx * 16, 96 + sx * 34, 96 + sx * 30, 96 + sx * 24, 96 + sx * 12, cy + 12)
        s.add('<path d="%s" stroke="%s" stroke-width="11" fill="none" stroke-linecap="round" stroke-linejoin="round"/>' % (arm, INK))
        s.add('<path d="%s" stroke="%s" stroke-width="6.6" fill="none" stroke-linecap="round" stroke-linejoin="round"/>' % (arm, skin))
        s.add('<path d="%s" stroke="#1b1432" stroke-width="2.6" fill="none" opacity="0.18" transform="translate(%.1f,1)"/>' % (arm, sx * 1.6))
        s.circle(96 + sx * 30, 149, 4.6, skin, sw=2.4)                               # knobbly elbow
        hx = cx + sx * 9
        palm = "M%.1f,%.1f a10,12 0 1,0 20,0 a10,12 0 1,0 -20,0" % (hx - 10, cy + 2)
        s.add('<path d="%s" fill="%s" stroke="%s" stroke-width="2.6" transform="rotate(%d %.1f %.1f)"/>' % (palm, skin, INK, sx * 10, hx, cy + 2))
        s.add('<ellipse cx="%.1f" cy="%.1f" rx="7" ry="8" fill="#ab9f90" opacity="0.35"/>' % (hx + sx, cy + 6))
        for k in range(4):
            x0, x1 = hx + sx * (k * 3.4 - 5), hx + sx * (k * 3.4 - 6)
            s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="%s" stroke-width="4.6" stroke-linecap="round"/>'
                  '<path d="M%.1f,%.1f L%.1f,%.1f" stroke="%s" stroke-width="2.4" stroke-linecap="round"/>'
                  % (x0, cy - 8, x1, cy - 24 + k, INK, x0, cy - 8, x1, cy - 24 + k, skin))
    return s


def scp049_v3():
    # A robed physician: a wide, heavy cone of a robe with deep folds, belt and buckle, a
    # leather bag; a big hood framing a pale beaked mask with brass-rimmed glass eyes.
    s = new_s()
    floor_shadow(s, 50)
    robe = "#28252c"
    body = "M50,%.1f Q52,140 70,110 Q82,98 96,98 Q110,98 122,110 Q140,140 142,%.1f Q96,%.1f 50,%.1f Z" % (G - 1, G - 1, G + 5, G - 1)
    folds = "".join('<path d="M%.1f,110 Q%.1f,140 %.1f,184" stroke="%s" stroke-width="%.1f" fill="none" opacity="%.2f" filter="url(#fSoft2)"/>'
                    % (x0, x0 + dx, x0 + dx * 1.8, c, w, o)
                    for x0, dx, c, w, o in ((76, -6, "#000", 6, 0.55), (82, -4, "#5c5662", 2.4, 0.5), (96, 0, "#000", 5, 0.45),
                                            (101, 1, "#5c5662", 2.4, 0.45), (116, 6, "#000", 6, 0.55), (121, 7, "#5c5662", 2.4, 0.4)))
    body_lit(s, body, robe, folds)
    s.add('<path d="M62,138 Q96,143 130,138 L131,144 Q96,149 61,144 Z" fill="#4a3220" stroke="%s" stroke-width="1.4"/>' % INK)
    s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="1.2"/>' % (rr(91, 137.5, 101, 146.5, 1.5), INK))
    # bag
    s.add('<path d="M124,152 Q134,138 144,152" stroke="%s" stroke-width="4" fill="none"/><path d="M124,152 Q134,138 144,152" stroke="#6a4428" stroke-width="2.2" fill="none"/>' % INK)
    item(s, rr(118, 152, 150, 175, 3), "#6a4428")
    s.add('<path d="M118,160 L150,160" stroke="#3a2414" stroke-width="1.2"/><path d="M120,163 L148,163" stroke="#c8a070" stroke-width="0.6" stroke-dasharray="1.5 1.5" opacity="0.8"/>')
    s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="0.9"/>' % (rr(131, 157, 137, 163, 1), INK))
    s.add('<path d="M117,150 a6,6 0 1,0 12,0 a6,6 0 1,0 -12,0" fill="#151416" stroke="%s" stroke-width="2.2"/>' % INK)
    # hood (big, round) with a dark opening and the mask inside
    cx, cy, r = 96, 70, 36
    hood = "M%.1f,%.1f a%.1f,%.1f 0 1,0 %.1f,0 a%.1f,%.1f 0 1,0 %.1f,0" % (cx - r, cy, r, r + 2, 2 * r, r, r + 2, -2 * r)
    s.add('<path d="%s" fill="%s"/>' % (hood, robe))
    hc = s.clip(hood)
    s.add('<g clip-path="url(#%s)"><ellipse cx="%.1f" cy="%.1f" rx="24" ry="27" fill="#0a090b"/>'
          '<path d="%s" fill="url(#gSphere)"/></g>' % (hc, cx, cy + 4, hood))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f"/>' % (hood, INK, OL))
    mk = "M%.1f,%.1f a19,21 0 1,0 38,0 a19,21 0 1,0 -38,0" % (cx - 19, cy + 2)
    s.add('<path d="%s" fill="#e2d8c2"/>' % mk)
    mc = s.clip(mk)
    s.add('<g clip-path="url(#%s)"><path d="%s" fill="url(#gSphere)"/>'
          '<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f" stroke="#9a8e78" stroke-width="1" fill="none"/></g>'
          % (mc, mk, cx + 8, cy - 15, cx + 5, cy - 8, cx + 8, cy - 3))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="2.4"/>' % (mk, INK))
    for x in (cx - 8.5, cx + 8.5):
        s.add('<circle cx="%.1f" cy="%.1f" r="6.4" fill="url(#aBrass)" stroke="%s" stroke-width="1.2"/>' % (x, cy - 2, INK))
        s.add('<circle cx="%.1f" cy="%.1f" r="4.6" fill="#101014"/><circle cx="%.1f" cy="%.1f" r="4.6" fill="url(#aGlass)"/>' % (x, cy - 2, x, cy - 2))
        s.circle(x - 1.7, cy - 3.8, 1.2, "#ffffff", sw=0, op=0.85)
    beak = "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
        cx - 6, cy + 7, cx, cy + 4, cx + 6, cy + 7, cx + 1.6, cy + 40, cx, cy + 43, cx - 1.6, cy + 40)
    s.add('<path d="%s" fill="#d6caae"/>' % beak)
    bc = s.clip(beak)
    s.add('<g clip-path="url(#%s)"><rect x="%.1f" y="0" width="20" height="192" fill="#1b1432" opacity="0.25"/></g>' % (bc, cx + 1))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="2.2"/>' % (beak, INK))
    return s


# ---------------------------------------------------------------- SCPs v4: more realistic detail
MAT4 = (
    '<radialGradient id="aVein" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#7a8aa8" stop-opacity="0.5"/>'
    '<stop offset="1" stop-color="#7a8aa8" stop-opacity="0"/></radialGradient>'
    + '<filter id="aRough" x="-5%" y="-5%" width="110%" height="110%"><feTurbulence type="fractalNoise" baseFrequency="0.09" '
      'numOctaves="2" seed="7"/><feDisplacementMap in="SourceGraphic" scale="3.2" xChannelSelector="R" yChannelSelector="G"/></filter>'
    + '<filter id="aGrit" x="0" y="0" width="1" height="1"><feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves="2" seed="3" result="n"/>'
      '<feColorMatrix in="n" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -1.6 1.05" result="m"/>'
      '<feComposite in="m" in2="SourceGraphic" operator="in"/></filter>'
)


def grit(cid, op=0.25):
    """Fine dark grain over a clipped area (dust, pores, cast concrete)."""
    return '<rect x="0" y="0" width="192" height="192" fill="#000" opacity="%.2f" filter="url(#aGrit)"/>' % op


def fold(x0, y0, x1, y1, x2, y2, dark="#000", lite="#ffffff", w=5, o=0.5):
    """A cloth fold: soft dark crease with a light ridge beside it."""
    return ('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="%s" stroke-width="%.1f" fill="none" opacity="%.2f" filter="url(#fSoft2)"/>'
            '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="%s" stroke-width="%.1f" fill="none" opacity="%.2f" filter="url(#fSoft2)"/>'
            % (x0, y0, x1, y1, x2, y2, dark, w, o, x0 - 3, y0, x1 - 3, y1, x2 - 3, y2, lite, w * 0.45, o * 0.45))


def scp173_v4():
    # Rough-cast concrete statue: uneven surface, exposed aggregate, a rebar cage showing
    # where chunks broke off, rusty bleed-through, old spray paint with overspray, grime.
    s = new_s()
    s.defs.append(MAT4)
    rng = random.Random(1731)
    floor_shadow(s, 46, op=0.3)
    s.add('<ellipse cx="96" cy="%.1f" rx="44" ry="7" fill="#6e6a62" opacity="0.5" filter="url(#fSoft2)"/>' % (G + 1))    # dust
    for x, w, h in ((56, 7, 5), (68, 4, 3), (116, 5, 4), (126, 8, 5), (86, 3, 2)):
        s.add('<path d="M%.1f,%.1f l%.1f,-%.1f l%.1f,1 l1,%.1f Z" fill="#a19c92" stroke="%s" stroke-width="1.1"/>' % (x, G + 1, w * 0.4, h, w * 0.6, h, INK))
    body = "M66,%.1f L61,144 L66,112 L76,100 L88,95 L106,95 L118,101 L127,114 L132,146 L126,%.1f Q96,%.1f 66,%.1f Z" % (G - 1, G - 1, G + 4, G - 1)
    detail = (grit(0, 0.35)
              + specks(rng, 70, 60, 132, 96, 178, ["#8a867c", "#c9c4b8", "#77736a"], 0.8, 2.2, 0.7)
              + blotches(rng, 5, 62, 130, 140, 178, "#5e5a50", 8, 14, 0.45)                             # damp/grime low down
              + '<path d="M86,96 L84,178" stroke="#000" stroke-width="1" opacity="0.25"/>'              # cast seam
              # broken-off patch with the rebar cage behind it
              + '<path d="M102,126 L118,122 L122,136 L112,146 L100,140 Z" fill="#5a564e"/>'
              + '<path d="M104,128 L120,128 M103,136 L119,136 M108,124 L108,144 M115,123 L116,142" stroke="#7a4220" stroke-width="2.2"/>'
              + '<path d="M104,127 L120,127 M103,135 L119,135" stroke="#c07a3c" stroke-width="0.8" opacity="0.8"/>'
              # rust bleed and paint
              + '<path d="M112,146 Q113,160 110,176" stroke="#8a4a22" stroke-width="3" fill="none" opacity="0.55" filter="url(#fSoft2)"/>'
              + '<path d="M78,112 Q80,140 77,176" stroke="#4e8a3a" stroke-width="7" fill="none" opacity="0.25" filter="url(#fSoft)"/>'
              + '<path d="M78,112 Q80,140 77,176" stroke="#4e8a3a" stroke-width="3" fill="none" opacity="0.8"/>'
              + '<path d="M80,150 L80,164 M76,128 L75,140" stroke="#4e8a3a" stroke-width="1.6" opacity="0.7"/>')
    s.add('<g filter="url(#aRough)">')
    body_lit(s, body, "#aaa499", detail)
    s.add('</g>')
    crack(s, [(92, 104), (96, 120), (91, 134), (95, 152), (91, 170)], 1.8)
    crack(s, [(70, 120), (76, 128)], 1.2)
    # neck and head, rough-cast
    s.add('<g filter="url(#aRough)"><path d="M84,98 L83,88 L109,88 L108,98 Z" fill="#a39e93" stroke="%s" stroke-width="%.1f"/></g>' % (INK, OL))
    hd = "M62,66 Q58,40 82,32 Q104,26 122,40 Q134,58 126,80 Q116,98 94,98 Q70,96 62,66 Z"
    s.add('<g filter="url(#aRough)"><path d="%s" fill="#b0aaa0"/>' % hd)
    hc = s.clip(hd)
    s.add('<g clip-path="url(#%s)">%s%s<path d="%s" fill="url(#gSphere)"/>'
          '<path d="M128,60 A36,36 0 0 1 96,98" fill="none" stroke="#a9c2ff" stroke-width="5" opacity="0.3" filter="url(#fRim)"/></g>'
          % (hc, grit(0, 0.35), specks(rng, 40, 60, 130, 28, 98, ["#8a867c", "#c9c4b8"], 0.8, 1.8, 0.7), hd))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linejoin="round"/></g>' % (hd, INK, OL))
    for hp in ("M77,60 q6,-7 14,-3 q3,10 -7,13 q-8,-2 -7,-10 Z", "M102,62 q9,-6 14,1 q-2,9 -11,9 q-6,-3 -3,-10 Z"):
        s.add('<path d="%s" fill="#0f0e0c"/><path d="%s" fill="none" stroke="#e6e1d6" stroke-width="1" opacity="0.55" transform="translate(0.8,1)"/>' % (hp, hp))
    s.add('<path d="M117,44 Q121,62 116,82" stroke="#4e8a3a" stroke-width="6" fill="none" opacity="0.25" filter="url(#fSoft)"/>'
          '<path d="M117,44 Q121,62 116,82" stroke="#4e8a3a" stroke-width="2.6" fill="none" opacity="0.8"/>')
    s.add('<path d="M84,80 q4,2 8,0" stroke="#8a4a22" stroke-width="1.8" fill="none" opacity="0.6"/>')
    crack(s, [(74, 40), (81, 48), (78, 56)], 1.3)
    return s


def scp106_v4():
    # A decaying old man: wrinkled, mottled grey-brown skin coming away in places, wet black
    # corrosion oozing from him in glossy runs, a corroded floor and a deep tar puddle.
    s = new_s()
    s.defs.append(MAT4)
    rng = random.Random(1061)
    # corroded floor: rust halo, pitting, the puddle with depth and reflections
    s.add('<ellipse cx="98" cy="%.1f" rx="80" ry="18" fill="#3a2814" opacity="0.6" filter="url(#fSoft2)"/>' % (G + 2))
    s.add(specks(rng, 40, 26, 170, G - 10, G + 14, ["#3a2a1a", "#7a5a34"], 0.6, 1.6, 0.6))
    pool = ("M24,%.1f Q36,%.1f 70,%.1f Q96,%.1f 130,%.1f Q166,%.1f 170,%.1f Q162,%.1f 122,%.1f Q90,%.1f 58,%.1f Q28,%.1f 24,%.1f Z"
            % (G, G - 11, G - 10, G - 13, G - 10, G - 9, G + 1, G + 12, G + 13, G + 15, G + 13, G + 10, G))
    s.add('<path d="%s" fill="#070605" stroke="#1a1410" stroke-width="2"/>' % pool)
    pc = s.clip(pool)
    s.add('<g clip-path="url(#%s)"><ellipse cx="60" cy="%.1f" rx="26" ry="3.2" fill="#9aa0aa" opacity="0.5"/>'
          '<ellipse cx="54" cy="%.1f" rx="8" ry="1.4" fill="#ffffff" opacity="0.6"/>'
          '<ellipse cx="136" cy="%.1f" rx="16" ry="2.2" fill="#9aa0aa" opacity="0.35"/>'
          '<ellipse cx="98" cy="%.1f" rx="60" ry="10" fill="none" stroke="#2a2420" stroke-width="1.2"/>'
          '<circle cx="74" cy="%.1f" r="2.6" fill="none" stroke="#3a3430" stroke-width="0.8"/><circle cx="124" cy="%.1f" r="2" fill="none" stroke="#3a3430" stroke-width="0.8"/></g>'
          % (pc, G - 6, G - 7, G + 6, G + 3, G + 7, G + 2))
    body = ("M54,%.1f Q50,140 64,116 Q80,98 100,100 Q124,102 136,122 Q146,146 140,%.1f "
            "Q134,%.1f 128,%.1f Q122,%.1f 114,%.1f Q106,%.1f 98,%.1f Q88,%.1f 80,%.1f Q70,%.1f 62,%.1f Q58,%.1f 54,%.1f Z"
            % (G - 2, G - 2, G + 4, G - 1, G + 5, G - 1, G + 6, G - 2, G + 5, G - 1, G + 4, G - 2, G + 3, G - 2))
    runs = "".join('<path d="M%.1f,%.1f q-3.4,%.1f 0,%.1f q3.4,-%.1f 0,-%.1f Z" fill="#060505"/>'
                   '<path d="M%.1f,%.1f l0,%.1f" stroke="#c8d0dc" stroke-width="0.9" opacity="0.6"/>' % (
                       x, y, h * 0.6, h, h * 0.4, h, x - 1, y + 2, h * 0.7) for x, y, h in ((70, 112, 44), (86, 106, 54), (108, 104, 46), (124, 118, 44), (98, 130, 34)))
    skin_patches = "".join('<path d="M%.1f,%.1f q6,-4 11,1 q-1,7 -8,7 q-5,-2 -3,-8 Z" fill="#2e2622" opacity="0.85"/>' % (x, y)
                           for x, y in ((64, 132), (120, 140), (100, 120)))
    body_lit(s, body, "#100d0c", grit(0, 0.3) + blotches(rng, 8, 60, 136, 104, 176, "#221a16", 5, 9, 0.55) + skin_patches + runs
             + '<path d="M66,118 Q60,150 68,176" stroke="#e8eef8" stroke-width="3" fill="none" opacity="0.18"/>'
             + '<path d="M72,124 Q70,140 72,158" stroke="#ffffff" stroke-width="1" fill="none" opacity="0.55"/>')
    # hands: wrinkled, knuckled, dripping
    for x, sx in ((62, -1), (130, 1)):
        s.add('<path d="M%.1f,147 a8.5,8 0 1,0 17,0 a8.5,8 0 1,0 -17,0" fill="#3a322e" stroke="%s" stroke-width="2.6"/>' % (x - 8.5, INK))
        s.add('<path d="M%.1f,146 q4,-2 8,0" stroke="#1e1814" stroke-width="1" fill="none"/>' % (x - 4))
        for k in range(4):
            fx = x - 6 + k * 4
            s.add('<path d="M%.1f,152 q%.1f,9 %.1f,17" stroke="%s" stroke-width="4.4" fill="none" stroke-linecap="round"/>'
                  '<path d="M%.1f,152 q%.1f,9 %.1f,17" stroke="#4a403a" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
                  % (fx, sx * 1.4, sx * 2 + k - 1.5, INK, fx, sx * 1.4, sx * 2 + k - 1.5))
            s.circle(fx + sx * 0.8, 160, 0.9, "#1e1814", sw=0)
        s.add('<path d="M%.1f,169 q-1.6,4 0,6 q1.6,-2 0,-6 Z" fill="#060505"/>' % x)
    # head: sagging, wrinkled, mottled, bald with a few strands, sunken eyes leaking black
    cx, cy, r = 98, 86, 32
    extra = (grit(0, 0.3) + blotches(rng, 8, cx - 26, cx + 26, cy - 26, cy + 26, "#1e1714", 3, 6, 0.65)
             + specks(rng, 30, cx - 28, cx + 28, cy - 28, cy + 28, ["#241c18", "#5a5048"], 0.5, 1.2, 0.7)
             + "".join('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#1e1814" stroke-width="1" fill="none" opacity="0.8"/>'
                       % (cx - 16, cy - 18 + k * 4, cx, cy - 21 + k * 4, cx + 16, cy - 18 + k * 4) for k in range(3))   # forehead
             + '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#1e1814" stroke-width="1.2" fill="none"/>'
             % (cx - 22, cy + 6, cx - 18, cy + 16, cx - 12, cy + 22, cx + 22, cy + 6, cx + 18, cy + 16, cx + 12, cy + 22)
             + '<path d="M%.1f,%.1f q4,14 -1,28 M%.1f,%.1f q-2,16 2,28" stroke="#060505" stroke-width="3.2" fill="none"/>' % (cx - 11, cy + 4, cx + 11, cy + 4)
             + '<path d="M%.1f,%.1f q-6,-10 -2,-20 M%.1f,%.1f q8,-8 6,-20" stroke="#3a322c" stroke-width="0.8" fill="none"/>' % (cx - 20, cy - 20, cx + 14, cy - 22))
    head_ball(s, cx, cy, r, "#3c3430", extra)
    for x in (cx - 11, cx + 11):
        s.add('<ellipse cx="%.1f" cy="%.1f" rx="7" ry="6" fill="#0e0a08"/>' % (x, cy - 1))
        s.add('<ellipse cx="%.1f" cy="%.1f" rx="7" ry="6" fill="none" stroke="#2a221e" stroke-width="1"/>' % (x, cy - 2))
        s.circle(x, cy - 1, 2.6, "#a8a088", sw=0)
        s.circle(x, cy - 1, 1, "#3a2a20", sw=0)
    s.add('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" fill="#060505" stroke="#2a2420" stroke-width="1"/>'
          % (cx - 15, cy + 12, cx, cy + 23, cx + 15, cy + 11, cx, cy + 16, cx - 15, cy + 12))
    for x in range(-9, 11, 4):
        s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#8a7c5c" stroke-width="1.1"/>' % (cx + x, cy + 14, cx + x + 0.4, cy + 17))
    s.add('<path d="M%.1f,%.1f q1,5 -1,8" stroke="#060505" stroke-width="2" fill="none"/>' % (cx + 4, cy + 19))
    return s


def scp096_v4():
    # Emaciated and too tall: grey-white skin stretched over bone, clavicles, sternum and ribs,
    # sinewy arms with knobbly joints, long fingers with knuckles and dirty nails.
    s = new_s()
    s.defs.append(MAT4)
    floor_shadow(s, 28, op=0.3)
    s.add('<g transform="translate(96,%.1f) scale(0.84,1.2) translate(-96,-%.1f)">' % (G, G))
    skin, bone, sh = "#e4ded2", "#a99d8e", "#8a7e70"
    body = "M74,%.1f Q70,140 76,104 Q84,86 96,86 Q108,86 116,104 Q122,140 118,%.1f Q96,%.1f 74,%.1f Z" % (G - 1, G - 1, G + 4, G - 1)
    ribs = "".join('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="%s" stroke-width="2.6" fill="none" opacity="0.8"/>'
                   '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#fff" stroke-width="1.2" fill="none" opacity="0.55"/>'
                   % (94 - w, y, 94 - w * 0.5, y - 4, 94, y + 2, bone, 94 - w, y - 2.4, 94 - w * 0.5, y - 6.4, 94, y - 0.4)
                   + '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="%s" stroke-width="2.6" fill="none" opacity="0.8"/>' % (98 + w, y, 98 + w * 0.5, y - 4, 98, y + 2, bone)
                   for y, w in ((110, 15), (119, 16), (128, 16), (137, 14)))
    detail = (grit(0, 0.18) + ribs
              + '<path d="M80,96 Q88,100 95,98 M112,96 Q104,100 97,98" stroke="%s" stroke-width="3" fill="none"/>' % bone      # clavicles
              + '<path d="M96,100 L96,140" stroke="%s" stroke-width="2.4" opacity="0.6"/>' % bone                               # sternum
              + '<path d="M84,146 Q96,154 108,146" stroke="%s" stroke-width="2" fill="none" opacity="0.6"/>' % bone            # belly
              + '<path d="M80,150 Q78,166 82,178 M112,150 Q114,166 110,178" stroke="%s" stroke-width="2" fill="none" opacity="0.5"/>' % bone
              + '<ellipse cx="90" cy="120" rx="10" ry="14" fill="url(#aVein)"/>'
              + '<path d="M90,112 q-3,6 0,12 q2,4 0,8" stroke="#8a9ab8" stroke-width="0.8" fill="none" opacity="0.6"/>')
    body_lit(s, body, skin, detail)
    cx, cy, r = 96, 60, 27
    head_ball(s, cx, cy, r, skin, grit(0, 0.15) + '<path d="M%.1f,%.1f q-4,-8 0,-16" stroke="#8a9ab8" stroke-width="0.8" fill="none" opacity="0.5"/>' % (cx + 18, cy - 4))
    s.add('<ellipse cx="%.1f" cy="%.1f" rx="5.4" ry="3.6" fill="#1e0c0c"/><ellipse cx="%.1f" cy="%.1f" rx="3.4" ry="1.6" fill="#4a1a1a"/>' % (cx, cy + 19, cx, cy + 20))
    for sx in (-1, 1):
        arm = "M%.1f,96 Q%.1f,138 %.1f,150 Q%.1f,128 %.1f,%.1f" % (96 + sx * 16, 96 + sx * 34, 96 + sx * 30, 96 + sx * 24, 96 + sx * 12, cy + 12)
        s.add('<path d="%s" stroke="%s" stroke-width="11" fill="none" stroke-linecap="round" stroke-linejoin="round"/>' % (arm, INK))
        s.add('<path d="%s" stroke="%s" stroke-width="6.8" fill="none" stroke-linecap="round" stroke-linejoin="round"/>' % (arm, skin))
        s.add('<path d="%s" stroke="%s" stroke-width="2.4" fill="none" opacity="0.45" transform="translate(%.1f,1.2)"/>' % (arm, sh, sx * 1.8))   # shadow side
        s.add('<path d="%s" stroke="#ffffff" stroke-width="1.2" fill="none" opacity="0.6" transform="translate(%.1f,-0.6)"/>' % (arm, -sx * 1.6))  # lit edge
        s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="%s" stroke-width="0.9" opacity="0.7"/>' % (96 + sx * 22, 108, 96 + sx * 28, 136, bone))  # tendon
        s.circle(96 + sx * 30, 149, 5, skin, sw=2.4)
        s.add('<circle cx="%.1f" cy="%.1f" r="5" fill="url(#gSphere)"/>' % (96 + sx * 30, 149))
        hx = cx + sx * 9
        palm = "M%.1f,%.1f a10,12 0 1,0 20,0 a10,12 0 1,0 -20,0" % (hx - 10, cy + 2)
        s.add('<path d="%s" fill="%s" stroke="%s" stroke-width="2.6" transform="rotate(%d %.1f %.1f)"/>' % (palm, skin, INK, sx * 10, hx, cy + 2))
        s.add('<path d="%s" fill="url(#gSphere)" transform="rotate(%d %.1f %.1f)"/>' % (palm, sx * 10, hx, cy + 2))
        s.add('<path d="M%.1f,%.1f q%.1f,4 %.1f,10" stroke="%s" stroke-width="1" fill="none" opacity="0.7"/>' % (hx - sx * 4, cy + 4, sx * 3, sx * 4, bone))
        for k in range(4):
            x0, x1 = hx + sx * (k * 3.4 - 5), hx + sx * (k * 3.4 - 6)
            y1 = cy - 25 + k
            s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="%s" stroke-width="4.8" stroke-linecap="round"/>'
                  '<path d="M%.1f,%.1f L%.1f,%.1f" stroke="%s" stroke-width="2.6" stroke-linecap="round"/>'
                  % (x0, cy - 8, x1, y1, INK, x0, cy - 8, x1, y1, skin))
            s.circle(x0 + (x1 - x0) * 0.5, (cy - 8 + y1) / 2, 1.3, bone, sw=0)        # knuckle
            s.add('<path d="M%.1f,%.1f l0,2" stroke="#7a6a58" stroke-width="2" stroke-linecap="round"/>' % (x1, y1))   # nail
    s.add('</g>')
    return s


def scp049_v4():
    # A robed physician: heavy wool robe with real folds and a stitched hem, a leather belt and
    # buckle, leather gloves, a worn doctor's bag; under a deep hood a pale leather beak mask
    # with stitched seams, a head strap and brass-rimmed glass eyes.
    s = new_s()
    s.defs.append(MAT4)
    floor_shadow(s, 50, op=0.3)
    robe = "#2a262d"
    body = "M50,%.1f Q52,140 70,110 Q82,98 96,98 Q110,98 122,110 Q140,140 142,%.1f Q96,%.1f 50,%.1f Z" % (G - 1, G - 1, G + 5, G - 1)
    folds = (fold(74, 110, 66, 146, 62, 184, w=7) + fold(84, 112, 80, 150, 78, 184, w=4, o=0.4) + fold(96, 112, 96, 150, 95, 184, w=6)
             + fold(110, 112, 114, 150, 116, 184, w=4, o=0.4) + fold(120, 110, 128, 146, 132, 184, w=7)
             + '<path d="M52,%.1f Q96,%.1f 140,%.1f" stroke="#55505a" stroke-width="1" stroke-dasharray="2 2" fill="none" opacity="0.8"/>' % (G - 5, G + 1, G - 5))
    body_lit(s, body, robe, grit(0, 0.2) + folds)
    # belt with keeper and buckle
    s.add('<path d="M62,138 Q96,143 130,138 L131,145 Q96,150 61,145 Z" fill="#4e3422" stroke="%s" stroke-width="1.4"/>' % INK)
    s.add('<path d="M63,139.5 Q96,144.5 129,139.5" stroke="#8a6a4a" stroke-width="0.7" fill="none" opacity="0.8"/>')
    s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="1.2"/>' % (rr(90, 137, 102, 147.5, 1.6), INK))
    s.add('<path d="%s" fill="#4e3422"/><path d="M96,138.5 L96,146" stroke="#c8a050" stroke-width="1.2"/>' % rr(92.5, 139.5, 99.5, 145, 0.6))
    # bag: worn leather, flap, stitching, brass clasp and feet
    s.add('<path d="M124,152 Q134,136 144,152" stroke="%s" stroke-width="4.4" fill="none"/><path d="M124,152 Q134,136 144,152" stroke="#6e4628" stroke-width="2.4" fill="none"/>' % INK)
    bag = rr(116, 152, 152, 176, 4)
    s.add('<path d="%s" fill="#6e4628"/>' % bag)
    bc = s.clip(bag)
    s.add('<g clip-path="url(#%s)">%s<path d="%s" fill="url(#gItem)"/>'
          '<path d="M116,152 L152,152 L150,164 Q134,167 118,164 Z" fill="#7a5030"/>'
          '<path d="M118,163 Q134,166 150,163" stroke="#3a2414" stroke-width="1.2" fill="none"/>'
          '<path d="M119,160.5 Q134,163.5 149,160.5 M118,155 L150,155" stroke="#d0a878" stroke-width="0.6" stroke-dasharray="1.4 1.4" fill="none"/>'
          '<ellipse cx="124" cy="170" rx="5" ry="2" fill="#4a2e18" opacity="0.7"/></g>' % (bc, grit(0, 0.25), bag))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="2"/>' % (bag, INK))
    s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="0.9"/>' % (rr(131, 161, 137, 168, 1.2), INK))
    for x in (120, 148):
        s.add('<circle cx="%d" cy="176.5" r="1.6" fill="url(#aBrass)" stroke="%s" stroke-width="0.6"/>' % (x, INK))
    # leather glove holding the bag
    s.add('<path d="M117,150 a6.5,6.5 0 1,0 13,0 a6.5,6.5 0 1,0 -13,0" fill="#1a181a" stroke="%s" stroke-width="2.2"/>' % INK)
    s.add('<path d="M119,148 q4,-3 8,0" stroke="#5a5660" stroke-width="0.9" fill="none"/>')
    # deep hood with a seam and a heavy edge
    cx, cy, r = 96, 70, 36
    hood = "M%.1f,%.1f a%.1f,%.1f 0 1,0 %.1f,0 a%.1f,%.1f 0 1,0 %.1f,0" % (cx - r, cy, r, r + 2, 2 * r, r, r + 2, -2 * r)
    s.add('<path d="%s" fill="%s"/>' % (hood, robe))
    hc = s.clip(hood)
    s.add('<g clip-path="url(#%s)">%s<ellipse cx="%.1f" cy="%.1f" rx="25" ry="28" fill="#08070a"/>'
          '<ellipse cx="%.1f" cy="%.1f" rx="25" ry="28" fill="none" stroke="#4a4550" stroke-width="2.4" opacity="0.8"/>'
          '<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#4a4550" stroke-width="1" stroke-dasharray="2 2"/>'
          '<path d="%s" fill="url(#gSphere)"/></g>' % (hc, grit(0, 0.2), cx, cy + 4, cx, cy + 4, cx, cy - r - 2, cx, cy - 24, hood))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f"/>' % (hood, INK, OL))
    # beak mask: pale leather, stitched seam down the middle, strap, glass eyes in brass rims
    mk = "M%.1f,%.1f a19,21 0 1,0 38,0 a19,21 0 1,0 -38,0" % (cx - 19, cy + 2)
    s.add('<path d="%s" fill="#dcd0b8"/>' % mk)
    mc = s.clip(mk)
    s.add('<g clip-path="url(#%s)">%s<path d="%s" fill="url(#gSphere)"/>'
          '<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#8a7e66" stroke-width="1" stroke-dasharray="1.6 1.6"/>'
          '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#4a3e2c" stroke-width="2.6" fill="none"/></g>'
          % (mc, grit(0, 0.18), mk, cx, cy - 19, cx, cy + 6, cx - 19, cy - 11, cx, cy - 15, cx + 19, cy - 11))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="2.4"/>' % (mk, INK))
    for x in (cx - 8.5, cx + 8.5):
        s.add('<circle cx="%.1f" cy="%.1f" r="6.6" fill="url(#aBrass)" stroke="%s" stroke-width="1.2"/>' % (x, cy - 2, INK))
        s.add('<circle cx="%.1f" cy="%.1f" r="4.8" fill="#0e0e12"/><circle cx="%.1f" cy="%.1f" r="4.8" fill="url(#aGlass)"/>' % (x, cy - 2, x, cy - 2))
        s.circle(x - 1.8, cy - 3.9, 1.3, "#ffffff", sw=0, op=0.9)
        s.circle(x + 1.8, cy - 0.3, 0.6, "#ffffff", sw=0, op=0.6)
    beak = "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
        cx - 6.4, cy + 7, cx, cy + 4, cx + 6.4, cy + 7, cx + 1.6, cy + 41, cx, cy + 44, cx - 1.6, cy + 41)
    s.add('<path d="%s" fill="#d4c8ac"/>' % beak)
    bk = s.clip(beak)
    s.add('<g clip-path="url(#%s)"><rect x="%.1f" y="0" width="20" height="192" fill="#1b1432" opacity="0.28"/>'
          '<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#8a7e66" stroke-width="0.9" stroke-dasharray="1.6 1.6"/>'
          '<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#ffffff" stroke-width="1" opacity="0.6"/></g>'
          % (bk, cx + 1, cx, cy + 8, cx, cy + 40, cx - 3.4, cy + 9, cx - 0.8, cy + 38))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="2.2"/>' % (beak, INK))
    for y in (cy + 16, cy + 24):
        s.circle(cx - 3.6, y, 0.8, "#5a4e3a", sw=0)
        s.circle(cx + 3.6, y, 0.8, "#5a4e3a", sw=0)
    return s

def scp173_v5():
    # A cast-concrete statue: a stiff standing figure with its arms carved against its sides,
    # squared shoulders, a sculpted egg-shaped head with brow, nose and chin, standing on a
    # chipped square plinth. Rough cast surface, crude spray-painted eyes, rust stains, dust.
    s = new_s()
    s.defs.append(MAT4)
    rng = random.Random(1733)
    stone = "#aba69b"
    floor_shadow(s, 44, op=0.32)
    # plinth: front face + lit top, chipped corner
    top = "M58,166 L134,166 L128,160 L64,160 Z"
    front = "M58,166 L134,166 L134,%.1f L58,%.1f Z" % (G, G)
    s.add('<g filter="url(#aRough)">')
    body_lit(s, front, "#8e897f", grit(0, 0.35) + specks(rng, 30, 58, 134, 166, G, ["#6e6a62", "#c4beb2"], 0.6, 1.6, 0.7)
             + '<path d="M58,169 L134,169" stroke="#000" stroke-width="1.2" opacity="0.3"/>')
    s.add('<path d="%s" fill="#c2bdb2" stroke="%s" stroke-width="%.1f" stroke-linejoin="round"/>' % (top, INK, OL * 0.8))
    s.add('</g>')
    s.add('<path d="M126,166 L134,166 L134,173 Z" fill="#6e6a62" stroke="%s" stroke-width="1.2"/>' % INK)
    s.add('<path d="M70,178 Q71,172 74,170" stroke="#5a4628" stroke-width="2" fill="none" opacity="0.5"/>')
    # figure: legs block, torso tapering to squared shoulders, arms carved at the sides
    fig = ("M76,161 L74,140 L70,112 Q71,100 82,98 L110,98 Q121,100 122,112 L118,140 L116,161 Z")
    arms = ("M70,108 Q64,128 66,150 Q68,156 74,154 L76,140 L75,112 Z",
            "M122,108 Q128,128 126,150 Q124,156 118,154 L116,140 L117,112 Z")
    detail = (grit(0, 0.35) + specks(rng, 60, 66, 126, 96, 162, ["#8a867c", "#cfcabe", "#77736a"], 0.7, 2, 0.7)
              + blotches(rng, 4, 70, 120, 135, 160, "#6a655a", 6, 10, 0.4)
              + '<path d="M96,140 L96,161" stroke="#000" stroke-width="2" opacity="0.35"/>'            # gap between legs
              + '<path d="M80,140 Q96,144 112,140" stroke="#000" stroke-width="1.3" fill="none" opacity="0.3"/>'   # hip line
              + '<path d="M84,108 Q96,114 108,108" stroke="#000" stroke-width="1.2" fill="none" opacity="0.25"/>'  # chest
              + '<path d="M88,100 L87,160" stroke="#fff" stroke-width="1" opacity="0.18"/>'             # cast seam
              + '<path d="M106,116 Q108,140 105,160" stroke="#7a4220" stroke-width="3" fill="none" opacity="0.45" filter="url(#fSoft2)"/>')
    s.add('<g filter="url(#aRough)">')
    body_lit(s, fig, stone, detail)
    for a in arms:
        body_lit(s, a, "#a39e93", grit(0, 0.3) + specks(rng, 14, 62, 130, 106, 156, ["#8a867c", "#cfcabe"], 0.6, 1.6, 0.7))
    s.add('</g>')
    for x in (66, 126):       # carved fingers
        for k in (-2.4, 0, 2.4):
            s.add('<path d="M%.1f,148 L%.1f,154" stroke="#000" stroke-width="0.9" opacity="0.4"/>' % (x + k + (2 if x < 96 else -2), x + k + (2 if x < 96 else -2)))
    crack(s, [(100, 104), (103, 118), (99, 130)], 1.4)
    crack(s, [(120, 120), (123, 132)], 1.1)
    # paint drip on the torso
    s.add('<path d="M80,104 Q82,124 79,150" stroke="#4e8a3a" stroke-width="7" fill="none" opacity="0.2" filter="url(#fSoft)"/>'
          '<path d="M80,104 Q82,124 79,150" stroke="#4e8a3a" stroke-width="2.4" fill="none" opacity="0.65" filter="url(#aRough)"/>')
    for x in (75, 117):
        s.add('<path d="M%d,110 Q%d,132 %d,152" stroke="#2e2a24" stroke-width="5" fill="none" opacity="0.3" filter="url(#fSoft)"/>' % (x, x, x))
    # neck and sculpted head
    s.add('<g filter="url(#aRough)"><path d="M88,99 L87,88 L105,88 L104,99 Z" fill="#9e998e" stroke="%s" stroke-width="%.1f"/></g>' % (INK, OL))
    hd = "M70,58 Q70,30 96,28 Q122,30 122,58 Q122,80 108,90 Q96,96 84,90 Q70,80 70,58 Z"
    s.add('<g filter="url(#aRough)"><path d="%s" fill="#b2ada2"/>' % hd)
    hc = s.clip(hd)
    s.add('<g clip-path="url(#%s)">%s%s<path d="%s" fill="url(#gSphere)"/>'
          '<path d="M74,50 Q96,42 118,50" stroke="#000" stroke-width="2.4" fill="none" opacity="0.22"/>'          # brow ridge
          '<path d="M96,54 L93,70 L99,71" stroke="#000" stroke-width="1.6" fill="none" opacity="0.3"/>'            # nose
          '<path d="M95,55 L92.5,69" stroke="#fff" stroke-width="1" opacity="0.35"/>'
          '<path d="M86,83 Q96,88 106,83" stroke="#000" stroke-width="1.4" fill="none" opacity="0.25"/>'          # chin
          '<path d="M122,56 A28,30 0 0 1 100,93" fill="none" stroke="#a9c2ff" stroke-width="5" opacity="0.3" filter="url(#fRim)"/></g>'
          % (hc, grit(0, 0.35), specks(rng, 30, 70, 122, 28, 94, ["#8a867c", "#cfcabe"], 0.6, 1.6, 0.7), hd))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linejoin="round"/></g>' % (hd, INK, OL))
    # crude painted face
    # spray-painted eyes: soft overspray halo, dense core, runs dripping down
    for hp, dx in (("M78,58 q6,-6 12,-2 q2,8 -6,10 q-7,-1 -6,-8 Z", 84), ("M102,56 q8,-4 12,2 q-2,8 -9,8 q-5,-3 -3,-10 Z", 108)):
        s.add('<path d="%s" fill="#121110" opacity="0.45" filter="url(#fSoft)" transform="translate(0,0.5)"/>' % hp)
        s.add('<path d="%s" fill="#161412" opacity="0.92" filter="url(#aRough)"/>' % hp)
        s.add('<path d="M%.1f,65 q-0.8,5 0.3,9" stroke="#161412" stroke-width="1.3" fill="none" opacity="0.7"/>' % dx)
    # sprayed red mouth smear, faded and broken up
    s.add('<path d="M86,78 Q96,82 106,77" stroke="#6e2618" stroke-width="5" fill="none" opacity="0.28" filter="url(#fSoft)"/>')
    s.add('<path d="M87,78 Q96,81.5 105,77" stroke="#7a2a1a" stroke-width="1.8" fill="none" opacity="0.55" filter="url(#aRough)"/>')
    s.add('<path d="M112,36 Q116,52 112,72" stroke="#4e8a3a" stroke-width="7" fill="none" opacity="0.22" filter="url(#fSoft)"/>'
          '<path d="M112,36 Q116,52 112,72" stroke="#4e8a3a" stroke-width="2.4" fill="none" opacity="0.7" filter="url(#aRough)"/>')
    # dirt in the recesses: under the brow, around the neck, along the arms
    s.add('<path d="M76,52 Q96,46 116,52" stroke="#3a362e" stroke-width="5" fill="none" opacity="0.25" filter="url(#fSoft)"/>')
    s.add('<path d="M86,96 Q96,100 106,96" stroke="#3a362e" stroke-width="6" fill="none" opacity="0.35" filter="url(#fSoft)"/>')
    crack(s, [(78, 36), (84, 44), (81, 50)], 1.2)
    return s


# ---------------------------------------------------------------- SCPs v6: humanoids on the staff rig
# The humanoid SCPs use exactly the personnel's build (bell body, big round head, outline, lighting)
# with their own skin, clothes and features, plus fine grain, stains and wet highlights for realism.
import gen_people_svg as _gp


def _with_rig(fn, body_sy=None, head_k=None, head_y=None):
    """Run person() with a temporarily changed body squash / head size (096 is taller)."""
    old = (_gp.BODY_SY, _gp.HEAD_K, _gp.HEAD_Y)
    try:
        if body_sy is not None:
            _gp.BODY_SY = body_sy
        if head_k is not None:
            _gp.HEAD_K = head_k
        if head_y is not None:
            _gp.HEAD_Y = head_y
        return fn()
    finally:
        _gp.BODY_SY, _gp.HEAD_K, _gp.HEAD_Y = old


def _clip_over(s, cid, inner):
    s.add('<g clip-path="url(#%s)">%s</g>' % (cid, inner))


def scp106_v6():
    # A rotting old man on the staff build: almost black, wet corroded skin with pale patches
    # coming through, glossy black runs, dripping hands, sunken pale eyes and a black grin,
    # standing in a deep puddle that eats into the floor.
    rng = random.Random(1066)
    skin = "#2c2522"

    def outfit(s, view, stage):
        if stage == "base":
            runs = "".join('<path d="M%.1f,%.1f q-3.6,%.1f 0,%.1f q3.6,-%.1f 0,-%.1f Z" fill="#040303"/>'
                           '<path d="M%.1f,%.1f l0,%.1f" stroke="#c8d0dc" stroke-width="2" opacity="0.18" filter="url(#fSoft2)"/>'
                           % (x, y, h * 0.6, h, h * 0.4, h, x - 1.2, y + 3, h * 0.7)
                           for x, y, h in ((72, 74, 60), (86, 90, 70), (106, 80, 64), (120, 100, 60), (97, 118, 50), (62, 120, 46)))
            patches = "".join('<path d="M%.1f,%.1f q7,-5 13,1 q-1,8 -9,8 q-6,-2 -4,-9 Z" fill="#2c2422" opacity="0.75" filter="url(#fSoft2)"/>'
                              '<path d="M%.1f,%.1f q7,-5 13,1" stroke="#4a403a" stroke-width="0.8" fill="none" opacity="0.6"/>'
                              % (x, y, x, y) for x, y in ((66, 140), (118, 150), (100, 104), (80, 120)))
            under = [grit(0, 0.4), blotches(rng, 10, 56, 136, 70, 182, "#120e0c", 6, 12, 0.6),
                     specks(rng, 50, 52, 140, 66, 182, ["#0a0808", "#4a403a"], 0.6, 1.6, 0.7), patches, runs,
                     '<path d="M68,82 Q60,130 66,176" stroke="#e8eef8" stroke-width="3" fill="none" opacity="0.2"/>',
                     '<path d="M74,90 Q70,120 72,150" stroke="#ffffff" stroke-width="3" fill="none" opacity="0.18" filter="url(#fSoft2)"/>']
            d, cid = body(s, view, "#110e0d", 1.0, None, under=under)
            outfit.d = d
            return d
        return outfit.d

    def kit(s, view):
        # wrinkled grey-black hands hanging at the sides, long fingers dripping
        for x, sx in ((57, -1), (135, 1)):
            s.add('<path d="M%.1f,150 a7.5,7 0 1,0 15,0 a7.5,7 0 1,0 -15,0" fill="#3a322e" stroke="%s" stroke-width="2.4"/>' % (x - 7.5, INK))
            s.add('<path d="M%.1f,149 q4,-2 8,0 M%.1f,152 q3,-1.5 6,0" stroke="#1a1412" stroke-width="0.9" fill="none"/>' % (x - 4, x - 3))
            for k in range(4):
                fx = x - 5 + k * 3.4
                tip = (fx + sx * 1.6 + k - 1.5, 170 + (1 if k in (1, 2) else 0))
                s.add('<path d="M%.1f,155 Q%.1f,162 %.1f,%.1f" stroke="%s" stroke-width="4" fill="none" stroke-linecap="round"/>'
                      '<path d="M%.1f,155 Q%.1f,162 %.1f,%.1f" stroke="#463c36" stroke-width="2.1" fill="none" stroke-linecap="round"/>'
                      % (fx, fx + sx, tip[0], tip[1], INK, fx, fx + sx, tip[0], tip[1]))
                s.circle(fx + sx * 0.6, 162, 0.8, "#1a1412", sw=0)
            s.add('<path d="M%.1f,171 q-1.8,4.5 0,7 q1.8,-2.5 0,-7 Z" fill="#040303"/>' % (x + sx))

    def face_fn(s, view, hcid):
        cx, cy, r = HEAD["s"]
        _clip_over(s, hcid, '<rect x="0" y="0" width="192" height="120" fill="%s"/>%s%s%s'
                   '<path d="M%.1f,%.1f q-3,-7 0,-14 M%.1f,%.1f q4,-6 2,-14" stroke="#120e0c" stroke-width="0.8" fill="none"/>'
                   % (skin, grit(0, 0.4), blotches(rng, 8, cx - 24, cx + 24, cy - 24, cy + 24, "#141010", 3, 6, 0.7),
                      specks(rng, 30, cx - 26, cx + 26, cy - 26, cy + 26, ["#0e0a0a", "#5a5048"], 0.4, 1.1, 0.7),
                      cx - 14, cy - 16, cx + 12, cy - 18)
                   + "".join('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#120e0c" stroke-width="0.9" fill="none" opacity="0.9"/>'
                             % (cx - 13, cy - 15 + k * 3.4, cx, cy - 17.5 + k * 3.4, cx + 13, cy - 15 + k * 3.4) for k in range(3))
                   + '<path d="M%.1f,%.1f q3,9 -1,18 M%.1f,%.1f q-2,10 2,18" stroke="#040303" stroke-width="2.6" fill="none"/>'
                   % (cx - 9.5, cy + 6, cx + 9.5, cy + 6)
                   + '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#ffffff" stroke-width="1.4" fill="none" opacity="0.25"/>'
                   % (cx - r + 6, cy - 4, cx - r + 8, cy - 16, cx - 10, cy - r + 4))
        for x in (cx - 9.5, cx + 9.5):
            s.add('<ellipse cx="%.1f" cy="%.1f" rx="5.6" ry="4.8" fill="#060404"/>' % (x, cy + 4))
            s.circle(x, cy + 4, 2.4, "#b4ac90", sw=0)
            s.circle(x, cy + 4, 0.9, "#2a1a12", sw=0)
        s.add('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" fill="#030202"/>'
              % (cx - 11, cy + 13, cx, cy + 21, cx + 11, cy + 12, cx, cy + 16, cx - 11, cy + 13))
        for x in range(-7, 9, 4):
            s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#7a6e54" stroke-width="0.9"/>' % (cx + x, cy + 14.4, cx + x + 0.3, cy + 16.6))

    sp = person("s", _lk(skin), outfit, face_fn=face_fn, kit=kit)
    pool = ("M24,%.1f Q36,%.1f 70,%.1f Q96,%.1f 130,%.1f Q166,%.1f 170,%.1f Q162,%.1f 122,%.1f Q90,%.1f 58,%.1f Q28,%.1f 24,%.1f Z"
            % (G, G - 11, G - 10, G - 13, G - 10, G - 9, G + 1, G + 12, G + 13, G + 15, G + 13, G + 10, G))
    sp.defs.append(MAT)
    sp.defs.append(MAT4)
    sp.defs.append('<clipPath id="pool106b"><path d="%s"/></clipPath>' % pool)
    sp.parts[0] = ('<ellipse cx="98" cy="%.1f" rx="82" ry="18" fill="#2a1c10" opacity="0.6" filter="url(#fSoft2)"/>%s'
                   '<path d="%s" fill="#050404" stroke="#14100e" stroke-width="2"/><g clip-path="url(#pool106b)">'
                   '<ellipse cx="60" cy="%.1f" rx="26" ry="3" fill="#8a909a" opacity="0.45"/>'
                   '<ellipse cx="54" cy="%.1f" rx="8" ry="1.3" fill="#ffffff" opacity="0.55"/>'
                   '<ellipse cx="138" cy="%.1f" rx="16" ry="2" fill="#8a909a" opacity="0.3"/>'
                   '<ellipse cx="98" cy="%.1f" rx="62" ry="10" fill="none" stroke="#221c18" stroke-width="1.2"/>'
                   '<circle cx="72" cy="%.1f" r="2.6" fill="none" stroke="#2e2824" stroke-width="0.8"/></g>'
                   % (G + 2, specks(rng, 40, 24, 172, G - 12, G + 16, ["#1e140c", "#4a3420"], 0.6, 1.6, 0.6),
                      pool, G - 6, G - 7, G + 6, G + 3, G + 7))
    return sp


def scp096_v6():
    # Pale, starved and too tall: the staff build stretched upward, a slightly smaller head,
    # skin with grain and bluish veins, collarbones, sternum and ribs, long bony hands over the face.
    skin = "#e2dccf"
    bone = "#a89c8c"

    def outfit(s, view, stage):
        if stage == "base":
            ribs = "".join('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="%s" stroke-width="3.6" fill="none" opacity="0.85" filter="url(#fSoft2)"/>'
                           '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#fff" stroke-width="2" fill="none" opacity="0.55" filter="url(#fSoft2)"/>'
                           '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="%s" stroke-width="3.6" fill="none" opacity="0.85" filter="url(#fSoft2)"/>'
                           % (94 - w, y, 94 - w * 0.5, y - 5, 94, y + 2, bone, 94 - w, y - 2.4, 94 - w * 0.5, y - 7.4, 94, y - 0.4,
                              98 + w, y, 98 + w * 0.5, y - 5, 98, y + 2, bone)
                           for y, w in ((96, 18), (108, 19), (120, 19), (132, 17)))
            under = [grit(0, 0.16),
                     '<ellipse cx="96" cy="112" rx="26" ry="30" fill="#8a7e70" opacity="0.18" filter="url(#fSoft)"/>', ribs,
                     '<path d="M70,76 Q84,82 94,80 M122,76 Q108,82 98,80" stroke="%s" stroke-width="5" fill="none" opacity="0.6" filter="url(#fSoft2)"/>' % bone
                     + '<path d="M70,73 Q84,79 94,77 M122,73 Q108,79 98,77" stroke="#fff" stroke-width="2" fill="none" opacity="0.45" filter="url(#fSoft2)"/>',
                     '<path d="M96,80 L96,132" stroke="%s" stroke-width="4" opacity="0.4" filter="url(#fSoft2)"/>' % bone,
                     '<path d="M82,146 Q96,156 110,146" stroke="%s" stroke-width="2" fill="none" opacity="0.6"/>' % bone,
                     '<path d="M78,150 Q76,168 80,184 M114,150 Q116,168 112,184" stroke="%s" stroke-width="2" fill="none" opacity="0.5"/>' % bone,
                     '<ellipse cx="88" cy="108" rx="10" ry="16" fill="url(#aVein)"/>',
                     '<path d="M88,98 q-3,7 0,14 q2,5 0,10 M108,140 q3,6 0,12" stroke="#8a9ab8" stroke-width="0.8" fill="none" opacity="0.6"/>',
                     '<path d="M100,150 Q102,170 98,184" stroke="#b8ae9e" stroke-width="5" fill="none" opacity="0.4" filter="url(#fSoft2)"/>']
            d, cid = body(s, view, skin, 0.8, None, under=under)
            outfit.d = d
            return d
        return outfit.d

    def face_fn(s, view, hcid):
        cx, cy, r = HEAD["s"]
        _clip_over(s, hcid, grit(0, 0.14) + '<path d="M%.1f,%.1f q-4,-8 0,-16" stroke="#8a9ab8" stroke-width="0.8" fill="none" opacity="0.5"/>'
                   % (cx + 19, cy - 2))
        s.add('<ellipse cx="%.1f" cy="%.1f" rx="5" ry="3.4" fill="#1e0c0c"/><ellipse cx="%.1f" cy="%.1f" rx="3" ry="1.4" fill="#4a1a1a"/>'
              % (cx, cy + 19, cx, cy + 20))

    def hat(s, view):
        cx, cy, r = HEAD["s"]
        for sx in (-1, 1):
            hx = cx + sx * 8
            arm = "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx + sx * (r + 4), cy + r + 10, cx + sx * (r - 2), cy + 16, hx, cy + 8)
            s.add('<path d="%s" stroke="%s" stroke-width="9" fill="none" stroke-linecap="round"/>'
                  '<path d="%s" stroke="%s" stroke-width="5.4" fill="none" stroke-linecap="round"/>'
                  '<path d="%s" stroke="%s" stroke-width="1.6" fill="none" opacity="0.5" transform="translate(%.1f,1)"/>'
                  % (arm, INK, arm, skin, arm, bone, sx * 1.4))
            palm = "M%.1f,%.1f a9,11 0 1,0 18,0 a9,11 0 1,0 -18,0" % (hx - 9, cy + 2)
            s.add('<path d="%s" fill="%s" stroke="%s" stroke-width="2.4" transform="rotate(%d %.1f %.1f)"/>' % (palm, skin, INK, sx * 10, hx, cy + 2))
            s.add('<path d="%s" fill="url(#gSphere)" transform="rotate(%d %.1f %.1f)"/>' % (palm, sx * 10, hx, cy + 2))
            s.add('<path d="M%.1f,%.1f q%.1f,4 %.1f,9" stroke="%s" stroke-width="0.9" fill="none" opacity="0.7"/>' % (hx - sx * 3, cy + 4, sx * 2.4, sx * 3.4, bone))
            for k in range(4):
                x0, x1 = hx + sx * (k * 3 - 4.5), hx + sx * (k * 3 - 5.5)
                y1 = cy - 21 + k
                s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="%s" stroke-width="4.2" stroke-linecap="round"/>'
                      '<path d="M%.1f,%.1f L%.1f,%.1f" stroke="%s" stroke-width="2.2" stroke-linecap="round"/>'
                      % (x0, cy - 7, x1, y1, INK, x0, cy - 7, x1, y1, skin))
                s.circle(x1 + (x0 - x1) * 0.45, cy - 13 + k * 0.5, 0.9, bone, sw=0)
                s.add('<path d="M%.1f,%.1f l0,1.6" stroke="#8a7a66" stroke-width="1.6" stroke-linecap="round"/>' % (x1, y1 + 0.4))

    sp = _with_rig(lambda: person("s", _lk(skin), outfit, face_fn=face_fn, hat=hat, bulk=0.8),
                   body_sy=0.98, head_k=1.22, head_y=46.0)
    sp.defs.append(MAT)
    sp.defs.append(MAT4)
    return sp


def scp049_v6():
    # The robed physician on the staff build: heavy wool robe with folds and a stitched hem,
    # leather belt, worn doctor's bag; a deep hood and a stitched pale-leather beak mask
    # with brass-rimmed glass eyes.
    rng = random.Random(496)
    robe = "#26222a"

    def outfit(s, view, stage):
        if stage == "base":
            folds = (fold(72, 74, 64, 130, 60, 186, w=7) + fold(84, 76, 80, 130, 78, 186, w=4, o=0.4) + fold(96, 78, 96, 130, 95, 186, w=6)
                     + fold(110, 76, 114, 130, 116, 186, w=4, o=0.4) + fold(122, 74, 130, 130, 134, 186, w=7))
            under = [grit(0, 0.25), specks(rng, 40, 50, 142, 66, 184, ["#3a3540", "#141216"], 0.5, 1.2, 0.6), folds,
                     blotches(rng, 4, 54, 138, 160, 184, "#4a4036", 6, 10, 0.35),     # dust and mud along the hem
                     '<path d="M44,%.1f Q96,%.1f 148,%.1f" stroke="#55505a" stroke-width="1.2" stroke-dasharray="2.4 2.4" fill="none" opacity="0.9"/>'
                     % (G - 9, G - 3, G - 9)]
            d, cid = body(s, view, robe, 1.06, None, under=under)
            outfit.d = d
            return d
        return outfit.d

    def kit(s, view):
        y0 = 138
        hw = hw_final("s", y0, 1.06)
        s.add('<path d="M%.1f,%.1f Q96,%.1f %.1f,%.1f L%.1f,%.1f Q96,%.1f %.1f,%.1f Z" fill="#4e3422" stroke="%s" stroke-width="1.3"/>'
              % (96 - hw + 1, y0, y0 + 3, 96 + hw - 1, y0, 96 + hw - 1, y0 + 6, y0 + 9, 96 - hw + 1, y0 + 6, INK))
        s.add('<path d="M%.1f,%.1f Q96,%.1f %.1f,%.1f" stroke="#8a6a4a" stroke-width="0.7" fill="none" stroke-dasharray="1.4 1.4"/>'
              % (96 - hw + 3, y0 + 1.6, y0 + 4.6, 96 + hw - 3, y0 + 1.6))
        s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="1.1"/>' % (rr(90, y0 - 0.5, 102, y0 + 9, 1.6), INK))
        s.add('<path d="%s" fill="#4e3422"/><path d="M96,%.1f L96,%.1f" stroke="#c8a050" stroke-width="1.1"/>' % (rr(92.5, y0 + 1.5, 99.5, y0 + 7, 0.6), y0 + 1.5, y0 + 7))
        # bag
        s.add('<path d="M124,152 Q134,137 144,152" stroke="%s" stroke-width="4.4" fill="none"/><path d="M124,152 Q134,137 144,152" stroke="#6e4628" stroke-width="2.4" fill="none"/>' % INK)
        bag = rr(116, 152, 152, 176, 4)
        s.add('<path d="%s" fill="#6e4628"/>' % bag)
        bc = s.clip(bag)
        s.add('<g clip-path="url(#%s)">%s<path d="%s" fill="url(#gItem)"/>'
              '<path d="M116,152 L152,152 L150,164 Q134,167 118,164 Z" fill="#7a5030"/>'
              '<path d="M118,163 Q134,166 150,163" stroke="#3a2414" stroke-width="1.2" fill="none"/>'
              '<path d="M119,160.5 Q134,163.5 149,160.5 M118,155 L150,155" stroke="#d0a878" stroke-width="0.6" stroke-dasharray="1.4 1.4" fill="none"/>'
              '<ellipse cx="124" cy="170" rx="5" ry="2" fill="#4a2e18" opacity="0.7"/><ellipse cx="144" cy="158" rx="3" ry="1.5" fill="#9a6a40" opacity="0.5"/></g>'
              % (bc, grit(0, 0.3), bag))
        s.add('<path d="%s" fill="none" stroke="%s" stroke-width="2"/>' % (bag, INK))
        s.add('<path d="%s" fill="url(#aBrass)" stroke="%s" stroke-width="0.9"/>' % (rr(131, 161, 137, 168, 1.2), INK))
        for x in (120, 148):
            s.add('<circle cx="%d" cy="176.5" r="1.6" fill="url(#aBrass)" stroke="%s" stroke-width="0.6"/>' % (x, INK))
        s.add('<path d="M117,150 a6.5,6.5 0 1,0 13,0 a6.5,6.5 0 1,0 -13,0" fill="#1a181a" stroke="%s" stroke-width="2.2"/>' % INK)
        s.add('<path d="M119,148 q4,-3 8,0" stroke="#5a5660" stroke-width="0.9" fill="none"/>')

    def face_fn(s, view, hcid):
        cx, cy, r = HEAD["s"]
        _clip_over(s, hcid, '<rect x="0" y="0" width="192" height="120" fill="#09080a"/>')
        mk = "M%.1f,%.1f a%.1f,%.1f 0 1,0 %.1f,0 a%.1f,%.1f 0 1,0 %.1f,0" % (cx - 17, cy + 2, 17, 19, 34, 17, 19, -34)
        s.add('<path d="%s" fill="#dcd0b8"/>' % mk)
        mc = s.clip(mk)
        s.add('<g clip-path="url(#%s)">%s%s<path d="%s" fill="url(#gSphere)"/>'
              '<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#8a7e66" stroke-width="0.9" stroke-dasharray="1.4 1.4"/>'
              '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#4a3e2c" stroke-width="2.4" fill="none"/>'
              '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#a89878" stroke-width="0.8" fill="none" stroke-dasharray="1.2 1.2"/></g>'
              % (mc, grit(0, 0.2), blotches(rng, 3, cx - 14, cx + 14, cy - 10, cy + 18, "#b8a888", 3, 6, 0.4), mk,
                 cx, cy - 17, cx, cy + 6, cx - 17, cy - 10, cx, cy - 14, cx + 17, cy - 10, cx - 15, cy + 10, cx, cy + 14, cx + 15, cy + 10))
        s.add('<path d="%s" fill="none" stroke="%s" stroke-width="2.2"/>' % (mk, INK))
        for x in (cx - 7.5, cx + 7.5):
            s.add('<circle cx="%.1f" cy="%.1f" r="5.8" fill="url(#aBrass)" stroke="%s" stroke-width="1.1"/>' % (x, cy - 2, INK))
            s.add('<circle cx="%.1f" cy="%.1f" r="4.2" fill="#0e0e12"/><circle cx="%.1f" cy="%.1f" r="4.2" fill="url(#aGlass)"/>' % (x, cy - 2, x, cy - 2))
            s.circle(x - 1.6, cy - 3.7, 1.1, "#ffffff", sw=0, op=0.9)
            s.circle(x + 1.6, cy - 0.6, 0.5, "#ffffff", sw=0, op=0.6)

    def hat(s, view):
        cx, cy, r = HEAD["s"]
        hood = ("M%.1f,%.1f a%.1f,%.1f 0 1,0 %.1f,0 a%.1f,%.1f 0 1,0 %.1f,0 Z M%.1f,%.1f a%.1f,%.1f 0 1,1 %.1f,0 a%.1f,%.1f 0 1,1 %.1f,0 Z"
                % (cx - r - 5, cy + 2, r + 5, r + 6, 2 * r + 10, r + 5, r + 6, -2 * r - 10,
                   cx - 19, cy + 3, 19, 22, 38, 19, 22, -38))
        s.add('<path d="%s" fill="%s" fill-rule="evenodd"/>' % (hood, robe))
        hc = s.clip(hood)
        s.add('<g clip-path="url(#%s)">%s<path d="%s" fill="url(#aBall)" fill-rule="evenodd"/>'
              '<ellipse cx="%.1f" cy="%.1f" rx="20" ry="23" fill="none" stroke="#4a4550" stroke-width="2" opacity="0.8"/>'
              '<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#4a4550" stroke-width="0.9" stroke-dasharray="2 2"/></g>'
              % (hc, grit(0, 0.2), hood, cx, cy + 3, cx, cy - r - 4, cx, cy - 19))
        s.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" fill-rule="evenodd"/>' % (hood, INK, OL - 0.6))
        beak = "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
            cx - 5.5, cy + 6, cx, cy + 3.5, cx + 5.5, cy + 6, cx + 1.4, cy + 34, cx, cy + 37, cx - 1.4, cy + 34)
        s.add('<path d="%s" fill="#d4c8ac"/>' % beak)
        bk = s.clip(beak)
        s.add('<g clip-path="url(#%s)"><rect x="%.1f" y="0" width="20" height="192" fill="#1b1432" opacity="0.28"/>'
              '<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#8a7e66" stroke-width="0.8" stroke-dasharray="1.4 1.4"/>'
              '<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#ffffff" stroke-width="0.9" opacity="0.6"/></g>'
              % (bk, cx + 1, cx, cy + 7, cx, cy + 33, cx - 2.8, cy + 8, cx - 0.7, cy + 31))
        s.add('<path d="%s" fill="none" stroke="%s" stroke-width="2"/>' % (beak, INK))

    sp = person("s", _lk("#dcd0b8"), outfit, face_fn=face_fn, hat=hat, kit=kit, bulk=1.06)
    sp.defs.append(MAT)
    sp.defs.append(MAT4)
    return sp


ITEMS = {"173": scp173_v5, "106": scp106_v6, "096": scp096_v6, "049": scp049_v6, "131": scp131, "999": scp999, "500": scp500,
         "529": scp529, "unknown": unknown, "914": scp914}


# Realism pass for anomaly sprites: thinner outlines than the staff (less cartoony), keep the
# fine stitching/seam details the CLEAN people style strips, then a raster pass that adds
# film grain, local contrast and slightly muted colour.
OUTLINE_K = 0.66


def _thin_outlines(svg):
    import re

    def fix(m):
        tag = m.group(0)
        if 'stroke="%s"' % INK not in tag:
            return tag
        return re.sub(r'stroke-width="([0-9.]+)"',
                      lambda w: 'stroke-width="%.2f"' % (float(w.group(1)) * (OUTLINE_K if float(w.group(1)) >= 1.8 else 1.0)), tag)
    return re.sub(r"<[^<>]*>", fix, svg)


def _realism(path):
    import numpy as np
    from PIL import Image, ImageFilter, ImageEnhance
    im = Image.open(path).convert("RGBA")
    a = np.asarray(im).astype(np.float32)
    rgb, alpha = a[..., :3], a[..., 3:4]
    rng = np.random.default_rng(914)
    h, w = alpha.shape[:2]
    # two scales of grain: fine pores/dust and a soft blotchy variation
    fine = rng.normal(0, 1, (h, w)).astype(np.float32)
    coarse = np.asarray(Image.fromarray(((rng.normal(0, 1, (h // 6 + 1, w // 6 + 1)) * 40 + 128).clip(0, 255)).astype(np.uint8))
                        .resize((w, h), Image.BICUBIC)).astype(np.float32) / 40.0 - 3.2
    lum = rgb.mean(axis=2, keepdims=True) / 255.0
    amp = (0.35 + 0.65 * (1 - np.abs(lum - 0.5) * 2))          # more grain in the mid-tones
    rgb = rgb * (1 + (fine[..., None] * 0.026 + coarse[..., None] * 0.03) * amp)
    out = Image.fromarray(np.concatenate([rgb.clip(0, 255), alpha], axis=2).astype(np.uint8), "RGBA")
    col = out.convert("RGB")
    col = col.filter(ImageFilter.UnsharpMask(radius=1.6, percent=70, threshold=1))
    col = ImageEnhance.Color(col).enhance(0.86)
    col = ImageEnhance.Contrast(col).enhance(1.07)
    col.putalpha(out.getchannel("A"))
    col.save(path)


def render(s, path, size):
    s.parts = [p_.replace("stroke-dasharray", "stroke-DASHKEEP") for p_ in s.parts]
    svg = s.svg().replace('viewBox="0 0 192 192" width="192" height="192"',
                          'viewBox="0 0 %d %d" width="%d" height="%d"' % (size, size, size, size))
    svg = _thin_outlines(svg.replace("stroke-DASHKEEP", "stroke-dasharray"))
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as fh:
        fh.write(svg)
        tmp = fh.name
    subprocess.run(["rsvg-convert", tmp, "-w", str(size), "-h", str(size), "-o", path], check=True)
    os.unlink(tmp)
    _realism(path)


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
