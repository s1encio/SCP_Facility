#!/usr/bin/env python3
"""Personnel sprites (assets/people/), drawn as vector art and rasterised with rsvg-convert.

    python3 tools/gen_people_svg.py [role ...]

Style: a blend of colony-sim top-down characters (original designs): a small round head
with dot eyes and simple brows on a tall bell-shaped body, arms as soft lines down the
sides with small hands, flat colours with one cool shadow tone and one highlight, and a
dark warm outline (thicker outside, thinner inside).

Files: <role>_<variant>_<dir>.png, 192x192. Directions: s (front), n (back), e (side,
facing right; the game mirrors it for west). Feet at 93% of the height.
"""
import os
import math
import random
import subprocess
import sys
import tempfile

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "people")
W = 192
G = 178.5                    # ground line (0.93 * 192)
INK = "#2b2527"
OL = 3.8                     # outer outline
IL = 2.0                     # inner lines
VARIANTS = 4

SKIN = ["#f0c9a6", "#d9a37c", "#a8714c", "#6e4630", "#e8b995", "#8c5a3c"]
HAIR = ["#2a2220", "#4a3326", "#7a5432", "#c9a25a", "#a4532d", "#8e8a86", "#1c1c1f"]


# ---------------------------------------------------------------- small helpers

def shade(hexc, k):
    """k < 1 darker (shifted a touch toward cool), k > 1 lighter (toward warm)."""
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    if k < 1:
        r, g, b = r * k * 0.96, g * k * 0.98, b * k * 1.06
    else:
        r, g, b = r + (255 - r) * (k - 1) * 1.05, g + (255 - g) * (k - 1), b + (255 - b) * (k - 1) * 0.9
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v))) for v in (r, g, b))


def P(*pts):
    return " ".join("%.1f,%.1f" % p for p in pts)


class S:
    """SVG builder for one sprite."""

    def __init__(self):
        self.defs = []
        self.parts = []
        self.n = 0

    def add(self, s):
        self.parts.append(s)

    def clip(self, d):
        self.n += 1
        cid = "c%d" % self.n
        self.defs.append('<clipPath id="%s"><path d="%s"/></clipPath>' % (cid, d))
        return cid

    def path(self, d, fill, stroke=INK, sw=OL, extra=""):
        self.add('<path d="%s" fill="%s" stroke="%s" stroke-width="%.1f" stroke-linejoin="round" '
                 'stroke-linecap="round" %s/>' % (d, fill, stroke, sw, extra))

    def line(self, d, stroke=INK, sw=IL, op=1.0):
        self.add('<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linecap="round" '
                 'stroke-linejoin="round" opacity="%.2f"/>' % (d, stroke, sw, op))

    def circle(self, cx, cy, r, fill, stroke=INK, sw=OL, op=1.0):
        self.add('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s" stroke="%s" stroke-width="%.1f" opacity="%.2f"/>'
                 % (cx, cy, r, fill, stroke, sw, op))

    def ellipse(self, cx, cy, rx, ry, fill, stroke=INK, sw=OL, op=1.0, rot=0):
        self.add('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="%s" stroke="%s" stroke-width="%.1f" '
                 'opacity="%.2f" transform="rotate(%.1f %.1f %.1f)"/>' % (cx, cy, rx, ry, fill, stroke, sw, op, rot, cx, cy))

    def rect(self, x, y, w, h, fill, rx=2, stroke=INK, sw=IL, op=1.0):
        self.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%.1f" fill="%s" stroke="%s" '
                 'stroke-width="%.1f" opacity="%.2f"/>' % (x, y, w, h, rx, fill, stroke, sw, op))

    def text(self, x, y, s, size, fill, weight="bold"):
        self.add('<text x="%.1f" y="%.1f" font-family="DejaVu Sans" font-weight="%s" font-size="%.1f" '
                 'text-anchor="middle" fill="%s">%s</text>' % (x, y, weight, size, fill, s))

    def group(self, cid, inner):
        self.add('<g clip-path="url(#%s)">%s</g>' % (cid, "".join(inner)))

    def svg(self):
        import re
        body = "".join(self.parts)
        if CLEAN or FLAT:
            for f_ in ("fCloth", "fHair", "fSkin", "fHard"):
                body = body.replace(' filter="url(#%s)"' % f_, "")
            body = body.replace('fill="url(#pRip)"', 'fill="none"').replace('fill="url(#pCord)"', 'fill="none"')
            body = re.sub(r'<[^<>]*stroke-dasharray[^<>]*/>', '', body)
        if FLAT:
            body = re.sub(r'<path d="[^"]*" fill="url\(#(gForm|gVert)\)"/>', '', body)
            body = body.replace('fill="url(#gSphere)"', 'fill="url(#gFlatSphere)"').replace('fill="url(#gMatte)"', 'fill="url(#gFlatSphere)"')
            body = body.replace('fill="url(#gGloss)"', 'fill="url(#gFlatSphere)"')
        if SIMPLE:
            body = re.sub(r'stroke-width="(5\.0|4\.0|3\.5|3\.2)"', 'stroke-width="3.4"', body)
            body = re.sub(r'<text [^>]*>[^<]*</text>', '', body)
        body = re.sub(r'stroke-width="', 'vector-effect="non-scaling-stroke" stroke-width="', body)
        return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d"><defs>%s%s</defs>%s</svg>'
                % (W, W, W, W, FILTERS, "".join(self.defs), body))

    def svg_raw(self):
        return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d"><defs>%s</defs>%s</svg>'
                % (W, W, W, W, "".join(self.defs), "".join(self.parts)))


# ---------------------------------------------------------------- materials
# Procedural surface textures, applied as SVG filters: each one modulates the colours
# already painted (so shading and colour stay), clipped to the shape's own alpha.

def _grain(fid, freq, octaves, seed, amount, extra=""):
    """Multiplies the source by (1 + amount * noise), noise centred on 0."""
    lo = 0.5 - amount / 2
    return ('<filter id="%s" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB">'
            '<feTurbulence type="fractalNoise" baseFrequency="%s" numOctaves="%d" seed="%d" result="n"/>'
            '<feColorMatrix in="n" type="matrix" values="0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0 0 0 0 1" result="g"/>'
            '%s'
            '<feComponentTransfer in="g" result="m"><feFuncR type="linear" slope="%.3f" intercept="%.3f"/>'
            '<feFuncG type="linear" slope="%.3f" intercept="%.3f"/><feFuncB type="linear" slope="%.3f" intercept="%.3f"/></feComponentTransfer>'
            '<feComposite in="SourceGraphic" in2="m" operator="arithmetic" k1="2" k2="0" k3="0" k4="0" result="t"/>'
            '<feComposite in="t" in2="SourceGraphic" operator="in"/></filter>'
            % (fid, freq, octaves, seed, extra, amount, lo, amount, lo, amount, lo))


FILTERS = (
    # woven fabric: fine cross weave plus larger soft mottling (wear, folds)
    '<filter id="fCloth" x="0" y="0" width="1" height="1" color-interpolation-filters="sRGB">'
    '<feTurbulence type="fractalNoise" baseFrequency="0.9 0.28" numOctaves="2" seed="4" result="w1"/>'
    '<feTurbulence type="fractalNoise" baseFrequency="0.28 0.9" numOctaves="2" seed="8" result="w2"/>'
    '<feTurbulence type="fractalNoise" baseFrequency="0.045 0.03" numOctaves="3" seed="11" result="mo"/>'
    '<feComposite in="w1" in2="w2" operator="arithmetic" k1="0" k2="0.5" k3="0.5" k4="0" result="w"/>'
    '<feComposite in="w" in2="mo" operator="arithmetic" k1="0" k2="0.45" k3="0.55" k4="0" result="n"/>'
    '<feColorMatrix in="n" type="matrix" values="0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0 0 0 0 1" result="g"/>'
    '<feComponentTransfer in="g" result="m"><feFuncR type="linear" slope="0.42" intercept="0.29"/>'
    '<feFuncG type="linear" slope="0.42" intercept="0.29"/><feFuncB type="linear" slope="0.42" intercept="0.29"/></feComponentTransfer>'
    '<feComposite in="SourceGraphic" in2="m" operator="arithmetic" k1="2" k2="0" k3="0" k4="0" result="t"/>'
    '<feComposite in="t" in2="SourceGraphic" operator="in"/></filter>'
    + _grain("fSkin", "0.55", 2, 21, 0.12)
    + _grain("fHair", "0.04 0.75", 2, 31, 0.5)
    + _grain("fHard", "0.18", 2, 41, 0.1)
    + '<filter id="fSoft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="4"/></filter>'
    # lighting: key light from the upper left, cool bounce from the lower right
    + '<linearGradient id="gForm" x1="0" y1="0" x2="1" y2="0">'
      '<stop offset="0" stop-color="#fff8ea" stop-opacity="0.26"/><stop offset="0.3" stop-color="#fff8ea" stop-opacity="0.04"/>'
      '<stop offset="0.55" stop-color="#1b1432" stop-opacity="0.04"/><stop offset="0.86" stop-color="#1b1432" stop-opacity="0.4"/>'
      '<stop offset="1" stop-color="#1b1432" stop-opacity="0.3"/></linearGradient>'
    + '<linearGradient id="gVert" x1="0" y1="0" x2="0" y2="1">'
      '<stop offset="0" stop-color="#fff8ea" stop-opacity="0.12"/><stop offset="0.45" stop-color="#fff8ea" stop-opacity="0"/>'
      '<stop offset="0.8" stop-color="#1b1432" stop-opacity="0.12"/><stop offset="1" stop-color="#1b1432" stop-opacity="0.38"/></linearGradient>'
    + '<radialGradient id="gSphere" cx="0.36" cy="0.3" r="0.78">'
      '<stop offset="0" stop-color="#fffaf0" stop-opacity="0.42"/><stop offset="0.3" stop-color="#fffaf0" stop-opacity="0.06"/>'
      '<stop offset="0.62" stop-color="#1b1432" stop-opacity="0.08"/><stop offset="0.9" stop-color="#1b1432" stop-opacity="0.42"/>'
      '<stop offset="1" stop-color="#1b1432" stop-opacity="0.5"/></radialGradient>'
    + '<radialGradient id="gGloss" cx="0.32" cy="0.26" r="0.7">'
      '<stop offset="0" stop-color="#ffffff" stop-opacity="0.75"/><stop offset="0.16" stop-color="#ffffff" stop-opacity="0.35"/>'
      '<stop offset="0.32" stop-color="#ffffff" stop-opacity="0"/><stop offset="0.78" stop-color="#000" stop-opacity="0.1"/>'
      '<stop offset="1" stop-color="#000" stop-opacity="0.45"/></radialGradient>'
    + '<filter id="fRim" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.2"/></filter>'
    # hard-edged shading for the flat look: one shadow crescent, one highlight spot
    + '<radialGradient id="gFlatSphere" cx="0.3" cy="0.25" r="0.85">'
      '<stop offset="0" stop-color="#fff" stop-opacity="0.22"/><stop offset="0.22" stop-color="#fff" stop-opacity="0.22"/>'
      '<stop offset="0.23" stop-color="#fff" stop-opacity="0"/><stop offset="0.74" stop-color="#000" stop-opacity="0"/>'
      '<stop offset="0.75" stop-color="#1b1432" stop-opacity="0.2"/><stop offset="1" stop-color="#1b1432" stop-opacity="0.2"/></radialGradient>'
    # moulded rubber: broad soft sheen, darker toward the edges
    + '<radialGradient id="gRubber" cx="0.34" cy="0.22" r="0.85"><stop offset="0" stop-color="#ffffff" stop-opacity="0.26"/>'
      '<stop offset="0.18" stop-color="#ffffff" stop-opacity="0.1"/><stop offset="0.45" stop-color="#ffffff" stop-opacity="0"/>'
      '<stop offset="0.85" stop-color="#000" stop-opacity="0.3"/><stop offset="1" stop-color="#000" stop-opacity="0.5"/></radialGradient>'
    + '<linearGradient id="gCan" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000" stop-opacity="0.35"/>'
      '<stop offset="0.3" stop-color="#fff" stop-opacity="0.28"/><stop offset="0.55" stop-color="#fff" stop-opacity="0.05"/>'
      '<stop offset="1" stop-color="#000" stop-opacity="0.45"/></linearGradient>'
    # equipment: lit from above, darker underneath
    + '<linearGradient id="gItem" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0.3"/>'
      '<stop offset="0.4" stop-color="#fff" stop-opacity="0.02"/><stop offset="1" stop-color="#000" stop-opacity="0.32"/></linearGradient>'
    + '<linearGradient id="gItemS" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0.18"/>'
      '<stop offset="0.5" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.28"/></linearGradient>'
    # fabric patterns: ripstop grid and cordura weave
    + '<pattern id="pRip" width="6" height="6" patternUnits="userSpaceOnUse"><path d="M0,0 L6,0 M0,0 L0,6" stroke="#000" '
      'stroke-width="0.9"/><path d="M0,3 L6,3 M3,0 L3,6" stroke="#fff" stroke-width="0.45" opacity="0.6"/></pattern>'
    + '<pattern id="pCord" width="3" height="3" patternUnits="userSpaceOnUse"><path d="M0,3 L3,0" stroke="#fff" '
      'stroke-width="0.7" opacity="0.4"/><path d="M0,0 L3,3" stroke="#000" stroke-width="0.7" opacity="0.5"/></pattern>'
    # visor: sky reflection at the top, dark at the bottom
    + '<linearGradient id="gVisor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity="0.65"/>'
      '<stop offset="0.35" stop-color="#ffffff" stop-opacity="0.12"/><stop offset="0.55" stop-color="#000" stop-opacity="0.05"/>'
      '<stop offset="1" stop-color="#000" stop-opacity="0.45"/></linearGradient>'
    # matte shell (ballistic helmets): soft light, no hard specular
    + '<radialGradient id="gMatte" cx="0.34" cy="0.28" r="0.8"><stop offset="0" stop-color="#ffffff" stop-opacity="0.3"/>'
      '<stop offset="0.35" stop-color="#ffffff" stop-opacity="0.05"/><stop offset="0.8" stop-color="#000" stop-opacity="0.15"/>'
      '<stop offset="1" stop-color="#000" stop-opacity="0.45"/></radialGradient>'
    + '<filter id="fSoft2" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="1.6"/></filter>'
)


# ---------------------------------------------------------------- body geometry

HEAD = {"s": (96, 44, 27), "n": (96, 44, 27), "e": (99, 44, 26)}
# Proportions: a big round head resting on a short, wide body, no arms
BODY_SY = 0.66               # body height squash (design height 112 px -> ~74 px)
HEAD_K = 1.36                # head enlargement
HEAD_Y = 80.0                # head centre after placement
NO_ARMS = True
NO_BEARDS = True
# Look switches (see the variant sheet in tools/): CLEAN drops the noise textures, fabric
# patterns and stitching; FLAT also swaps the soft gradient lighting for one hard shadow shape.
CLEAN = True
FLAT = False
GUN_K = 1.0
E9_STYLE = "clear"   # Epsilon-9 head: "mask" (gold-lens gas mask), "scba" (breathing mask + flip visor), "clear"
SIMPLE = False     # fewer, bigger shapes: no tags, pouches or webbing; thinner outline


def body_d(view, bulk=1.0):
    """Bell-shaped body outline: narrow rounded shoulders flaring to a wide base."""
    if view == "e":
        hb, hs, x0 = 36 * bulk, 24 * bulk, 96
    else:
        hb, hs, x0 = 44 * bulk, 29 * bulk, 96
    top = 66
    return ("M%.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f "
            "C%.1f,%.1f %.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
                x0 - hb, G - 2,
                x0 - hb - 2, 128, x0 - hs - 4, top + 8, x0 - hs + 6, top + 2,
                x0 - 8, top - 4, x0 + 8, top - 4, x0 + hs - 6, top + 2,
                x0 + hs + 4, top + 8, x0 + hb + 2, 128, x0 + hb, G - 2,
                x0, G + 6, x0 - hb, G - 2))


def half_at(view, y, bulk=1.0):
    """Approximate half width of the body at height y (for placing details)."""
    hb, hs = (36, 24) if view == "e" else (44, 29)
    t = max(0.0, min(1.0, (y - 70) / (G - 70)))
    return (hs + (hb - hs) * (1 - (1 - t) ** 1.6)) * bulk


def body(s, view, col, bulk=1.0, lower=None, split=128, under=None):
    """Body fill (optional lower colour below `split`), then `under` (patterns, vests: SVG
    snippets in body space), then the lighting over all of it."""
    d = body_d(view, bulk)
    s.path(d, col, sw=0)
    cid = s.clip(d)
    inner = []
    if lower:
        inner.append('<rect x="0" y="%.1f" width="192" height="80" fill="%s"/>' % (split, lower))
    if under:
        inner.extend(under)
    if FLAT:
        inner.append('<path d="M%.1f,50 Q%.1f,120 %.1f,190 L220,190 L220,50 Z" fill="#1b1432" opacity="0.2"/>'
                     % (96 + (16 if view != "e" else 8), 96 + (22 if view != "e" else 12), 96 + (26 if view != "e" else 14)))
    # form lighting over the whole body (a cylinder lit from the upper left)
    inner.append('<path d="%s" fill="url(#gForm)"/>' % d)
    inner.append('<path d="%s" fill="url(#gVert)"/>' % d)
    # cool bounce light along the right edge
    inner.append('<path d="M%.1f,84 Q%.1f,130 %.1f,%.1f" fill="none" stroke="#a9c2ff" stroke-width="6" opacity="0.28" '
                 'filter="url(#fRim)"/>' % (96 + half_at(view, 84, bulk) - 3, 96 + half_at(view, 130, bulk) - 2,
                                            96 + half_at(view, G - 8, bulk) - 3, G - 8))
    # contact shadow where the body meets the floor
    inner.append('<path d="M30,%.1f Q96,%.1f 162,%.1f L162,196 L30,196 Z" fill="#1b1432" opacity="0.3" filter="url(#fRim)"/>'
                 % (G - 5, G - 9, G - 5))
    inner.append('<ellipse cx="%.1f" cy="70" rx="%.1f" ry="12" fill="#1b1432" opacity="0.34" filter="url(#fSoft)"/>'
                 % (99 if view != "e" else 100, 30 if view != "e" else 24))
    # light catching the left shoulder and side
    inner.append('<path d="M%.1f,74 Q%.1f,104 %.1f,150" fill="none" stroke="#fff6e6" stroke-width="9" opacity="0.22" '
                 'stroke-linecap="round" filter="url(#fSoft)"/>' % (96 - half_at(view, 80, bulk) + 9, 96 - half_at(view, 104, bulk) + 9,
                                                                       96 - half_at(view, 150, bulk) + 10))
    # cloth folds: soft dark creases at the waist and down from the arms, each with a light edge
    folds = ([(70, 120, 78, 150, 74, 172), (122, 120, 114, 150, 118, 172), (86, 140, 96, 146, 106, 140)]
             if view != "e" else [(96, 118, 102, 146, 98, 172), (84, 138, 94, 144, 106, 138)])
    for x0, y0, x1, y1, x2, y2 in folds:
        inner.append('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" fill="none" stroke="#1b1432" stroke-width="5" opacity="0.22" '
                     'filter="url(#fSoft2)"/>' % (x0, y0, x1, y1, x2, y2))
        inner.append('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" fill="none" stroke="#fff" stroke-width="2" opacity="0.14" '
                     'filter="url(#fSoft2)"/>' % (x0 - 3, y0, x1 - 3, y1, x2 - 3, y2))
    # side seams (dashed stitching)
    if view != "e":
        for sx in (-1, 1):
            inner.append('<path d="M%.1f,86 Q%.1f,130 %.1f,176" fill="none" stroke="#000" stroke-width="1.2" opacity="0.28" '
                         'stroke-dasharray="3 3"/>' % (96 + sx * 27, 96 + sx * 36, 96 + sx * 40))
    # hem
    inner.append('<path d="M40,%.1f Q96,%.1f 152,%.1f" fill="none" stroke="#000" stroke-width="1.2" opacity="0.3" '
                 'stroke-dasharray="3 3"/>' % (G - 7, G - 1, G - 7))
    s.group(cid, inner)
    return d, cid


def outline(s, d):
    s.path(d, "none", sw=OL)


def shadow(s, rx=48):
    s.ellipse(96, G + 2, rx, 9, "#000", sw=0, op=0.22)


def arms(s, view, skin, sleeve_line=INK, hands=True, at_gun=False, glove=None):
    """Arm creases down the sides and small hands (or hands on a weapon)."""
    hand = glove or skin
    if view == "e":
        s.line("M100,84 Q108,116 104,146", sleeve_line, IL, 0.55)
        if hands and not at_gun:
            s.circle(105, 149, 7.5, hand, sw=3.2)
        return
    for sx in (-1, 1):
        x1 = 96 + sx * 25
        s.line("M%.1f,84 Q%.1f,118 %.1f,146" % (x1, 96 + sx * 33, 96 + sx * 34), sleeve_line, IL, 0.55)
    if hands and not at_gun:
        for sx in (-1, 1):
            s.circle(96 + sx * 42, 150, 7.5, hand, sw=3.2)


def head(s, view, skin):
    cx, cy, r = HEAD[view]
    cid = s.clip("M%.1f,%.1f a%.1f,%.1f 0 1,0 %.1f,0 a%.1f,%.1f 0 1,0 %.1f,0" % (cx - r, cy, r, r, 2 * r, r, r, -2 * r))
    s.add('<g filter="url(#fSkin)"><circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>'
          '<g clip-path="url(#%s)">'
          '<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="#d4604a" opacity="0.12" filter="url(#fSoft)"/>'
          '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="url(#gSphere)"/>'
          '<path d="M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f" fill="none" stroke="#a9c2ff" stroke-width="4" opacity="0.3" filter="url(#fRim)"/>'
          '</g></g>' % (cx, cy, r, skin, cid, cx, cy + r * 0.38, r * 0.72, r * 0.3, cx, cy, r,
                        cx + r * 0.95, cy - r * 0.1, r, r, cx + r * 0.1, cy + r * 0.96))
    return cid


def head_outline(s, view):
    cx, cy, r = HEAD[view]
    s.circle(cx, cy, r, "none", sw=OL)


def face(s, view, brows=0, eyes="#211c1e", eye_y=0, glasses=False):
    """The whole face is two dark dots (nothing else: no brows, mouth or nose)."""
    cx, cy, r = HEAD[view]
    ey = cy + 4 + eye_y
    if view == "s":
        pts = [cx - 9.5, cx + 9.5]
    elif view == "e":
        pts = [cx + 14]
    else:
        return
    for x in pts:
        s.circle(x, ey, 3.1, eyes, sw=0)


def hair(s, view, style, col, hcid=None):
    """Hair drawn over the head (clipped to it), plus pieces that stick out."""
    cx, cy, r = HEAD[view]
    dark = shade(col, 0.75)
    inner = []
    if view == "n":
        # back of the head: hair covers most of it
        if style == 3:
            inner.append('<rect x="0" y="0" width="192" height="%.1f" fill="%s" opacity="0.35"/>' % (cy + r * 0.4, col))
        else:
            inner.append('<path d="M0,0 L192,0 L192,%.1f Q%.1f,%.1f 0,%.1f Z" fill="%s"/>' % (cy + r * 0.55, cx, cy + r * 0.8,
                                                                                          cy + r * 0.55, col))
            inner.append('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="%s" stroke-width="2.2" fill="none" opacity="0.7"/>'
                         % (cx - 6, cy - r, cx - 2, cy, cx - 8, cy + r * 0.5, dark))
    elif view == "s":
        if style == 0:      # short crop
            inner.append('<path d="M0,0 L192,0 L192,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f 0,%.1f Z" fill="%s"/>'
                         % (cy - 2, cx + r * 0.7, cy - r * 0.55, cx, cy - r * 0.5, cx - r * 0.5, cy - r * 0.48,
                            cx - r * 0.7, cy - r * 0.3, cx - r, cy - r * 0.2, cy - 2, col))
        elif style == 1:    # side part, fringe sweeping right
            inner.append('<path d="M0,0 L192,0 L192,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f L0,%.1f Z" fill="%s"/>'
                         % (cy + 4, cx + r * 0.9, cy - r * 0.1, cx + r * 0.2, cy - r * 0.42, cx - r * 0.5, cy - r * 0.5,
                            cx - r * 0.75, cy - r * 0.05, cy, col))
            inner.append('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="%s" stroke-width="2" fill="none"/>'
                         % (cx - r * 0.35, cy - r * 0.95, cx - r * 0.3, cy - r * 0.6, cx - r * 0.45, cy - r * 0.45, dark))
        elif style == 2:    # long: fringe with locks down the sides
            inner.append('<path d="M0,0 L192,0 L192,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f L0,%.1f Z" fill="%s"/>'
                         % (cy + r, cx + r * 0.65, cy - r * 0.05, cx + r * 0.1, cy - r * 0.5, cx - r * 0.6, cy - r * 0.45,
                            cx - r * 0.7, cy + r, cy + r, col))
        elif style == 3:    # buzzed
            inner.append('<path d="M0,0 L192,0 L192,%.1f Q%.1f,%.1f 0,%.1f Z" fill="%s" opacity="0.55"/>'
                         % (cy - r * 0.25, cx, cy - r * 0.7, cy - r * 0.25, col))
        elif style == 4:    # pulled back with a bun
            inner.append('<path d="M0,0 L192,0 L192,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f 0,%.1f Z" fill="%s"/>'
                         % (cy - 1, cx + r * 0.6, cy - r * 0.62, cx, cy - r * 0.62, cx - r * 0.6, cy - r * 0.62, cy - 1, col))
        elif style == 5:    # curls
            for k in range(7):
                ax = cx - r + k * r / 3
                inner.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (ax, cy - r * 0.55 + abs(k - 3) * 2.2, r * 0.42, col))
            inner.append('<rect x="0" y="0" width="192" height="%.1f" fill="%s"/>' % (cy - r * 0.6, col))
    else:  # side view: hair over the top and back of the head
        if style == 3:
            inner.append('<path d="M0,0 L192,0 L192,%.1f Q%.1f,%.1f 0,%.1f Z" fill="%s" opacity="0.55"/>'
                         % (cy - r * 0.3, cx, cy - r * 0.75, cy + r * 0.3, col))
        else:
            back = cy + r * (0.9 if style == 2 else 0.35)
            inner.append('<path d="M0,0 L192,0 L192,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f L0,%.1f Z" fill="%s"/>'
                         % (cy - r * 0.35, cx + r * 0.6, cy - r * 0.62, cx + r * 0.1, cy - r * 0.48, cx - r * 0.1,
                            cy - r * 0.1, cx - r * 0.35, back, back, col))
            if style == 5:
                for k in range(5):
                    inner.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="%s"/>' % (cx - r + k * r * 0.45, cy - r * 0.6, r * 0.4, col))
    if hcid:
        s.add('<g filter="url(#fHair)"><g clip-path="url(#%s)">%s</g></g>' % (hcid, "".join(inner)))
        if inner and style != 3:
            # sheen across the crown and a soft shadow at the hair's lower edge
            s.add('<g clip-path="url(#%s)"><g opacity="0.9">'
                  '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" fill="none" stroke="#fff" stroke-width="5" opacity="0.22" filter="url(#fRim)"/>'
                  '</g></g>' % (hcid, cx - r * 0.7, cy - r * 0.45, cx - r * 0.2, cy - r * 0.92, cx + r * 0.35, cy - r * 0.8))
    # pieces outside the head outline
    if style == 4 and view in ("s", "n", "e"):
        bx = cx if view != "e" else cx - r * 0.75
        by = cy - r - 2 if view != "e" else cy - r * 0.6
        s.circle(bx, by, 9, col, sw=3.5)
    if style == 2 and view == "n":
        s.path("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
            cx - r * 0.85, cy + r * 0.4, cx - r * 0.9, cy + r * 1.35, cx - r * 0.4, cy + r * 1.45,
            cx + r * 0.4, cy + r * 1.45, cx + r * 0.9, cy + r * 1.35, cx + r * 0.85, cy + r * 0.4), col, sw=3.5)


def beard(s, view, style, col):
    if NO_BEARDS:          # faces stay as plain as possible
        return
    cx, cy, r = HEAD[view]
    if view == "n" or style == 0:
        return
    hc = s.clip("M%.1f,%.1f a%.1f,%.1f 0 1,0 %.1f,0 a%.1f,%.1f 0 1,0 %.1f,0" % (cx - r, cy, r, r, 2 * r, r, r, -2 * r))
    if view == "s":
        if style == 1:   # full beard
            d = "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
                cx - r, cy + 2, cx - r * 0.6, cy + r * 1.2, cx, cy + r * 1.15, cx + r * 0.6, cy + r * 1.2, cx + r, cy + 2,
                cx, cy + r * 0.35, cx - r, cy + 2)
        else:            # moustache + goatee
            d = "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
                cx - 9, cy + 14, cx, cy + 10, cx + 9, cy + 14, cx + 5, cy + r, cx, cy + r + 1, cx - 5, cy + r, cx - 9, cy + 14)
    else:
        d = "M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
            cx - r * 0.25, cy - 2, cx - r * 0.05, cy + 8, cx + r * 0.5, cy + 12, cx + r * 1.0, cy + 12,
            cx + r * 0.8, cy + r * 1.05, cx + r * 0.1, cy + r * 1.05, cx - r * 0.4, cy + r * 0.6, cx - r * 0.25, cy - 2)
        if style == 2:
            d = "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
                cx + r * 0.35, cy + 13, cx + r * 0.85, cy + 12, cx + r * 0.75, cy + r * 0.95, cx + r * 0.4, cy + r, cx + r * 0.35, cy + 13)
    s.add('<g clip-path="url(#%s)"><path d="%s" fill="%s" stroke="%s" stroke-width="2"/></g>' % (hc, d, col, shade(col, 0.7)))


def gloss(s, d):
    """Glossy hard-shell lighting (helmets, hard hats) over the shape d."""
    s.add('<path d="%s" fill="url(#gGloss)"/>' % d)


# ---------------------------------------------------------------- props

def _wp(d, fill, shade_=True, sw=1.0, edge="#111113"):
    """One weapon part: fill, top-lit shading, thin dark edge."""
    out = '<path d="%s" fill="%s"/>' % (d, fill)
    if shade_:
        out += '<path d="%s" fill="url(#gItem)"/>' % d
    if sw:
        out += '<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linejoin="round"/>' % (d, edge, sw)
    return out


def _weapon_svg(kind):
    """Weapon drawn along +x in local units (1 = 1 px at final size), y down, muzzle at the
    right. Original generic designs built from real-world parts."""
    gm, gm2, poly, dark = "#41454b", "#4b5057", "#26282b", "#18191b"
    g = []
    if kind == "flamer":
        # rear grip and fuel valve block, perforated heat shield over the wand, front grip,
        # igniter housing at the nozzle with the pilot flame
        g.append(_wp("M0,-3 L9,-3.5 L10,3 L1,3.5 Z", poly))                                   # hose coupling
        g.append('<path d="M-6,4 Q-3,8 0,2" stroke="%s" stroke-width="3" fill="none"/>' % dark)  # fuel hose
        g.append(_wp("M8,-4.5 L22,-4.5 L22,4 L8,4 Z", "#55585e"))                              # valve block
        g.append(_wp("M12,4 L16.5,4 L15,12.5 L10.5,12.5 Z", poly))                             # rear grip
        g.append('<path d="M16,4 Q19,8 22,4" stroke="%s" stroke-width="1.2" fill="none"/>' % dark)  # trigger guard
        g.append(_wp("M22,-2.4 L64,-2.4 L64,2.4 L22,2.4 Z", "#8a9098"))                        # wand tube
        shield = "M26,-4.6 L58,-4.6 L58,4.2 L26,4.2 Z"
        g.append(_wp(shield, "#9aa0a8"))
        g.append("".join('<circle cx="%.1f" cy="%.1f" r="0.9" fill="#2a2c30"/>' % (x, y)
                         for x in range(29, 57, 3) for y in (-2.4, 0.2, 2.6)))                  # perforations
        g.append(_wp("M40,4.2 L44.5,4.2 L43.5,11.5 L39,11.5 Z", poly))                         # front grip
        g.append(_wp("M64,-4 L72,-4 L72,4 L64,4 Z", "#33363a"))                                # igniter housing
        g.append(_wp("M72,-2 L75,-2 L75,2 L72,2 Z", "#1c1d1f"))                                # nozzle
        g.append('<circle cx="78" cy="0" r="4" fill="#ff8a1e" opacity="0.55"/><circle cx="77.5" cy="0" r="2.4" fill="#ffc050"/>'
                 '<circle cx="77" cy="0" r="1.1" fill="#fff6d8"/>')
        g.append('<path d="M23,-1.6 L63,-1.6" stroke="#e0e4ea" stroke-width="0.6" opacity="0.7"/>')
        return "".join(g)
    lmg = kind == "lmg"
    L = 1.22 if lmg else 1.0
    # stock: buffer tube, adjustable stock with cheek rest, rubber butt pad
    g.append(_wp("M8,-1.6 L17,-1.6 L17,1.6 L8,1.6 Z", dark, shade_=False, sw=0.8))
    g.append(_wp("M1,-4.2 L11,-4.6 L12.5,-1 L12.5,3 L9.5,6.4 L1.5,6.8 Z", poly))
    g.append(_wp("M0,-4.4 L1.8,-4.4 L1.8,6.9 L0,6.9 Z", dark, shade_=False, sw=0.8))
    # lower receiver, magwell, pistol grip, trigger guard and trigger
    g.append(_wp("M16,-1.2 L34,-1.2 L34,4.2 L16,4.2 Z", gm))
    g.append(_wp("M17.5,4 L22,4 L20.6,12.2 L16.4,12.2 Z", poly))
    g.append('<path d="M22,4.2 L22.4,6.8 Q25,7.8 28.5,6.4 L29,4.2" stroke="%s" stroke-width="1.1" fill="none"/>' % dark)
    g.append('<path d="M24.4,4.2 Q25,5.6 24.6,6.3" stroke="%s" stroke-width="0.9" fill="none"/>' % dark)
    if lmg:
        # box magazine under the receiver, feed tray cover and carry handle
        g.append(_wp("M27,4 L41,4 L41.5,16 L26.5,16 Z", "#4b5236"))
        g.append('<path d="M27.5,9 L41,9 M27.5,12 L41,12" stroke="#2f3422" stroke-width="0.8"/>')
        g.append(_wp("M30,-8.4 L44,-8.4 L44,-4.4 L30,-4.4 Z", gm2))
    else:
        # curved 30-round magazine with ribs
        mag = "M25.5,4 L31,4 Q32.6,9 34.4,14.2 L28.6,15.4 Q27,10 25.5,4 Z"
        g.append(_wp(mag, poly))
        g.append('<path d="M27.2,7 L31.8,6.4 M27.9,9.6 L32.6,9 M28.6,12.2 L33.4,11.6" stroke="#0e0e10" stroke-width="0.6" opacity="0.7"/>')
    # upper receiver with ejection port, forward assist, charging handle
    g.append(_wp("M14,-4.8 L%.1f,-4.8 L%.1f,-1.2 L14,-1.2 Z" % (40 * L, 40 * L), gm2))
    g.append(_wp("M26,-3.8 L31.5,-3.8 L31.5,-2 L26,-2 Z", dark, shade_=False, sw=0.6))
    g.append('<circle cx="34" cy="-2.6" r="1.1" fill="%s" stroke="%s" stroke-width="0.6"/>' % (gm, dark))
    g.append(_wp("M12.5,-5.2 L15,-5.2 L15,-3.6 L12.5,-3.6 Z", dark, shade_=False, sw=0.6))
    # top rail with cross-slots
    rail_end = 60 * L
    g.append(_wp("M14,-6.6 L%.1f,-6.6 L%.1f,-4.8 L14,-4.8 Z" % (rail_end, rail_end), dark, shade_=False, sw=0.6))
    g.append('<path d="M14.5,-5.7 L%.1f,-5.7" stroke="#5a5e64" stroke-width="1.1" stroke-dasharray="0.9 0.9"/>' % (rail_end - 0.5))
    # optic: red-dot sight (tube, mount, lens with a red glint)
    g.append(_wp("M21,-8.2 L28,-8.2 L28,-6.6 L21,-6.6 Z", poly, sw=0.7))
    g.append(_wp("M19.5,-12.6 L30.5,-12.6 Q31.6,-10.4 30.5,-8.2 L19.5,-8.2 Q18.4,-10.4 19.5,-12.6 Z", "#2c2e32"))
    g.append('<path d="M30.2,-12 Q31.2,-10.4 30.2,-8.8" stroke="#d83a2a" stroke-width="1.1" fill="none"/>')
    g.append('<path d="M20.5,-11.8 L29,-11.8" stroke="#8a9098" stroke-width="0.6" opacity="0.8"/>')
    # handguard with M-LOK style slots
    hg0, hg1 = 40 * L, 60 * L
    g.append(_wp("M%.1f,-4.8 L%.1f,-4.8 L%.1f,2.8 L%.1f,2.8 Z" % (hg0, hg1, hg1, hg0), "#2e3135"))
    g.append("".join('<rect x="%.1f" y="-2.6" width="3.2" height="1.4" rx="0.7" fill="#0e0e10"/>'
                     '<rect x="%.1f" y="0.2" width="3.2" height="1.4" rx="0.7" fill="#0e0e10"/>' % (x, x)
                     for x in [hg0 + 2.5 + k * 4.6 for k in range(int((hg1 - hg0 - 3) / 4.6))]))
    if lmg:
        # heavy barrel with a cooling shroud, folded bipod
        g.append(_wp("M%.1f,-1.6 L%.1f,-1.6 L%.1f,1.6 L%.1f,1.6 Z" % (hg1, hg1 + 16, hg1 + 16, hg1), "#232427"))
        g.append(_wp("M%.1f,2.6 L%.1f,4.4 L%.1f,5.6 L%.1f,3.8 Z" % (hg1 - 4, hg1 + 12, hg1 + 12, hg1 - 4), "#2a2c30"))
        muzzle = hg1 + 16
    else:
        g.append(_wp("M%.1f,-1.1 L%.1f,-1.1 L%.1f,1.1 L%.1f,1.1 Z" % (hg1, hg1 + 10, hg1 + 10, hg1), "#1e1f22"))
        g.append(_wp("M%.1f,-8.6 L%.1f,-8.6 L%.1f,-6.6 L%.1f,-6.6 Z" % (hg1 - 2.6, hg1 - 1, hg1 - 1, hg1 - 2.6), dark, shade_=False, sw=0.6))
        muzzle = hg1 + 10
    # flash hider with slots
    g.append(_wp("M%.1f,-1.8 L%.1f,-1.8 L%.1f,1.8 L%.1f,1.8 Z" % (muzzle, muzzle + 5, muzzle + 5, muzzle), dark, sw=0.8))
    g.append('<path d="M%.1f,-0.6 L%.1f,-0.6 M%.1f,0.6 L%.1f,0.6" stroke="#4a4e54" stroke-width="0.5"/>' % (muzzle + 1.5, muzzle + 4.5, muzzle + 1.5, muzzle + 4.5))
    # edge light along the top of the receiver and handguard
    g.append('<path d="M14.5,-4.4 L%.1f,-4.4" stroke="#9aa0a8" stroke-width="0.6" opacity="0.7"/>' % (hg1 - 0.5))
    # sling
    g.append('<path d="M3,6.5 Q20,18 %.1f,3" stroke="#2a2a26" stroke-width="1.4" fill="none" opacity="0.9"/>' % (hg0 + 2))
    return "".join(g)


def gun(s, view, kind="smg", dark="#26282c"):
    """Weapon carried at the low ready across the front (or slung on the back). Drawn in
    final sprite coordinates (outside the squashed body) so it keeps real proportions."""
    if view == "n":
        if kind != "flamer":
            s.add('<g transform="translate(118,104) rotate(-72)">%s</g>' % (
                _wp("M0,-1.2 L22,-1.2 L22,1.2 L0,1.2 Z", "#1e1f22") + _wp("M22,-1.8 L26,-1.8 L26,1.8 L22,1.8 Z", "#18191b")))
        return
    if view == "s":
        ox, oy, ang = 56, 158, -22
    else:
        ox, oy, ang = 76, 147, -5
    s.add('<g transform="translate(%.1f,%.1f) rotate(%.1f) scale(0.95)">'
          '<g opacity="0.35" transform="translate(1,2)" filter="url(#fRim)"><rect x="0" y="-6" width="75" height="14" rx="4" fill="#000"/></g>'
          '%s</g>' % (ox, oy, ang, _weapon_svg(kind)))


def gun_hands(s, view, col):
    if view == "s":
        s.circle(70, 148, 7.5, col, sw=3.2)
        s.circle(118, 122, 7.5, col, sw=3.2)
    elif view == "e":
        s.circle(104, 138, 7.5, col, sw=3.2)
        s.circle(148, 128, 7.5, col, sw=3.2)


# ---------------------------------------------------------------- roles

def look(v, role):
    rng = random.Random(hash(role) % 1000 + v * 31)
    return {
        "skin": SKIN[(v * 2 + len(role)) % len(SKIN)],
        "hair": HAIR[(v * 3 + len(role) * 2) % len(HAIR)],
        "style": [0, 1, 2, 5, 4, 3][(v + len(role)) % 6],
        "beard": [0, 0, 1, 2][(v * 3 + len(role)) % 4],
        "brows": 1 + (v + len(role)) % 3,
        "rng": rng,
    }


def person(view, lk, outfit_fn, bulk=1.0, hat=None, face_fn=None, beardable=True, armed=None, glove=None, kit=None):
    """Draws a person. outfit_fn(s, view) paints clothes over the body base; hat(s, view)
    draws head gear; face_fn replaces the default face (masks, hoods)."""
    s = S()
    shadow(s, 46 * bulk if view != "e" else 38 * bulk)
    # Body: drawn at the full design height, then squashed into a short, wide bell
    b0 = len(s.parts)
    d = outfit_fn(s, view, "base")
    outfit_fn(s, view, "detail")
    s.parts[b0:] = ['<g filter="url(#fCloth)">%s</g>' % "".join(s.parts[b0:])]
    if not NO_ARMS:
        arms(s, view, lk["skin"], hands=armed is None, glove=glove)
    outline(s, d)
    if armed and not NO_ARMS:
        gun_hands(s, view, glove or lk["skin"])
    s.parts[b0:] = ['<g transform="translate(0,%.1f) scale(1,%.3f) translate(0,%.1f)">%s</g>'
                    % (G, BODY_SY, -G, "".join(s.parts[b0:]))]
    if kit:
        kit(s, view)
    if armed:
        gun(s, view, armed)
    # head: drawn at design size, then enlarged and set down onto the shoulders
    h0 = len(s.parts)
    hcid = head(s, view, lk["skin"])
    if face_fn:
        face_fn(s, view, hcid)
    else:
        hair(s, view, lk["style"], lk["hair"], hcid)
        if beardable:
            beard(s, view, lk["beard"], lk["hair"])
        face(s, view, brows=lk["brows"], glasses=lk.get("glasses", False))
    head_outline(s, view)
    if hat:
        hat(s, view)
    cx, cy, _r = HEAD[view]
    s.parts[h0:] = ['<g transform="translate(%.1f,%.1f) scale(%.3f) translate(%.1f,%.1f)">%s</g>'
                    % (cx, HEAD_Y, HEAD_K, -cx, -cy, "".join(s.parts[h0:]))]
    return s


def coverall(col, lower=None, bulk=1.0, collar=None, zip_=True):
    """Generic outfit painter: returns the body path on 'base'."""
    def fn(s, view, stage):
        if stage == "base":
            d, _ = body(s, view, col, bulk, lower)
            fn.d = d
            return d
        if collar and view == "s":
            s.path("M80,70 L96,90 L112,70", collar, sw=IL)
        elif collar and view == "e":
            s.path("M98,66 L112,72 L102,82 Z", collar, sw=IL)
        if zip_ and view == "s":
            s.line("M96,90 L96,170", shade(col, 0.7), 2.2, 0.8)
        return fn.d
    return fn


def dclass(v, view):
    lk = look(v, "dclass")
    orange = "#e07a2a"

    def outfit(s, view, stage):
        if stage == "base":
            d, _ = body(s, view, orange)
            outfit.d = d
            return d
        if view == "s":
            s.path("M80,66 L96,90 L112,66 Z", "#e9e4da", sw=IL)                       # undershirt
            s.add('<path d="M82,66 L96,86 L110,66" fill="none" stroke="#1b1432" stroke-width="4" opacity="0.25" filter="url(#fRim)"/>')
            for sx in (-1, 1):                                                         # collar flaps
                s.path("M%.1f,64 L%.1f,66 L%.1f,82 L%.1f,74 Z" % (96 + sx * 18, 96 + sx * 2, 96 + sx * 6, 96 + sx * 22),
                       shade(orange, 1.08), sw=2.2)
            s.line("M96,90 L96,172", shade(orange, 0.62), 2.6, 0.9)                   # zip
            s.line("M96,90 L96,172", "#ffe0b0", 0.8, 0.5)
            s.rect(93, 90, 6, 9, "#c8c8c4", rx=1.5, sw=1.6)                           # zip pull
            s.rect(64, 96, 22, 18, shade(orange, 0.95), rx=2, sw=2)                   # chest pocket
            s.add('<rect x="66" y="98" width="18" height="14" rx="1.5" fill="none" stroke="#000" stroke-width="1" '
                  'stroke-dasharray="2 2" opacity="0.35"/>')
            s.rect(100, 98, 26, 13, "#f3ead6", rx=2)
            s.add('<rect x="101" y="99" width="24" height="4" fill="#fff" opacity="0.4"/>')
            s.text(113, 108, "D-%d" % (10 + v * 7), 8.5, INK)
            s.line("M58,160 L134,160", shade(orange, 0.72), 2.0, 0.5)
        elif view == "n":
            s.text(96, 136, "D", 44, shade(orange, 0.72))
        else:
            s.path("M99,66 L112,73 L103,82 Z", shade(orange, 0.82), sw=IL)
            s.rect(108, 100, 12, 12, "#f3ead6", rx=2)
        return outfit.d
    lk["style"] = [3, 0, 3, 1][v]
    return person(view, lk, outfit)


def researcher(v, view):
    lk = look(v, "researcher")
    lk["glasses"] = v in (0, 2)
    coat = "#eeece6"
    shirt = ["#7ea6c9", "#c98e8e", "#93b089", "#d6c27a"][v]
    tie = ["#3b4f7a", "#7a2f36", "#2f3f2f", "#5b3b6b"][v]

    def outfit(s, view, stage):
        if stage == "base":
            d, cid = body(s, view, coat)
            outfit.d = d
            if view == "s":
                s.group(cid, ['<path d="M80,64 L96,104 L112,64 Z" fill="%s"/>' % shirt,
                              '<path d="M93,78 L96,74 L99,78 L98,100 L96,104 L94,100 Z" fill="%s"/>' % tie])
            return d
        if view == "s":
            for sx in (-1, 1):
                # lapel: a folded-back flap with a soft shadow under its edge
                s.add('<path d="M%.1f,66 L%.1f,118 L%.1f,172" fill="none" stroke="#1b1432" stroke-width="6" opacity="0.18" '
                      'filter="url(#fRim)"/>' % (96 + sx * 14, 96 + sx * 2, 96 + sx * 4))
                s.path("M%.1f,64 L%.1f,66 L%.1f,104 L%.1f,96 Z" % (96 + sx * 20, 96 + sx * 15, 96 + sx * 5, 96 + sx * 14),
                       shade(coat, 1.0), sw=2.0)
            s.line("M80,66 L92,118 L90,172", INK, IL, 0.8)
            s.line("M112,66 L100,118 L102,172", INK, IL, 0.8)
            for y in (126, 144, 162):
                s.circle(104, y, 2.4, "#d8d6d0", stroke=INK, sw=1.2)
            s.rect(110, 132, 16, 14, shade(coat, 0.92), rx=2, sw=2)
            s.rect(70, 104, 13, 17, "#ffffff", rx=2, sw=2)                 # ID badge
            s.rect(72, 107, 9, 5, "#6aa0c8", rx=1, sw=0)
            s.line("M77,104 L84,72", "#b03a3a", 2.2)
            s.line("M114,128 L116,122", "#2a5ab0", 2.2)
        elif view == "n":
            s.line("M96,120 L96,176", INK, IL, 0.6)
            s.line("M74,92 Q96,98 118,92", INK, IL, 0.4)
        else:
            s.path("M98,66 L110,72 L103,90 Z", shirt, sw=IL)
            s.line("M110,72 L106,176", INK, IL, 0.7)
        return outfit.d
    return person(view, lk, outfit)


def janitor(v, view):
    lk = look(v, "janitor")
    col = ["#5f7a92", "#5a7f86", "#6a7690", "#5f7a92"][v]

    def outfit(s, view, stage):
        if stage == "base":
            d, _ = body(s, view, col)
            outfit.d = d
            return d
        belt_y = 134
        hw = half_at(view, belt_y)
        cx = 96
        s.path("M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" % (cx - hw + 1, belt_y, cx + hw - 1, belt_y,
                                                                   cx + hw - 1, belt_y + 7, cx - hw + 1, belt_y + 7),
               "#3b3530", sw=IL)
        if view == "s":
            s.path("M82,70 L96,84 L110,70", shade(col, 0.8), sw=IL)
            s.rect(104, 96, 20, 10, "#f1ede2", rx=2, sw=2)
            s.line("M108,101 L120,101", "#4a6a8a", 2)
            s.rect(64, 136, 14, 14, "#4b4038", rx=2, sw=2.2)
            s.rect(84, 92, 14, 16, shade(col, 0.9), rx=2, sw=2)
        elif view == "e":
            s.rect(84, 138, 12, 14, "#4b4038", rx=2, sw=2.2)
        return outfit.d

    def cap(s, view):
        if v % 2:
            return
        cx, cy, r = HEAD[view]
        c = "#3d5a78"
        if view == "e":
            s.path("M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f L%.1f,%.1f Z" % (cx - r - 1, cy - 4, r + 1, r + 1, cx + r + 1, cy - 4,
                                                                             cx + r + 14, cy - 2), c)
        else:
            s.path("M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f Z" % (cx - r - 1, cy - 4, r + 1, r + 1, cx + r + 1, cy - 4), c)
            if view == "s":
                s.path("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (cx - r + 2, cy - 5, cx, cy + 2, cx + r - 2, cy - 5,
                                                                                    cx, cy - 1, cx - r + 2, cy - 5), shade(c, 0.8), sw=3)
    return person(view, lk, outfit, hat=cap)


def engineer(v, view):
    lk = look(v, "engineer")
    suit = "#34465e"
    vest = "#f08a24"

    def outfit(s, view, stage):
        if stage == "base":
            d, cid = body(s, view, suit)
            outfit.d = d
            hw = 30 if view != "e" else 26
            vx = 96 if view != "e" else 98
            s.group(cid, ['<rect x="%.1f" y="60" width="%.1f" height="84" fill="%s"/>' % (vx - hw - 20, 2 * hw + 40, vest),
                          '<rect x="0" y="104" width="192" height="7" fill="#d9e0e4"/>',
                          '<rect x="0" y="124" width="192" height="7" fill="#d9e0e4"/>',
                          '<rect x="0" y="104" width="192" height="2.2" fill="#ffffff" opacity="0.8"/>',
                          '<rect x="0" y="124" width="192" height="2.2" fill="#ffffff" opacity="0.8"/>',
                          '<rect x="0" y="110" width="192" height="1.2" fill="#000" opacity="0.25"/>',
                          '<rect x="0" y="130" width="192" height="1.2" fill="#000" opacity="0.25"/>',
                          '<rect x="0" y="144" width="192" height="40" fill="%s"/>' % suit])
            if view == "s":
                s.group(cid, ['<rect x="93" y="60" width="6" height="84" fill="%s"/>' % shade(vest, 0.8)])
            return d
        s.line("M50,144 L142,144", INK, IL, 0.6)
        if view == "s":
            s.rect(108, 146, 16, 14, "#6b5034", rx=2, sw=2.2)
            s.rect(68, 146, 12, 16, "#6b5034", rx=2, sw=2.2)
            s.line("M74,146 L74,136", "#9aa0a6", 3)
        elif view == "e":
            s.rect(84, 146, 14, 14, "#6b5034", rx=2, sw=2.2)
        return outfit.d

    def hardhat(s, view):
        cx, cy, r = HEAD[view]
        c = "#f2c230"
        if view == "e":
            dd = "M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" % (cx - r - 2, cy - 3, r + 2, r + 3, cx + r + 2, cy - 3,
                                                                                 cx + r + 12, cy - 1, cx - r - 6, cy - 1)
            s.path(dd, c)
            gloss(s, dd)
        else:
            dd = "M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f Z" % (cx - r - 3, cy - 3, r + 3, r + 4, cx + r + 3, cy - 3)
            s.path(dd, c)
            gloss(s, dd)
            s.path("M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" % (cx - r - 7, cy - 4, cx + r + 7, cy - 4, cx + r + 5, cy + 1,
                                                                       cx - r - 5, cy + 1), shade(c, 0.85), sw=3.5)
            s.line("M%.1f,%.1f L%.1f,%.1f" % (cx, cy - r - 3, cx, cy - 5), shade(c, 0.7), 3)
    return person(view, lk, outfit, hat=hardhat)


def doctor(v, view):
    lk = look(v, "doctor")
    scrub = ["#4fa3a0", "#5d8fc4", "#4fa3a0", "#6fa86f"][v]

    def outfit(s, view, stage):
        if stage == "base":
            d, _ = body(s, view, scrub)
            outfit.d = d
            return d
        if view == "s":
            s.path("M82,68 L96,90 L110,68", shade(scrub, 0.78), sw=IL)
            s.rect(104, 100, 16, 14, shade(scrub, 0.9), rx=2, sw=2)
            s.line("M108,100 L108,94", "#2a5ab0", 2.2)
            s.line("M113,100 L113,95", "#d23a3a", 2.2)
            # stethoscope around the neck
            s.line("M78,72 Q74,100 84,112", "#5a5f66", 3.2)
            s.line("M114,72 Q118,96 106,108", "#5a5f66", 3.2)
            s.circle(84, 114, 4.5, "#aeb4ba", sw=2)
        elif view == "e":
            s.line("M100,68 Q112,90 106,104", "#5a5f66", 3.2)
            s.circle(106, 106, 4.2, "#aeb4ba", sw=2)
        return outfit.d

    def mask_face(s, view, hcid):
        hair(s, view, lk["style"], lk["hair"], hcid)
        face(s, view, brows=lk["brows"])
        if v in (1, 3) and view != "n":
            cx, cy, r = HEAD[view]
            if view == "s":
                s.add('<g clip-path="url(#%s)"><path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" '
                      'fill="#bfe0ea" stroke="%s" stroke-width="2"/></g>' % (hcid, cx - r, cy + 9, cx, cy + 6, cx + r, cy + 9,
                                                                             cx + r, cy + r, cx, cy + r + 4, cx - r, cy + r, INK))
            else:
                s.add('<g clip-path="url(#%s)"><path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" fill="#bfe0ea" '
                      'stroke="%s" stroke-width="2"/></g>' % (hcid, cx, cy + 9, cx + r + 2, cy + 8, cx + r + 2, cy + r, cx, cy + r, INK))

    def cap(s, view):
        if v not in (0, 2):
            return
        cx, cy, r = HEAD[view]
        s.path("M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (cx - r - 1, cy - 2, r + 1, r + 2, cx + r + 1, cy - 2,
                                                                                cx, cy - 7, cx - r - 1, cy - 2), shade(scrub, 1.08), sw=3.5)
    return person(view, lk, outfit, hat=cap, face_fn=mask_face)


def employee(v, view):
    """Ethics Committee delegate: dark suit, white shirt, tie."""
    lk = look(v, "employee")
    suit = ["#363a46", "#2e3a52", "#4a4440", "#3a3a3e"][v]
    tie = ["#8a2a2a", "#c9a23a", "#2a5a8a", "#6a2a6a"][v]

    def outfit(s, view, stage):
        if stage == "base":
            d, cid = body(s, view, suit)
            outfit.d = d
            if view == "s":
                s.group(cid, ['<path d="M82,64 L96,100 L110,64 Z" fill="#f4f2ee"/>',
                              '<path d="M93,74 L96,70 L99,74 L98,96 L96,100 L94,96 Z" fill="%s"/>' % tie])
            return d
        if view == "s":
            s.line("M82,66 L94,112", INK, IL, 0.8)
            s.line("M110,66 L98,112", INK, IL, 0.8)
            s.circle(96, 124, 2.2, "#c9c9c9", sw=0)
            s.circle(96, 138, 2.2, "#c9c9c9", sw=0)
            s.path("M108,82 L118,80 L117,86 Z", "#f4f2ee", sw=1.6)            # pocket square
            s.rect(70, 98, 10, 12, "#f4f2ee", rx=1, sw=1.8)                    # ethics badge
            s.circle(75, 104, 2.6, "#7a6ac9", sw=0)
        elif view == "e":
            s.path("M99,66 L110,72 L102,86 Z", "#f4f2ee", sw=IL)
        return outfit.d
    return person(view, lk, outfit)


def guard(v, view):
    lk = look(v, "guard")
    uni = "#5c6672"
    vest = "#2a2d33"
    return _armed(v, view, lk, uni, vest, "#2c3036", "visor", "#4e4636", "#e0c040", "smg", None, "SECURITY")


# ---------------------------------------------------------------- armed units (guards and MTF)

# ---------------------------------------------------------------- tactical materials

def camo_svg(kind, seed, base):
    """Camouflage / fabric pattern over the whole body (clipped by the caller)."""
    rng = random.Random(seed)
    out = []
    if kind == "digital":
        # pixel camouflage: little squares in two tones, in clusters
        cols = [shade(base, 0.62), shade(base, 1.38)]
        for _ in range(26):
            cx, cy = rng.uniform(40, 152), rng.uniform(60, 182)
            col = rng.choice(cols)
            for _ in range(rng.randint(4, 9)):
                out.append('<rect x="%.1f" y="%.1f" width="4" height="4" fill="%s"/>'
                           % (cx + rng.randint(-3, 3) * 4, cy + rng.randint(-2, 2) * 4, col))
    elif kind == "woodland":
        # soft-edged blobs in three tones
        for col, n in ((shade(base, 0.62), 9), (shade(base, 1.35), 7), ("#3a3226", 5)):
            for _ in range(n):
                cx, cy = rng.uniform(40, 152), rng.uniform(60, 182)
                pts = []
                for k in range(7):
                    a = k / 7 * 6.283
                    rr = rng.uniform(6, 13)
                    pts.append((cx + math.cos(a) * rr * 1.5, cy + math.sin(a) * rr))
                dd = "M%.1f,%.1f " % pts[0] + " ".join("Q%.1f,%.1f %.1f,%.1f" % (
                    pts[k][0], pts[k][1], (pts[k][0] + pts[(k + 1) % 7][0]) / 2, (pts[k][1] + pts[(k + 1) % 7][1]) / 2)
                    for k in range(7)) + " Z"
                out.append('<path d="%s" fill="%s"/>' % (dd, col))
    if kind in ("ripstop", "digital", "woodland", "matte"):
        # ripstop grid woven into the fabric
        op = 0.16 if kind != "matte" else 0.1
        out.append('<rect x="0" y="0" width="192" height="192" fill="url(#pRip)" opacity="%.2f"/>' % op)
    elif kind == "vinyl":
        # rubberised hazmat suit: broad glossy streaks and creases
        out.append('<path d="M60,70 Q70,120 62,180" stroke="#fffbe0" stroke-width="10" opacity="0.35" fill="none" filter="url(#fSoft2)"/>')
        out.append('<path d="M74,72 Q80,110 76,140" stroke="#ffffff" stroke-width="3" opacity="0.5" fill="none" filter="url(#fRim)"/>')
        for y0 in (118, 150, 168):
            out.append('<path d="M%.1f,%.1f q14,-6 28,0 q14,6 28,0" stroke="#5a4a10" stroke-width="2" opacity="0.35" fill="none" '
                       'filter="url(#fRim)"/>' % (rng.uniform(52, 76), y0))
    elif kind == "foil":
        # aluminised cloth: vertical metallic bands with sharp glints
        for k in range(12):
            x = 44 + k * 9 + rng.uniform(-2, 2)
            out.append('<rect x="%.1f" y="60" width="%.1f" height="80" fill="%s" opacity="%.2f"/>'
                       % (x, rng.uniform(3, 7), rng.choice(["#ffffff", "#7a7e86"]), rng.uniform(0.15, 0.4)))
        out.append('<path d="M66,74 L70,128" stroke="#ffffff" stroke-width="2.4" opacity="0.8" filter="url(#fRim)"/>')
    return out


def vest_svg(view, vest, heavy, bulk, seed, plates=False):
    """Plate carrier: cordura texture, MOLLE webbing rows with stitched loops, plate edge."""
    vw = (26 if view != "e" else 21) * bulk
    vx = 96 if view != "e" else 99
    yb = 136 if not heavy else 146
    vd = "M%.1f,64 L%.1f,64 L%.1f,%.1f L%.1f,%.1f Z" % (vx - vw, vx + vw, vx + vw + 4, yb, vx - vw - 4, yb)
    out = ['<path d="%s" fill="%s"/>' % (vd, vest),
           '<path d="%s" fill="url(#pCord)" opacity="0.5"/>' % vd]
    strap = shade(vest, 0.7)
    lite = shade(vest, 1.35)
    rows = range(96, yb - 4, 9) if view != "n" else range(84, yb - 4, 9)
    if CLEAN or FLAT:
        rows = list(rows)[:2]
    if SIMPLE:
        rows = []
    for y in rows:
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="4.2" fill="%s"/>' % (vx - vw + 2, y, 2 * vw - 4, strap))
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="0.9" fill="%s" opacity="0.7"/>' % (vx - vw + 2, y, 2 * vw - 4, lite))
        for x in (range(int(vx - vw + 6), int(vx + vw - 4), 7) if not (CLEAN or FLAT) else ()):
            out.append('<rect x="%d" y="%.1f" width="1.2" height="4.2" fill="#000" opacity="0.45"/>' % (x, y))
    # carrier edge and shoulder straps
    out.append('<path d="%s" fill="none" stroke="%s" stroke-width="3" opacity="0.9"/>' % (vd, shade(vest, 0.55)))
    if view != "e":
        for sx in (-1, 1):
            out.append('<path d="M%.1f,58 L%.1f,82" stroke="%s" stroke-width="8"/>' % (vx + sx * (vw - 8), vx + sx * (vw - 6), strap))
            out.append('<path d="M%.1f,58 L%.1f,82" stroke="%s" stroke-width="1" opacity="0.6"/>' % (vx + sx * (vw - 11), vx + sx * (vw - 9), lite))
    if plates and view != "n":
        for k in range(3):
            y = 100 + k * 15
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="12" rx="3" fill="%s" stroke="#000" stroke-opacity="0.45" '
                       'stroke-width="1.4"/>' % (vx - vw + 6, y, 2 * vw - 12, shade(vest, 1.12)))
            out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="1.6" fill="#fff" opacity="0.25"/>' % (vx - vw + 7, y + 1, 2 * vw - 14))
    return out


def pouches(s, view, vest, heavy, bulk):
    """Magazine pouches with flaps, buckles and stitching (front view)."""
    if SIMPLE:
        return
    vx = 96
    if view == "s" and not heavy:
        for k in range(3):
            x = vx - 22 + k * 15
            s.rect(x, 108, 13, 17, shade(vest, 1.12), rx=2, sw=1.8)
            s.add('<rect x="%.1f" y="109.5" width="10" height="14" rx="1.5" fill="url(#pCord)" opacity="0.5"/>' % (x + 1.5))
            s.rect(x - 0.5, 106, 14, 7, shade(vest, 1.3), rx=2, sw=1.8)                     # flap
            s.rect(x + 4.5, 110, 4, 4, "#14161a", rx=1, sw=0)                               # buckle
            s.add('<rect x="%.1f" y="107" width="12" height="5" rx="1.5" fill="none" stroke="#000" stroke-width="0.8" '
                  'stroke-dasharray="1.5 1.5" opacity="0.5"/>' % x)
            s.rect(x + 2.5, 102, 3, 5, "#3a3c40", rx=0.5, sw=0)                             # magazine tops
            s.rect(x + 7.5, 102, 3, 5, "#3a3c40", rx=0.5, sw=0)
    elif view == "e" and not heavy:
        s.rect(106, 106, 14, 18, shade(vest, 1.12), rx=2, sw=1.8)
        s.rect(105.5, 104, 15, 7, shade(vest, 1.3), rx=2, sw=1.8)


# ---------------------------------------------------------------- load-bearing equipment
# Drawn in final sprite coordinates (not squashed with the body): torso visible from about
# y=110 (under the chin) to the feet at G.

def hw_final(view, y, bulk=1.0):
    """Half width of the (squashed) body at final height y."""
    return half_at(view, G - (G - y) / BODY_SY, bulk) * (1.0 if view != "e" else 1.0)


def item(s, d, fill, edge="#1c1c1e", shadow=True, side=False):
    """A piece of kit: soft contact shadow, fill, top-lit shading, thin dark edge."""
    if shadow:
        s.add('<path d="%s" fill="#000" opacity="0.38" transform="translate(1.2,2.0)" filter="url(#fRim)"/>' % d)
    s.add('<path d="%s" fill="%s"/>' % (d, fill))
    s.add('<path d="%s" fill="url(#%s)"/>' % (d, "gItemS" if side else "gItem"))
    s.add('<path d="%s" fill="none" stroke="%s" stroke-width="1.2" stroke-linejoin="round"/>' % (d, edge))


def rr(x0, y0, x1, y1, r=2.5):
    """Rounded rectangle path."""
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    return ("M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f "
            "L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1,
                                                   x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0, x0 + r, y0))


def trap(x0t, x1t, x0b, x1b, y0, y1, r=3):
    """Rounded trapezoid (wider at the bottom)."""
    return ("M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f "
            "L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (x0t + r, y0, x1t - r, y0, x1t, y0, x1t + 0.3, y0 + r, x1b, y1 - r, x1b, y1,
                                                   x1b - r, y1, x0b + r, y1, x0b, y1, x0b, y1 - r, x0t - 0.3, y0 + r, x0t, y0, x0t + r, y0))


def name_tape(s, x0, y0, x1, y1, text, col="#c8c4b8"):
    s.add('<path d="%s" fill="%s" stroke="#1c1c1e" stroke-width="0.8"/>' % (rr(x0, y0, x1, y1, 1), col))
    if text:
        s.add('<text x="%.1f" y="%.1f" font-family="DejaVu Sans" font-weight="bold" font-size="%.1f" text-anchor="middle" '
              'fill="#2a2a2a">%s</text>' % ((x0 + x1) / 2, y1 - 1.3, (y1 - y0) * 0.78, text))


def belt_kit(s, view, belt="#2a2926", holster=True, bulk=1.0):
    y0, y1 = 156.5, 163.0
    cx = 96 if view != "e" else 99
    if view == "e":
        item(s, rr(cx - hw_final(view, y0, bulk) + 1, y0, cx + hw_final(view, y0, bulk) - 1, y1, 2), belt)
        if holster:
            item(s, rr(cx - 2, 154, cx + 7, 174, 2.5), "#232325")                 # thigh holster
            item(s, "M%.1f,150 L%.1f,150 L%.1f,156 L%.1f,156 Z" % (cx - 1, cx + 6, cx + 6, cx + 1), "#1a1a1c", shadow=False)
        item(s, rr(cx - 18, 158, cx - 8, 169, 2.5), shade(belt, 1.15))             # pouch at the back
        return
    hw = hw_final(view, y0, bulk)
    item(s, rr(cx - hw + 1, y0, cx + hw - 1, y1, 2), belt)
    s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#fff" stroke-width="0.6" opacity="0.25"/>' % (cx - hw + 3, y0 + 1.2, cx + hw - 3, y0 + 1.2))
    if view == "s":
        item(s, rr(cx - 4.5, y0 - 0.5, cx + 4.5, y1 + 0.5, 1.2), "#6f7378", shadow=False)   # cobra buckle
        s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#2a2a2c" stroke-width="1"/>' % (cx, y0 + 1, cx, y1 - 1))
        if holster:
            item(s, rr(cx + 22, 158, cx + 31, 176, 2.5), "#232325")                 # holster on the right hip
            item(s, "M%.1f,151 L%.1f,151 L%.1f,159 L%.1f,159 Z" % (cx + 24, cx + 30, cx + 30, cx + 25), "#1a1a1c", shadow=False)
        item(s, rr(cx - 31, 159, cx - 21, 171, 3), shade(belt, 1.18))             # dump pouch
        s.add('<path d="M%.1f,162 L%.1f,162" stroke="#000" stroke-width="0.8" opacity="0.4"/>' % (cx - 30, cx - 22))
    else:
        for x in (cx - 18, cx + 8):
            item(s, rr(x, 158, x + 10, 169, 2.5), shade(belt, 1.15))


def carrier(s, view, vest, heavy, bulk, tag, patch):
    """Plate carrier with cummerbund, placard with name tape, triple magazine pouch,
    radio, tourniquet; heavier units add shoulder armour and a groin plate."""
    cx = 96 if view != "e" else 99
    top, bot = 108.0, 156.0 + (3 if heavy else 0)
    lite, dark = shade(vest, 1.18), shade(vest, 0.8)
    if view == "s":
        # cummerbund wrapping round the sides
        y0, y1 = 124.0, 152.0
        cb = "M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" % (cx - hw_final(view, y0, bulk) + 0.5, y0, cx + hw_final(view, y0, bulk) - 0.5, y0,
                                                               cx + hw_final(view, y1, bulk) - 0.5, y1, cx - hw_final(view, y1, bulk) + 0.5, y1)
        item(s, cb, dark)
        for y in (132, 142):
            s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="%s" stroke-width="2.2" opacity="0.8"/>'
                  % (cx - hw_final(view, y, bulk) + 2, y, cx + hw_final(view, y, bulk) - 2, y, shade(vest, 0.6)))
        # shoulder straps (padded) between the chin and the plate
        for sx in (-1, 1):
            item(s, trap(cx + sx * 20 - 4, cx + sx * 20 + 4, cx + sx * 19 - 4.5, cx + sx * 19 + 4.5, 102, 114, 2).replace("--", "-"),
                 vest, shadow=False)
        # front plate bag
        wt, wb = 19 * bulk, 22 * bulk
        item(s, trap(cx - wt, cx + wt, cx - wb, cx + wb, top, bot, 4), vest)
        if heavy:
            # segmented armour over the plate
            for k, y in enumerate((116, 128, 140)):
                item(s, rr(cx - wt + 3, y, cx + wt - 3, y + 10.5, 2.5), shade(vest, 1.1))
        else:
            # placard: admin panel with name tape, then a triple magazine pouch
            item(s, rr(cx - 15, 115, cx + 15, 129, 2), lite)
            name_tape(s, cx - 12, 117.2, cx + 12, 122.6, tag)
            s.add('<path d="M%.1f,125.5 L%.1f,125.5" stroke="#000" stroke-width="0.7" opacity="0.35"/>' % (cx - 13, cx + 13))
            for k in range(3):
                x0 = cx - 17 + k * 11.6
                for mx in (x0 + 2.2, x0 + 5.6):                           # magazine baseplates
                    s.add('<path d="%s" fill="#2c2d2f" stroke="#141416" stroke-width="0.8"/>' % rr(mx, 130.5, mx + 3.2, 135.5, 0.8))
                item(s, rr(x0, 133, x0 + 10.6, 150, 1.8), lite)
                s.add('<path d="M%.1f,137 L%.1f,137" stroke="#000" stroke-width="1.6" opacity="0.35"/>' % (x0 + 0.8, x0 + 9.8))
                s.add('<path d="M%.1f,136 L%.1f,136" stroke="#fff" stroke-width="0.6" opacity="0.35"/>' % (x0 + 0.8, x0 + 9.8))
        # radio on the left of the cummerbund, antenna and push-to-talk cable
        rx = cx - hw_final(view, 128, bulk) + 1
        item(s, rr(rx, 124, rx + 8, 143, 2), "#2b2c2e")
        s.add('<path d="M%.1f,124 L%.1f,103" stroke="#18181a" stroke-width="1.6" stroke-linecap="round"/>' % (rx + 5, rx + 3))
        s.add('<circle cx="%.1f" cy="103" r="1.3" fill="#18181a"/>' % (rx + 3))
        s.add('<path d="M%.1f,130 Q%.1f,124 %.1f,116" stroke="#18181a" stroke-width="1" fill="none"/>' % (rx + 8, cx - 10, cx - 13))
        item(s, rr(cx - 15, 113, cx - 10, 118, 1.2), "#2b2c2e", shadow=False)       # PTT button
        # tourniquet on the right strap
        item(s, rr(cx + 15, 110, cx + 22, 119, 1.5), "#b03028", shadow=False)
        s.add('<path d="M%.1f,113 L%.1f,113 M%.1f,116 L%.1f,116" stroke="#151515" stroke-width="1.2"/>' % (cx + 15, cx + 22, cx + 15, cx + 22))
        if heavy:
            for sx in (-1, 1):                                                # deltoid armour
                d = ("M%.1f,106 Q%.1f,104 %.1f,112 L%.1f,128 Q%.1f,130 %.1f,126 L%.1f,110 Z"
                     % (cx + sx * 20, cx + sx * 34, cx + sx * 36, cx + sx * 37, cx + sx * 31, cx + sx * 27, cx + sx * 22))
                item(s, d, shade(vest, 1.08))
                s.add('<path d="M%.1f,113 Q%.1f,111 %.1f,116" stroke="#000" stroke-width="0.8" fill="none" opacity="0.4"/>'
                      % (cx + sx * 24, cx + sx * 31, cx + sx * 35))
            item(s, trap(cx - 9, cx + 9, cx - 6, cx + 6, 162, 176, 3), shade(vest, 1.05))   # groin plate
        # unit patch on the shoulder
        px = cx - 31 * bulk
        item(s, rr(px - 3.5, 112, px + 3.5, 118, 1), patch, shadow=False)
    elif view == "e":
        # side: cummerbund band, front plate edge with pouches sticking out, back panel
        y0, y1 = 124.0, 152.0
        item(s, "M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" % (cx - hw_final(view, y0, bulk) + 0.5, y0, cx + hw_final(view, y0, bulk) - 0.5, y0,
                                                                  cx + hw_final(view, y1, bulk) - 0.5, y1, cx - hw_final(view, y1, bulk) + 0.5, y1), dark, side=True)
        fx = cx + hw_final(view, 130, bulk) - 2
        item(s, rr(fx - 4, top + 2, fx + 2, bot, 2), vest, side=True)              # front plate edge
        if not heavy:
            item(s, rr(fx + 1, 131, fx + 7, 150, 1.8), lite, side=True)            # mag pouches in profile
            s.add('<path d="%s" fill="#2c2d2f" stroke="#141416" stroke-width="0.8"/>' % rr(fx + 2, 128, fx + 6, 132, 0.8))
        bx = cx - hw_final(view, 130, bulk) + 2
        item(s, rr(bx - 3, top + 4, bx + 3, bot - 2, 2), vest, side=True)          # back plate edge
        item(s, rr(cx - 6, 124, cx + 2, 142, 2), "#2b2c2e")                         # radio
        s.add('<path d="M%.1f,124 L%.1f,104" stroke="#18181a" stroke-width="1.6" stroke-linecap="round"/>' % (cx - 3, cx - 5))
        if heavy:
            item(s, "M%.1f,106 Q%.1f,104 %.1f,114 L%.1f,128 Q%.1f,130 %.1f,126 L%.1f,110 Z"
                 % (cx - 8, cx + 6, cx + 10, cx + 9, cx + 3, cx - 3, cx - 8), shade(vest, 1.08))
            item(s, rr(cx - 3.5, 113, cx + 3.5, 119, 1), patch, shadow=False)
        else:
            item(s, rr(cx - 3.5, 112, cx + 3.5, 118, 1), patch, shadow=False)
    else:
        # back: plate bag, drag handle, hydration carrier, IR patch
        y0, y1 = 124.0, 152.0
        item(s, "M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" % (cx - hw_final(view, y0, bulk) + 0.5, y0, cx + hw_final(view, y0, bulk) - 0.5, y0,
                                                                  cx + hw_final(view, y1, bulk) - 0.5, y1, cx - hw_final(view, y1, bulk) + 0.5, y1), dark)
        wt, wb = 20 * bulk, 23 * bulk
        item(s, trap(cx - wt, cx + wt, cx - wb, cx + wb, top - 2, bot, 4), vest)
        s.add('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="%s" stroke-width="2.6" fill="none"/>' % (cx - 6, top - 1, cx, top - 6, cx + 6, top - 1, shade(vest, 0.6)))
        item(s, rr(cx - 13, 118, cx + 13, 150, 4), lite)                           # hydration carrier
        s.add('<path d="M%.1f,121 L%.1f,147" stroke="#000" stroke-width="0.8" opacity="0.4"/>' % (cx + 9, cx + 9))
        if tag:
            name_tape(s, cx - 10, 124, cx + 10, 129.5, tag)
        item(s, rr(cx - 4, 134, cx + 4, 140, 1), "#7a7e84", shadow=False)              # IR identification square
        if heavy:
            for sx in (-1, 1):
                item(s, "M%.1f,106 Q%.1f,104 %.1f,112 L%.1f,128 Q%.1f,130 %.1f,126 L%.1f,110 Z"
                     % (cx + sx * 20, cx + sx * 34, cx + sx * 36, cx + sx * 37, cx + sx * 31, cx + sx * 27, cx + sx * 22), shade(vest, 1.08))


def reflect_band(s, view, y, bulk=1.0, h=6.0):
    """Firefighter reflective trim: yellow / silver / yellow band across the coat."""
    cx = 96 if view != "e" else 99
    x0, x1 = cx - hw_final(view, y + h, bulk) + 0.6, cx + hw_final(view, y + h, bulk) - 0.6
    x0t, x1t = cx - hw_final(view, y, bulk) + 0.6, cx + hw_final(view, y, bulk) - 0.6
    d = "M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" % (x0t, y, x1t, y, x1, y + h, x0, y + h)
    s.add('<path d="%s" fill="#d8e238"/>' % d)
    s.add('<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" fill="#c8ccd2"/>'
          % (x0t + 0.3, y + h * 0.3, x1t - 0.3, y + h * 0.3, x1 - 0.3, y + h * 0.7, x0 + 0.3, y + h * 0.7))
    s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#ffffff" stroke-width="0.8" opacity="0.8"/>' % (x0t + 1, y + h * 0.36, x1t - 1, y + h * 0.36))
    s.add('<path d="%s" fill="none" stroke="#1c1c1e" stroke-width="0.8" opacity="0.7"/>' % d)


def cylinder(s, x0, y0, x1, y1, col, valve="#c03024"):
    """Upright gas cylinder: rounded shoulders, cylinder shading, label, valve and gauge."""
    d = rr(x0, y0, x1, y1, (x1 - x0) / 2)
    s.add('<path d="%s" fill="#000" opacity="0.4" transform="translate(1.2,2)" filter="url(#fRim)"/>' % d)
    s.add('<path d="%s" fill="%s"/>' % (d, col))
    cc = s.clip(d)
    s.add('<g clip-path="url(#%s)"><rect x="%.1f" y="%.1f" width="%.1f" height="5" fill="#e8e4da" opacity="0.9"/>'
          '<rect x="%.1f" y="%.1f" width="%.1f" height="1.2" fill="#c03024"/><path d="%s" fill="url(#gCan)"/></g>'
          % (cc, x0, (y0 + y1) / 2, x1 - x0, x0, (y0 + y1) / 2 + 1.8, x1 - x0, d))
    s.add('<path d="%s" fill="none" stroke="#121214" stroke-width="1.1"/>' % d)
    cx = (x0 + x1) / 2
    item(s, rr(cx - 2.5, y0 - 4, cx + 2.5, y0 + 1, 1), "#9aa0a6", shadow=False)       # neck
    item(s, rr(cx - 4, y0 - 7, cx + 4, y0 - 3.5, 1.5), valve, shadow=False)          # hand wheel


def turnout(s, view, patch, tag):
    """Epsilon-9 turnout coat (charcoal, reflective trim, storm flap with clasps) and the
    breathing / fuel rig: harness with chest strap and buckles, twin cylinders on a
    backplate with valves, pressure gauge and hoses."""
    cx = 96 if view != "e" else 99
    if view == "s":
        reflect_band(s, view, 134)
        reflect_band(s, view, 167, h=5.5)
        # storm flap with clasps
        item(s, rr(cx - 3.2, 108, cx + 3.2, 176, 1.5), "#33363b", shadow=False)
        for y in (118, 128, 146, 158):
            item(s, rr(cx - 2.4, y, cx + 2.4, y + 3.4, 0.8), "#9aa0a6", shadow=False)
        # harness: padded shoulder straps, chest strap, waist buckles, pressure gauge
        for sx in (-1, 1):
            d = "M%.1f,104 L%.1f,104 L%.1f,160 L%.1f,160 Z" % (cx + sx * 9, cx + sx * 16, cx + sx * 17, cx + sx * 10)
            item(s, d, "#1d1e21")
            s.add('<path d="M%.1f,106 L%.1f,158" stroke="#c8ccd2" stroke-width="1.2" opacity="0.9"/>' % (cx + sx * 13, cx + sx * 13.5))
        item(s, rr(cx - 14, 125, cx + 14, 129, 1), "#1d1e21")
        item(s, rr(cx - 3, 123.5, cx + 3, 130.5, 1), "#7a7e84", shadow=False)
        s.circle(cx + 14, 142, 4.2, "#e6e8ea", stroke="#121214", sw=1.1)              # gauge
        s.line("M%.1f,%.1f L%.1f,%.1f" % (cx + 14, 142, cx + 15.8, 140), "#c03024", 0.9)
        s.add('<path d="M%.1f,146 Q%.1f,152 %.1f,156" stroke="#1c1c1e" stroke-width="1.6" fill="none"/>' % (cx + 14, cx + 18, cx + 16))
        item(s, rr(cx - 33, 110, cx - 26, 116, 1), patch, shadow=False)
    elif view == "e":
        reflect_band(s, view, 134)
        reflect_band(s, view, 167, h=5.5)
        bx = cx - hw_final(view, 120) - 9
        cylinder(s, bx, 108, bx + 11, 156, "#3a3e44")                                 # cylinders behind
        item(s, "M%.1f,104 L%.1f,104 L%.1f,158 L%.1f,158 Z" % (cx - 4, cx + 3, cx + 4, cx - 3), "#1d1e21")
        s.add('<path d="M%.1f,106 L%.1f,156" stroke="#c8ccd2" stroke-width="1.2" opacity="0.9"/>' % (cx - 0.5, cx + 0.5))
        item(s, rr(cx - 3.5, 112, cx + 3.5, 118, 1), patch, shadow=False)
    else:
        reflect_band(s, view, 134)
        reflect_band(s, view, 167, h=5.5)
        item(s, rr(cx - 19, 104, cx + 19, 162, 4), "#2a2b2e")                        # backplate
        for x in (cx - 9, cx + 9):
            cylinder(s, x - 7, 112, x + 7, 160, "#3a3e44")
        s.add('<path d="M%.1f,108 Q%.1f,100 %.1f,104" stroke="#1c1c1e" stroke-width="2.2" fill="none"/>' % (cx - 9, cx, cx + 9))
        if tag:
            name_tape(s, cx - 12, 165.5, cx + 12, 171, tag, col="#d8e238")


def _armed(v, view, lk, uni, vest, helm, head_kind, lens, patch, weapon, glove, tag, lower=None, heavy=False,
           novest=False, tanks=False, bottle=False, fabric="ripstop", helm_fabric=None):
    bulk = 1.08 if heavy else 1.0
    seed = 7 + v * 5 + len(tag or "x") * 13

    def outfit(s, view, stage):
        if stage == "base":
            under = camo_svg(fabric, seed + {"s": 0, "n": 1, "e": 2}[view], uni)
            if lower:
                under.append('<rect x="0" y="132" width="192" height="80" fill="%s"/>' % lower)
                under.append('<rect x="0" y="132" width="192" height="80" fill="url(#pRip)" opacity="0.12"/>')
            d, cid = body(s, view, uni, bulk, None, split=132, under=under)
            outfit.d = d
            return d
        if False:
            pass
        if bottle and view == "s":
            # hazmat: storm flap and a biohazard mark
            s.rect(92, 72, 9, 92, shade(uni, 0.9), rx=3, sw=2)
            for k in range(3):
                import math
                a = -math.pi / 2 + k * 2 * math.pi / 3
                s.circle(118 + math.cos(a) * 5, 100 + math.sin(a) * 5, 5.2, "none", stroke=INK, sw=2.2)
            s.circle(118, 100, 2.4, INK, sw=0)
        if bottle:
            for sx in ((-1, 1) if view != "e" else (0,)):
                x = 96 + sx * 34 if view != "e" else 104
                s.line("M%.1f,140 L%.1f,140" % (x - 8, x + 8), "#2a2a2a", 5, 0.9)
            s.line("M%.1f,168 L%.1f,168" % (54 if view != "e" else 64, 138 if view != "e" else 130), "#2a2a2a", 6, 0.8)
        # shoulder patch / pauldrons (units with a carrier get theirs from carrier())
        if not novest or tanks:
            pass
        elif view != "e":
            if heavy:
                for sx in (-1, 1):
                    s.path("M%.1f,70 Q%.1f,66 %.1f,80 Q%.1f,96 %.1f,96 Q%.1f,86 %.1f,70 Z" % (
                        96 + sx * 18, 96 + sx * 40, 96 + sx * 44, 96 + sx * 42, 96 + sx * 30, 96 + sx * 24, 96 + sx * 18),
                        shade(vest, 1.1), sw=3.2)
            px = 96 - 30 if view == "s" else 96 + 30
            s.rect(px - 5, 80, 10, 8, patch, rx=1.5, sw=1.8)
        else:
            s.rect(95, 80, 9, 8, patch, rx=1.5, sw=1.8)
        if tanks and view == "n" and False:
            for x in (82, 110):
                s.rect(x - 12, 74, 24, 76, "#c8402a", rx=11, sw=3)
                s.line("M%.1f,84 L%.1f,136" % (x - 5, x - 5), "#ffd0c0", 3, 0.55)
                s.circle(x, 74, 5, "#b8bcc2", sw=2.2)
            s.line("M110,150 Q124,166 138,150", "#2a2a2c", 4)
        if tanks and view == "s" and False:
            s.line("M80,68 L80,134", "#4a3e30", 5, 0.9)
            s.line("M112,68 L112,134", "#4a3e30", 5, 0.9)
        if tanks and view == "e" and False:
            s.rect(66, 76, 18, 68, "#c8402a", rx=8, sw=3)
        if bottle and view == "n":
            s.rect(84, 74, 24, 70, "#8ea2b4", rx=11, sw=3)
            s.circle(96, 74, 5, "#3a3a3c", sw=2.2)
        if bottle and view == "e":
            s.rect(68, 80, 16, 56, "#8ea2b4", rx=7, sw=3)
        return outfit.d

    def headgear(s, view, hcid):
        cx, cy, r = HEAD[view]
        if head_kind in ("hazmat", "fire"):
            # hood over the whole head
            s.add('<g clip-path="url(#%s)"><rect x="0" y="0" width="192" height="120" fill="%s"/>'
                  '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="url(#%s)"/></g>' % (hcid, helm, cx, cy, r, "gGloss" if head_kind == "fire" else "gSphere"))
            if view == "n":
                return
            if head_kind == "hazmat":
                wx = cx if view == "s" else cx + 9
                s.ellipse(wx, cy + 1, 17 if view == "s" else 12, 15, "#bfe0e6", sw=3)
                s.add('<g clip-path="url(#%s)"></g>' % hcid)
                s.circle(wx - (6 if view == "s" else -4), cy - 1, 2.6, INK, sw=0)
                if view == "s":
                    s.circle(wx + 6, cy - 1, 2.6, INK, sw=0)
                s.ellipse(wx, cy + 13, 7, 5, "#2c2c2e", sw=1.8)
                for gx in ((wx - 9, wx + 9) if view == "s" else (wx + 8,)):
                    s.circle(gx, cy + 15, 4.2, "#5d6066", sw=1.8)
                s.path("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (wx - 8, cy - 10, wx - 4, cy - 13, wx + 2, cy - 12), "none",
                       stroke="#ffffff", sw=2.2)
            else:
                wx = cx if view == "s" else cx + 10
                s.rect(wx - (12 if view == "s" else 8), cy - 4, 24 if view == "s" else 15, 11, lens, rx=4, sw=2)
                s.add('<rect x="%.1f" y="%.1f" width="%.1f" height="11" rx="4" fill="url(#gVisor)"/>'
                      % (wx - (12 if view == "s" else 8), cy - 4, 24 if view == "s" else 15))
            return
        if head_kind == "blind":
            s.add('<g clip-path="url(#%s)"><rect x="0" y="0" width="192" height="120" fill="%s"/>'
                  '<rect x="0" y="%.1f" width="192" height="12" fill="%s"/></g>' % (hcid, helm, cy - 6, patch))
            if view != "n":
                for x in ((cx - 8.5, cx + 8.5) if view == "s" else (cx + 14,)):
                    s.circle(x, cy, 4.0, lens, sw=1.6)
            return
        # helmet over hair; lower face shows
        face(s, view, brows=0)
        if head_kind == "shield":
            pass
    def rubber(s, d):
        """Moulded rubber facepiece: fill, sheen, edge shading, thin specular rim."""
        s.add('<path d="%s" fill="#000" opacity="0.4" transform="translate(1.2,2)" filter="url(#fRim)"/>' % d)
        s.add('<path d="%s" fill="#202124"/>' % d)
        s.add('<path d="%s" fill="url(#gRubber)"/>' % d)
        s.add('<path d="%s" fill="none" stroke="#0c0c0e" stroke-width="1.3" stroke-linejoin="round"/>' % d)

    def lens_glass(s, d, tint, see_face, eyes):
        """Lens: face (or opaque gold) behind, tint, sky reflection, two curved glints."""
        if see_face:
            s.add('<path d="%s" fill="%s"/>' % (d, lk["skin"]))
            for ex, ey in eyes:
                s.circle(ex, ey, 2.1, "#211c1e", sw=0)
            s.add('<path d="%s" fill="%s" opacity="0.38"/>' % (d, tint))
        else:
            s.add('<path d="%s" fill="%s"/>' % (d, tint))
        lc = s.clip(d)
        x0, y0 = eyes[0][0] - 8, eyes[0][1] - 9
        s.add('<g clip-path="url(#%s)"><path d="%s" fill="url(#gVisor)"/>'
              '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" fill="#ffffff" opacity="0.32"/>'
              '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#ffffff" stroke-width="1.3" fill="none" opacity="0.9"/>'
              '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#ffffff" stroke-width="0.7" fill="none" opacity="0.55"/></g>'
              % (lc, d, x0, y0 + 2, x0 + 8, y0 - 2, x0 + 22, y0 + 1, x0 + 20, y0 + 5, x0 + 8, y0 + 3, x0 + 2, y0 + 7,
                 x0 + 2, y0 + 5, x0 + 6, y0 + 1, x0 + 13, y0 + 0.5, x0 + 16, y0 + 14, x0 + 20, y0 + 12, x0 + 22, y0 + 7))

    def bezel(s, d):
        """Hard plastic frame round the lens with clamp screws."""
        s.add('<path d="%s" fill="none" stroke="#2e3034" stroke-width="3.2" stroke-linejoin="round"/>' % d)
        s.add('<path d="%s" fill="none" stroke="#5a5e64" stroke-width="0.8" stroke-linejoin="round" opacity="0.8" '
              'transform="translate(-0.4,-0.6)"/>' % d)
        s.add('<path d="%s" fill="none" stroke="#0c0c0e" stroke-width="1" stroke-linejoin="round"/>' % d)

    def screw(s, x, y):
        s.circle(x, y, 1.6, "#8d9298", stroke="#1a1a1c", sw=0.8)
        s.line("M%.1f,%.1f L%.1f,%.1f" % (x - 0.9, y, x + 0.9, y), "#3a3a3c", 0.6)

    def canister(s, x0, y0, x1, y1, col):
        """Filter canister: cylinder shading, knurled grip ring, label band, rim."""
        d = rr(x0, y0, x1, y1, 2.6)
        s.add('<path d="%s" fill="#000" opacity="0.4" transform="translate(1,1.6)" filter="url(#fRim)"/>' % d)
        s.add('<path d="%s" fill="%s"/>' % (d, col))
        cc = s.clip(d)
        knurl = "".join('<rect x="%.1f" y="%.1f" width="0.8" height="3.2" fill="#000" opacity="0.45"/>' % (x0 + 0.6 + k * 1.6, y1 - 4)
                        for k in range(int((x1 - x0) / 1.6)))
        s.add('<g clip-path="url(#%s)"><rect x="%.1f" y="%.1f" width="%.1f" height="2.6" fill="#d8c060" opacity="0.8"/>%s'
              '<path d="%s" fill="url(#gCan)"/></g>' % (cc, x0, y0 + 3.4, x1 - x0, knurl, d))
        s.add('<path d="%s" fill="none" stroke="#0c0c0e" stroke-width="1.1"/>' % d)
        s.line("M%.1f,%.1f L%.1f,%.1f" % (x0 + 1, y0 + 1, x1 - 1, y0 + 1), "#ffffff", 0.7, 0.4)

    def hose(s, d):
        """Corrugated breathing hose."""
        s.add('<path d="%s" stroke="#000" stroke-width="5" fill="none" opacity="0.35" transform="translate(1,1.5)" filter="url(#fRim)"/>' % d)
        s.add('<path d="%s" stroke="#1f2022" stroke-width="4.4" fill="none" stroke-linecap="round"/>' % d)
        s.add('<path d="%s" stroke="#5e6268" stroke-width="3" fill="none" stroke-dasharray="1 1.6"/>' % d)
        s.add('<path d="%s" stroke="#ffffff" stroke-width="0.7" fill="none" opacity="0.35" transform="translate(-0.8,-0.8)"/>' % d)

    def fire_mask(s, view):
        """Epsilon-9: firefighting breathing apparatus under a heat shield. A panoramic
        facepiece (smoked lens with heads-up LEDs) with a chrome-ringed regulator, purge
        button and ribbed supply hose, a voice amplifier on the cheek, and a gold flip-down
        heat-reflective visor hinged on the helmet."""
        cx, cy, r = HEAD[view]
        strap = "#1a1b1d"
        gold = lens
        if view == "n":
            for d in ("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx - r + 2, cy + 3, cx, cy - 4, cx + r - 2, cy + 3),
                      "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx - r + 3, cy + 9, cx, cy + 6, cx + r - 3, cy + 9),
                      "M%.1f,%.1f L%.1f,%.1f" % (cx, cy - 4, cx, cy + 7)):
                s.line(d, strap, 2.8)
                s.line(d, "#4a4c50", 0.7, 0.6)
            item(s, rr(cx - 4, cy - 1, cx + 4, cy + 5, 1.5), "#2a2b2e", shadow=False)
            return
        if view == "s":
            for sx in (-1, 1):
                for d in ("M%.1f,%.1f L%.1f,%.1f" % (cx + sx * 15, cy - 6, cx + sx * (r - 1), cy - 4),
                          "M%.1f,%.1f L%.1f,%.1f" % (cx + sx * 16, cy + 12, cx + sx * (r - 1), cy + 10)):
                    s.line(d, strap, 2.6)
                    s.line(d, "#4a4c50", 0.6, 0.6)
            face_ = ("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z"
                     % (cx - 17, cy - 2, cx - 16, cy - 13, cx, cy - 13, cx + 16, cy - 13, cx + 17, cy - 2,
                        cx + 16, cy + 22, cx, cy + 24, cx - 16, cy + 22, cx - 17, cy - 2))
            rubber(s, face_)
            # panoramic lens: wide at the eyes, narrowing to the chin
            lens_d = ("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z"
                      % (cx - 14, cy - 2, cx - 13.5, cy - 11, cx, cy - 11, cx + 13.5, cy - 11, cx + 14, cy - 2,
                         cx + 11, cy + 12, cx, cy + 13, cx - 11, cy + 12, cx - 14, cy - 2))
            lens_glass(s, lens_d, "#7c8c94", True, [(cx - 6, cy + 1), (cx + 6, cy + 1)])
            bezel(s, lens_d)
            for x, y in ((cx - 14.3, cy - 1), (cx + 14.3, cy - 1), (cx - 10, cy + 11.5), (cx + 10, cy + 11.5)):
                screw(s, x, y)
            # regulator: chrome ring, red purge button, supply hose
            hose(s, "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx + 2, cy + 25, cx + 9, cy + 33, cx + 22, cy + 35))
            item(s, rr(cx - 7, cy + 13, cx + 7, cy + 26, 4), "#2a2b2e")
            s.circle(cx, cy + 19.5, 4.6, "#c4c8ce", stroke="#121214", sw=1)
            s.circle(cx, cy + 19.5, 3.2, "#3a3c40", sw=0)
            s.circle(cx - 1.3, cy + 18.2, 1.0, "#ffffff", sw=0, op=0.8)
            item(s, rr(cx - 2, cy + 23.5, cx + 2, cy + 26.5, 1), "#c43828", shadow=False)
            if E9_STYLE == "clear":
                return
            # gold flip-down heat visor, hinged on the helmet sides
            vd = ("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z"
                  % (cx - r + 2, cy - 6, cx, cy - 10, cx + r - 2, cy - 6, cx + r - 1, cy + 1, cx + r - 5, cy + 3,
                     cx + 8, cy + 4, cx, cy + 4.5, cx - r + 5, cy + 3, cx - r + 1, cy + 1, cx - r + 2, cy - 6))
            s.add('<path d="%s" fill="#000" opacity="0.4" transform="translate(1,2)" filter="url(#fRim)"/>' % vd)
            s.add('<path d="%s" fill="%s"/>' % (vd, gold))
            vc = s.clip(vd)
            s.add('<g clip-path="url(#%s)"><path d="%s" fill="url(#gVisor)"/>'
                  '<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" fill="#fff8e0" opacity="0.5"/>'
                  '<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" fill="#fff8e0" opacity="0.25"/>'
                  '<rect x="0" y="%.1f" width="192" height="1.6" fill="#7a5a10" opacity="0.6"/></g>'
                  % (vc, vd, cx - 15, cy - 9, cx - 8, cy - 9, cx - 13, cy + 5, cx - 20, cy + 5,
                     cx - 5, cy - 9, cx - 2, cy - 9, cx - 7, cy + 5, cx - 10, cy + 5, cy + 2.6))
            s.add('<path d="%s" fill="none" stroke="#3a2a08" stroke-width="1.2"/>' % vd)
            for sx in (-1, 1):
                item(s, "M%.1f,%.1f a3,3 0 1,0 6,0 a3,3 0 1,0 -6,0" % (cx + sx * (r - 1) - 3, cy - 4), "#2c2d30", shadow=False)
                screw(s, cx + sx * (r - 1), cy - 4)
        else:
            s.line("M%.1f,%.1f L%.1f,%.1f" % (cx + 5, cy - 6, cx - 6, cy - 5), strap, 2.6)
            s.line("M%.1f,%.1f L%.1f,%.1f" % (cx + 5, cy + 12, cx - 8, cy + 10), strap, 2.6)
            face_ = ("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z"
                     % (cx + 4, cy - 10, cx + 16, cy - 14, cx + r + 4, cy - 4, cx + r + 6, cy + 12, cx + r + 4, cy + 22,
                        cx + 16, cy + 24, cx + 4, cy + 19, cx + 4, cy - 10))
            rubber(s, face_)
            lens_d = ("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z"
                      % (cx + 10, cy - 9, cx + r + 2, cy - 10, cx + r + 3, cy - 1, cx + r + 3, cy + 9, cx + r - 2, cy + 13, cx + 11, cy + 11))
            lens_glass(s, lens_d, "#7c8c94", True, [(cx + 18, cy + 1)])
            bezel(s, lens_d)
            screw(s, cx + 10.5, cy + 1)
            hose(s, "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx + 20, cy + 25, cx + 10, cy + 33, cx - 8, cy + 35))
            item(s, rr(cx + 14, cy + 13, cx + r + 4, cy + 26, 4), "#2a2b2e")
            s.circle(cx + r - 2, cy + 19.5, 3.8, "#c4c8ce", stroke="#121214", sw=1)
            s.circle(cx + r - 2, cy + 19.5, 2.4, "#3a3c40", sw=0)
            vd = ("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z"
                  % (cx - 2, cy - 8, cx + r + 2, cy - 11, cx + r + 6, cy - 2, cx + r + 5, cy + 4, cx + 10, cy + 5, cx - 2, cy - 8))
            s.add('<path d="%s" fill="%s"/>' % (vd, gold))
            s.add('<path d="%s" fill="url(#gVisor)"/><path d="%s" fill="none" stroke="#3a2a08" stroke-width="1.2"/>' % (vd, vd))
            s.line("M%.1f,%.1f L%.1f,%.1f" % (cx + 8, cy - 7, cx + r, cy - 7.5), "#fff8e0", 1.2, 0.8)
            item(s, "M%.1f,%.1f a3,3 0 1,0 6,0 a3,3 0 1,0 -6,0" % (cx - 3, cy - 4), "#2c2d30", shadow=False)
            screw(s, cx, cy - 4)

    def gas_mask(s, view):
        """Modern full-face respirator: moulded rubber facepiece with ridges and an inner
        seal, panoramic lens in a screwed frame, head harness. Beta-7: side filter and
        voice emitter; Epsilon-9: breathing regulator with a ribbed hose to the tanks and
        a gold heat-reflective lens."""
        cx, cy, r = HEAD[view]
        fire = head_kind == "fire"
        strap = "#1a1b1d"
        if view == "n":
            for d in ("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx - r + 2, cy + 2, cx, cy - 10, cx + r - 2, cy + 2),
                      "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx - r + 3, cy + 8, cx, cy + 4, cx + r - 3, cy + 8)):
                s.line(d, strap, 2.8)
                s.line(d, "#4a4c50", 0.7, 0.6)
            item(s, rr(cx - 5, cy - 3, cx + 5, cy + 5, 2), "#202124", shadow=False)
            for x in (cx - 2.5, cx + 2.5):
                screw(s, x, cy + 1)
            return
        if view == "s":
            for sx in (-1, 1):
                for d in ("M%.1f,%.1f L%.1f,%.1f" % (cx + sx * 14, cy - 6, cx + sx * 20, cy - 18),
                          "M%.1f,%.1f L%.1f,%.1f" % (cx + sx * 16, cy + 10, cx + sx * (r - 1), cy + 8)):
                    s.line(d, strap, 2.6)
                    s.line(d, "#4a4c50", 0.6, 0.6)
                item(s, rr(cx + sx * 16 - 2, cy + 7, cx + sx * 16 + 2, cy + 12, 1), "#6a6e74", shadow=False)   # buckle
            face_ = ("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z"
                     % (cx - 16, cy - 3, cx - 15, cy - 12, cx, cy - 12, cx + 15, cy - 12, cx + 16, cy - 3,
                        cx + 15, cy + 20, cx, cy + 22, cx - 15, cy + 20, cx - 16, cy - 3))
            rubber(s, face_)
            # moulded ridges on the cheeks and the inner seal line round the edge
            for sx in (-1, 1):
                s.line("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx + sx * 13, cy + 8, cx + sx * 12, cy + 15, cx + sx * 6, cy + 19), "#000", 1.0, 0.55)
                s.line("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx + sx * 12.4, cy + 7.4, cx + sx * 11.4, cy + 14.4, cx + sx * 5.6, cy + 18.4), "#6a6e74", 0.6, 0.5)
            s.line("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx - 15, cy - 4, cx - 14, cy - 11, cx, cy - 11), "#8a8e94", 0.8, 0.6)   # top rim light
            lens_d = ("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z"
                      % (cx - 13, cy - 3, cx - 12, cy - 10, cx, cy - 10, cx + 12, cy - 10, cx + 13, cy - 3,
                         cx + 12, cy + 8, cx + 3, cy + 7, cx - 3, cy + 7, cx - 12, cy + 8))
            lens_glass(s, lens_d, lens, not fire, [(cx - 6, cy - 1), (cx + 6, cy - 1)])
            bezel(s, lens_d)
            for x, y in ((cx - 13.4, cy - 1), (cx + 13.4, cy - 1), (cx, cy - 10.6)):
                screw(s, x, y)
            if fire:
                hose(s, "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx + 3, cy + 20, cx + 10, cy + 30, cx + 22, cy + 34))
                item(s, rr(cx - 6.5, cy + 9.5, cx + 6.5, cy + 21.5, 3.5), "#36383c")
                for k in range(3):
                    s.line("M%.1f,%.1f L%.1f,%.1f" % (cx - 5, cy + 12 + k * 3, cx + 5, cy + 12 + k * 3), "#16161a", 0.9, 0.8)
                s.circle(cx, cy + 15.5, 2.6, "#9aa0a6", stroke="#121214", sw=1)
                s.circle(cx - 0.7, cy + 14.8, 0.8, "#ffffff", sw=0, op=0.8)
            else:
                # voice emitter: metal ring, grille
                s.circle(cx, cy + 14, 5.2, "#4b4e54", stroke="#0c0c0e", sw=1.1)
                s.circle(cx, cy + 14, 3.6, "#24262a", stroke="#7a7e84", sw=0.7)
                for gx, gy in ((-1.4, -1.2), (1.4, -1.2), (0, 0.4), (-1.4, 1.8), (1.4, 1.8)):
                    s.circle(cx + gx, cy + 14 + gy, 0.55, "#8a8e94", sw=0)
                s.add('<g transform="rotate(-20 %.1f %.1f)">' % (cx - 15, cy + 13))
                item(s, rr(cx - 16, cy + 11, cx - 12.5, cy + 16, 1), "#2a2b2e", shadow=False)   # port
                canister(s, cx - 25, cy + 7.5, cx - 15, cy + 19.5, "#5a5d4a")
                for k in range(3):
                    s.circle(cx - 23.5 + k * 3.2, cy + 15, 0.6, "#1a1a14", sw=0)
                s.add('</g>')
        else:
            for d in ("M%.1f,%.1f L%.1f,%.1f" % (cx + 4, cy - 6, cx - 4, cy - 16),
                      "M%.1f,%.1f L%.1f,%.1f" % (cx + 4, cy + 12, cx - 10, cy + 9)):
                s.line(d, strap, 2.6)
                s.line(d, "#4a4c50", 0.6, 0.6)
            face_ = ("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z"
                     % (cx + 4, cy - 10, cx + 16, cy - 13, cx + r + 4, cy - 4, cx + r + 5, cy + 10, cx + r + 3, cy + 20,
                        cx + 16, cy + 22, cx + 4, cy + 18, cx + 4, cy - 10))
            rubber(s, face_)
            s.line("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx + 7, cy + 9, cx + 9, cy + 17, cx + 16, cy + 19), "#000", 1.0, 0.55)
            lens_d = rr(cx + 11, cy - 9, cx + r + 3, cy + 7, 5)
            lens_glass(s, lens_d, lens, not fire, [(cx + 17, cy - 1)])
            bezel(s, lens_d)
            screw(s, cx + 11.4, cy - 1)
            if fire:
                hose(s, "M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx + 18, cy + 21, cx + 10, cy + 30, cx - 8, cy + 34))
                item(s, rr(cx + 15, cy + 10, cx + r + 3, cy + 21, 3.5), "#36383c")
                for k in range(3):
                    s.line("M%.1f,%.1f L%.1f,%.1f" % (cx + 16.5, cy + 12.5 + k * 3, cx + r + 1.5, cy + 12.5 + k * 3), "#16161a", 0.9, 0.8)
            else:
                canister(s, cx + 5, cy + 9, cx + 17, cy + 20, "#5a5d4a")
                s.circle(cx + r - 2, cy + 14, 4.4, "#4b4e54", stroke="#0c0c0e", sw=1.1)
                s.circle(cx + r - 2, cy + 14, 2.8, "#24262a", stroke="#7a7e84", sw=0.7)

    def fire_helmet(s, view):
        """Modern firefighting helmet: glossy rounded shell that comes down over the ears,
        a reflective band, a raised crest, a side-mounted torch and a neck curtain."""
        cx, cy, r = HEAD[view]
        shell = "#1f2023"
        if view == "e":
            d = ("M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Z"
                 % (cx - r - 3, cy + 8, r + 3, r + 3, cx + r + 2, cy - 4, cx + r + 4, cy - 2, cx + r + 1, cy - 1,
                    cx + 6, cy - 6, cx - 4, cy + 2, cx - 6, cy + 10, cx - r - 3, cy + 8))
            curtain = "M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" % (cx - r - 3, cy + 6, cx - 8, cy + 8, cx - 10, cy + 22, cx - r - 4, cy + 20)
        else:
            d = ("M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Z"
                 % (cx - r - 3, cy + 4, r + 3, r + 3, cx + r + 3, cy + 4, cx + r + 2, cy + 8, cx + r - 3, cy - 4,
                    cx, cy - 7, cx - r + 3, cy - 4, cx - r - 2, cy + 8, cx - r - 3, cy + 8))
            curtain = None
        if curtain and view != "s":
            item(s, curtain, "#34363a")
        if view == "n":
            cd_ = "M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
                cx - r + 1, cy + 4, cx + r - 1, cy + 4, cx + r + 1, cy + 12, cx + r - 3, cy + 17, cx, cy + 20, cx - r + 3, cy + 17,
                cx - r - 1, cy + 12, cx - r + 1, cy + 4)
            item(s, cd_, "#34363a")
            for x in (cx - 9, cx, cx + 9):
                s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#000" stroke-width="1" opacity="0.35"/>' % (x, cy + 7, x, cy + 17))
        s.add('<path d="%s" fill="#000" opacity="0.4" transform="translate(1.2,2)" filter="url(#fRim)"/>' % d)
        s.add('<path d="%s" fill="%s"/>' % (d, shell))
        hc = s.clip(d)
        band_y = cy - 10 if view != "n" else cy - 6
        s.add('<g clip-path="url(#%s)"><rect x="0" y="%.1f" width="192" height="4.2" fill="#d8e238"/>'
              '<rect x="0" y="%.1f" width="192" height="1.6" fill="#c8ccd2"/>'
              '<path d="%s" fill="url(#gGloss)"/></g>' % (hc, band_y, band_y + 1.3, d))
        s.add('<path d="%s" fill="none" stroke="#0c0c0e" stroke-width="%.1f" stroke-linejoin="round"/>' % (d, OL - 0.6))
        # crest along the top
        if view == "e":
            s.line("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx - r + 2, cy - 14, cx - 2, cy - r - 5, cx + r - 6, cy - 16), "#3a3c40", 2.4)
        else:
            s.line("M%.1f,%.1f L%.1f,%.1f" % (cx, cy - r - 2, cx, cy - 12), "#3a3c40", 2.4)
        # torch on the left side (seen on the front and side)
        if view == "s":
            item(s, rr(cx - r - 7, cy - 6, cx - r - 1, cy + 6, 2), "#2a2b2e")
            s.circle(cx - r - 4, cy - 6.5, 2.4, "#fff6c8", stroke="#121214", sw=0.9)
            s.add('<circle cx="%.1f" cy="%.1f" r="5" fill="#fff6c8" opacity="0.25" filter="url(#fRim)"/>' % (cx - r - 4, cy - 7))
            # E-9 shield on the front
            s.add('<path d="M%.1f,%.1f L%.1f,%.1f L%.1f,%.1f L%.1f,%.1f Z" fill="%s" stroke="#121214" stroke-width="0.9"/>'
                  % (cx - 3.5, cy - 20, cx + 3.5, cy - 20, cx + 3, cy - 15, cx - 3, cy - 15, patch))
        elif view == "e":
            item(s, rr(cx - 2, cy - 2, cx + 10, cy + 4, 2), "#2a2b2e")
            s.circle(cx + 10.5, cy + 1, 2.2, "#fff6c8", stroke="#121214", sw=0.9)

    def hat(s, view):
        cx, cy, r = HEAD[view]
        if head_kind == "hazmat":
            gas_mask(s, view)
            return
        if head_kind == "fire":
            if view != "n":
                fire_mask(s, view)
            fire_helmet(s, view)
            return
        # high-cut ballistic helmet: shell over the crown, cut away above the ears,
        # a rubber edge trim along the bottom
        if view == "e":
            dd = ("M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z"
                  % (cx - r - 1.5, cy + 4, r + 2, r + 2, cx + r + 1.5, cy - 3, cx + r - 2, cy - 2, cx + 6, cy - 8,
                     cx - 4, cy - 6, cx - 8, cy + 2, cx - r + 2, cy + 6, cx - r - 1.5, cy + 4))
        else:
            dd = ("M%.1f,%.1f A%.1f,%.1f 0 0 1 %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z"
                  % (cx - r - 2, cy + 2, r + 2, r + 2, cx + r + 2, cy + 2, cx + r - 1, cy - 4, cx + r - 8, cy - 5,
                     cx, cy - 9, cx - r + 8, cy - 5, cx - r + 1, cy - 4, cx - r - 2, cy + 2))
        s.path(dd, helm)
        hcl = s.clip(dd)
        hx = []
        if helm_fabric:
            hx = camo_svg(helm_fabric, seed + 50, helm)
        s.add('<g filter="url(#fHard)"><g clip-path="url(#%s)">%s<path d="%s" fill="url(#gMatte)"/>'
              '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" fill="none" stroke="#000" stroke-width="1.2" opacity="0.4"/></g></g>'
              % (hcl, "".join(hx), dd, cx - r, cy - 4, cx, cy - 9, cx + r, cy - 4))
        s.add('<path d="%s" fill="none" stroke="#111113" stroke-width="2.4" stroke-dasharray="0 0" opacity="0.0"/>' % dd)
        s.path(dd, "none", sw=OL - 0.6)
        if view != "n":
            # rubber edge trim along the lower rim of the shell
            if view == "s":
                s.line("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (
                    cx - r - 1, cy + 1, cx - r + 1, cy - 3.5, cx - r + 8, cy - 4.2, cx, cy - 8.2, cx + r - 8, cy - 4.2,
                    cx + r - 1, cy - 3.5, cx + r + 1, cy + 1), "#141416", 2.6)
            else:
                s.line("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (
                    cx + r + 1, cy - 2.5, cx + r - 2, cy - 1.5, cx + 6, cy - 7.2, cx - 4, cy - 5.5, cx - 8, cy + 1.5), "#141416", 2.6)
        if head_kind == "blind":
            # Eta-10 marking: a white band painted round the shell
            band = s.clip(dd)
            s.add('<g clip-path="url(#%s)"><path d="M0,%.1f L192,%.1f L192,%.1f L0,%.1f Z" fill="%s"/>'
                  '<path d="M0,%.1f L192,%.1f" stroke="#000" stroke-width="0.6" opacity="0.3"/></g>'
                  % (band, cy - 17, cy - 19, cy - 13, cy - 11, patch, cy - 11, cy - 13))
        rail = shade(helm, 0.62)
        # (head space: drawn at design size, scaled 1.36 later; strokes don't scale)
        if view == "s":
            for sx in (-1, 1):
                # accessory rail along the side, ear protection cup below it
                s.add('<path d="%s" fill="%s" stroke="#141416" stroke-width="1"/>' % (
                    rr(cx + sx * (r - 1) - 2.5, cy - 11, cx + sx * (r - 1) + 2.5, cy - 1, 1), rail))
                item(s, rr(cx + sx * (r + 1) - 4.5, cy - 2, cx + sx * (r + 1) + 4.5, cy + 11, 4), "#2a2b2d", shadow=False)
                s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#fff" stroke-width="0.8" opacity="0.3"/>' % (
                    cx + sx * (r + 1) - 2.5, cy + 1, cx + sx * (r + 1) - 2.5, cy + 8))
            # NVG shroud and velcro on the front of the shell
            item(s, trap(cx - 4, cx + 4, cx - 5, cx + 5, cy - r + 4, cy - r + 10, 1.5), "#1e1f21", shadow=False)
            s.add('<path d="%s" fill="%s" opacity="0.9"/>' % (rr(cx - 8, cy - r + 0.5, cx + 8, cy - r + 3.5, 1), shade(helm, 1.25)))
        elif view == "e":
            s.add('<path d="%s" fill="%s" stroke="#141416" stroke-width="1"/>' % (rr(cx - 12, cy - 12, cx + 8, cy - 8, 1), rail))
            item(s, rr(cx - 9, cy - 4, cx + 1, cy + 11, 4.5), "#2a2b2d", shadow=False)           # ear cup
            s.add('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#2a2b2d" stroke-width="2.4"/>' % (cx - 4, cy - 4, cx - 2, cy - 12))
            item(s, trap(cx + r - 9, cx + r - 3, cx + r - 9, cx + r - 2, cy - r + 6, cy - r + 13, 1.5), "#1e1f21", shadow=False)
        if view == "n":
            s.add('<path d="%s" fill="%s"/>' % (rr(cx - 9, cy - 20, cx + 9, cy - 11, 1.5), shade(helm, 1.22)))   # velcro
            item(s, rr(cx - 3.5, cy - 26, cx + 3.5, cy - 21, 1.2), "#202224", shadow=False)                  # IR strobe
            s.circle(cx, cy - 23.5, 1.2, "#70ff90", sw=0)
            item(s, rr(cx - 6, cy - 9, cx + 6, cy - 3, 2), "#2c2c2e", shadow=False)                           # counterweight
            return
        if head_kind == "visor":
            # ballistic glasses: slim wrap-around frame, smoked lenses with a glint
            if view == "s":
                d = ("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z"
                     % (cx - 17, cy + 1, cx - 9, cy - 1, cx - 1.5, cy + 1, cx, cy + 3, cx + 1.5, cy + 1, cx + 9, cy - 1, cx + 17, cy + 1,
                        cx + 15, cy + 9, cx + 6, cy + 8.5, cx - 6, cy + 8.5, cx - 15, cy + 9))
                s.add('<path d="%s" fill="%s" opacity="0.88" stroke="#121214" stroke-width="1.4"/>' % (d, lens))
                s.add('<path d="%s" fill="url(#gVisor)"/>' % d)
                s.line("M%.1f,%.1f L%.1f,%.1f" % (cx - 14, cy + 2.5, cx - 8, cy + 1.5), "#ffffff", 1.0, 0.9)
                s.line("M%.1f,%.1f L%.1f,%.1f M%.1f,%.1f L%.1f,%.1f" % (cx - 17, cy + 1, cx - r, cy, cx + 17, cy + 1, cx + r, cy), "#121214", 1.3)
            else:
                d = "M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Z" % (cx + 6, cy + 1, cx + r + 1, cy + 0.5, cx + r + 2, cy + 8,
                                                                                 cx + r - 2, cy + 8.5, cx + 7, cy + 8)
                s.add('<path d="%s" fill="%s" opacity="0.88" stroke="#121214" stroke-width="1.4"/>' % (d, lens))
                s.add('<path d="%s" fill="url(#gVisor)"/>' % d)
                s.line("M%.1f,%.1f L%.1f,%.1f" % (cx + 6, cy + 2, cx - 6, cy + 1), "#121214", 1.3)
        elif head_kind == "goggles":
            # tactical goggles: one wide lens in a padded frame, strap round the helmet
            if view == "s":
                fr = rr(cx - 16, cy - 1, cx + 16, cy + 10, 4.5)
                item(s, fr, "#202123", shadow=False)
                ln = rr(cx - 14, cy + 0.5, cx + 14, cy + 8.5, 3.5)
                s.add('<path d="%s" fill="%s"/><path d="%s" fill="url(#gVisor)"/>' % (ln, lens, ln))
                s.add('<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="#121214" stroke-width="1.4" fill="none"/>' % (cx - 2, cy + 8.5, cx, cy + 5, cx + 2, cy + 8.5))
                s.line("M%.1f,%.1f L%.1f,%.1f" % (cx - 12, cy + 2.2, cx - 5, cy + 2.2), "#ffffff", 1.0, 0.9)
                s.line("M%.1f,%.1f L%.1f,%.1f M%.1f,%.1f L%.1f,%.1f" % (cx - 16, cy + 4, cx - r - 1, cy + 3, cx + 16, cy + 4, cx + r + 1, cy + 3), "#1a1a1c", 2.4)
            else:
                fr = rr(cx + 7, cy - 1, cx + r + 2, cy + 10, 4)
                item(s, fr, "#202123", shadow=False)
                ln = rr(cx + 10, cy + 0.5, cx + r + 1, cy + 8.5, 3)
                s.add('<path d="%s" fill="%s"/><path d="%s" fill="url(#gVisor)"/>' % (ln, lens, ln))
                s.line("M%.1f,%.1f L%.1f,%.1f" % (cx + 7, cy + 4, cx - 4, cy + 3), "#1a1a1c", 2.4)
        elif head_kind == "fire":
            if E9_STYLE == "mask":
                gas_mask(s, view)
            elif E9_STYLE == "scba":
                fire_mask(s, view)
            else:
                fire_mask(s, view)
        elif head_kind == "blind":
            # blacked-out goggles: opaque glossy lens, nothing visible through it
            if view == "s":
                fr = rr(cx - 16.5, cy - 1.5, cx + 16.5, cy + 10.5, 5)
                item(s, fr, "#1b1b1d", shadow=False)
                ln = rr(cx - 14.5, cy + 0.2, cx + 14.5, cy + 8.8, 4)
                s.add('<path d="%s" fill="#050506"/><path d="%s" fill="url(#gVisor)" opacity="0.7"/>' % (ln, ln))
                s.line("M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" % (cx - 12, cy + 2.6, cx - 4, cy + 1.6, cx + 3, cy + 2.4), "#ffffff", 1.1, 0.75)
                s.line("M%.1f,%.1f L%.1f,%.1f M%.1f,%.1f L%.1f,%.1f" % (cx - 16.5, cy + 4, cx - r - 1, cy + 3, cx + 16.5, cy + 4, cx + r + 1, cy + 3), "#1a1a1c", 2.4)
            else:
                fr = rr(cx + 7, cy - 1.5, cx + r + 2.5, cy + 10.5, 4.5)
                item(s, fr, "#1b1b1d", shadow=False)
                ln = rr(cx + 10, cy + 0.2, cx + r + 1.5, cy + 8.8, 3.5)
                s.add('<path d="%s" fill="#050506"/><path d="%s" fill="url(#gVisor)" opacity="0.7"/>' % (ln, ln))
                s.line("M%.1f,%.1f L%.1f,%.1f" % (cx + 7, cy + 4, cx - 4, cy + 3), "#1a1a1c", 2.4)
        elif head_kind == "shield":
            # clear tinted ballistic visor hinged at the helmet's sides; the face shows through
            if view == "s":
                d = "M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f Q%.1f,%.1f %.1f,%.1f Z" % (
                    cx - r + 1, cy - 2, cx + r - 1, cy - 2, cx + r - 1, cy + 16, cx + 10, cy + 21, cx - r + 1, cy + 16, cx - r + 1, cy - 2)
                s.add('<path d="%s" fill="%s" opacity="0.42" stroke="#121214" stroke-width="1.4"/>' % (d, lens))
                s.add('<path d="%s" fill="url(#gVisor)" opacity="0.8"/>' % d)
                s.line("M%.1f,%.1f L%.1f,%.1f" % (cx - r + 5, cy + 1, cx - 4, cy + 0), "#ffffff", 1.2, 0.8)
                for sx in (-1, 1):
                    s.circle(cx + sx * (r - 0.5), cy - 1, 2.4, "#3a3c40", stroke="#121214", sw=1)
            else:
                d = "M%.1f,%.1f L%.1f,%.1f Q%.1f,%.1f %.1f,%.1f L%.1f,%.1f Z" % (cx + 2, cy - 2, cx + r + 4, cy - 1, cx + r + 5, cy + 16,
                                                                                cx + r - 1, cy + 20, cx + 4, cy + 18)
                s.add('<path d="%s" fill="%s" opacity="0.42" stroke="#121214" stroke-width="1.4"/>' % (d, lens))
                s.add('<path d="%s" fill="url(#gVisor)" opacity="0.8"/>' % d)

    lk = dict(lk)
    s_hair = lk["style"]

    def face_fn(s, view, hcid):
        if head_kind in ("hazmat", "fire"):
            cx, cy, r = HEAD[view]
            col = helm if head_kind == "hazmat" else "#34363a"
            seam = shade(col, 0.7)
            if head_kind == "fire":
                # knitted flash hood: fine horizontal ribbing
                ribs = "".join('<path d="M0,%.1f L192,%.1f" stroke="#000" stroke-width="0.8" opacity="0.25"/>' % (y, y)
                               for y in range(int(cy - r), int(cy + r), 3))
                s.add('<g clip-path="url(#%s)"><rect x="0" y="0" width="192" height="120" fill="%s"/>%s'
                      '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="url(#gSphere)"/></g>' % (hcid, col, ribs, cx, cy, r))
                return
            s.add('<g clip-path="url(#%s)"><rect x="0" y="0" width="192" height="120" fill="%s"/>'
                  '<circle cx="%.1f" cy="%.1f" r="%.1f" fill="url(#gSphere)"/>'
                  '<path d="M%.1f,%.1f Q%.1f,%.1f %.1f,%.1f" stroke="%s" stroke-width="1.2" fill="none" opacity="0.8"/></g>'
                  % (hcid, col, cx, cy, r, cx, cy - r, cx + (0 if view != "e" else -6), cy, cx, cy + r, seam))
            return
        # balaclava for MTF, bare face for guards
        if head_kind != "visor":
            s.add('<g clip-path="url(#%s)"><rect x="0" y="0" width="192" height="120" fill="#2a2a2d"/></g>' % hcid)
            if view != "n":
                cx, cy, r = HEAD[view]
                wx = cx if view == "s" else cx + 12
                s.add('<g clip-path="url(#%s)"><rect x="%.1f" y="%.1f" width="%.1f" height="12" rx="5" fill="%s"/></g>'
                      % (hcid, wx - (18 if view == "s" else 10), cy - 1, 36 if view == "s" else 22, lk["skin"]))
        else:
            if view != "n":
                face(s, view)
            if view == "n":
                hair(s, view, s_hair, lk["hair"], hcid)
    def kit(s, view):
        if tanks:
            turnout(s, view, patch, tag)
        if not novest:
            carrier(s, view, vest, heavy, bulk, tag, patch)
        belt_kit(s, view, "#2a2926" if not bottle else "#1e1e1e", holster=not (tanks or bottle), bulk=bulk)

    return person(view, lk, outfit, hat=hat, face_fn=face_fn, armed=weapon, glove=glove, bulk=bulk, kit=kit)


def mtf(unit):
    cfg = {
        "mtf_e11": ("#46526a", "#23262c", "#2b2f36", "goggles", "#6e9ed0", "#e8822a", "smg", "#26262a", "E-11",
                    {"fabric": "digital", "helm_fabric": "digital"}),
        "mtf_eta10": ("#4a4a50", "#2a2a2e", "#222225", "blind", "#0c0c0e", "#eeeeea", "smg", "#202022", "ETA-10",
                      {"fabric": "matte"}),
        "mtf_b7": ("#e2bc36", "#2c2c2c", "#e2bc36", "hazmat", "#bfe0e6", "#2a2a2a", "smg", "#2a2a2a", None,
                   {"novest": True, "bottle": True, "fabric": "vinyl"}),
        "mtf_e9": ("#3b3f45", "#2c2e32", "#1f2023", "fire", "#9fb2bb", "#d64a24", "flamer", "#2a2622", "E-9",
                   {"tanks": True, "novest": True, "fabric": "matte"}),
        "mtf_n7": ("#66724a", "#4a5236", "#56603e", "shield", "#2a3228", "#b8302a", "lmg", "#2e2a24", "N-7",
                   {"heavy": True, "fabric": "woodland", "helm_fabric": "woodland"}),
    }[unit]
    uni, vest, helm, hk, lens, patch, weapon, glove, tag, extra = cfg

    def draw(v, view):
        lk = look(v, unit)
        return _armed(v, view, lk, uni, vest, helm, hk, lens, patch, weapon, glove, tag, **extra)
    return draw


ROLES = {"dclass": dclass, "researcher": researcher, "janitor": janitor, "guard": guard, "employee": employee,
         "engineer": engineer, "doctor": doctor}
for _u in ("mtf_e11", "mtf_eta10", "mtf_b7", "mtf_e9", "mtf_n7"):
    ROLES[_u] = mtf(_u)


def render(svg_text, out_png):
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as fh:
        fh.write(svg_text)
        tmp = fh.name
    subprocess.run(["rsvg-convert", tmp, "-w", str(W), "-h", str(W), "-o", out_png], check=True)
    os.unlink(tmp)


if __name__ == "__main__":
    out = OUT
    args = sys.argv[1:]
    if args and args[0] == "--out":
        out = args[1]
        args = args[2:]
    os.makedirs(out, exist_ok=True)
    for name, fn in ROLES.items():
        if args and name not in args:
            continue
        for v in range(VARIANTS):
            for view in ("s", "n", "e"):
                render(fn(v, view).svg(), os.path.join(out, "%s_%d_%s.png" % (name, v, view)))
        print("wrote", name)
