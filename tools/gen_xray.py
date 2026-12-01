#!/usr/bin/env python3
"""Renders the X-ray film layers for the medical window into assets/xray/.

    python3 tools/gen_xray.py

A front-on (AP) radiograph of a whole person, the patient's left on the viewer's
right, in the 300 x 560 coordinates of scripts/ui/xray_view.gd, rendered at R x that.
Each bone group and organ is its own layer: white, with the density in the alpha
channel, so the game adds them up like film, tints damaged organs and splits broken
bones.

How bone reads on film: the cortex (the hard outer wall) is dense and shows as two
bright lines along a shaft, thick in the middle of long bones and thin at their ends;
the marrow canal between them is darker; the ends of bones are spongy (trabecular)
bone, a fine mesh of moderate density; joints show as thin dark gaps. Flat bones
(skull, pelvis, scapula) are a thin plate with dense rims. Air (lungs, bowel gas) is
dark; muscle, organs and fat are shades of faint grey.
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "xray")
W, H = 300, 560
R = 2
yy, xx = np.mgrid[0:H * R, 0:W * R].astype(np.float32) / R + 0.5 / R


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(scale, seed):
    rng = np.random.default_rng(seed)
    small = rng.random((int(H * R / scale) + 2, int(W * R / scale) + 2)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((W * R, H * R), Image.BICUBIC)
    return np.asarray(im, np.float32) / 255.0


GRAIN = noise(1.0, 1)
MOTTLE = noise(12.0, 4)
# Trabecular bone: a fine irregular mesh
_t1 = noise(1.6, 2)
_t2 = noise(2.4, 3)
TRAB = np.clip(1 - np.abs(_t1 - 0.5) * 3.0, 0, 1) * 0.6 + np.clip(1 - np.abs(_t2 - 0.5) * 3.0, 0, 1) * 0.4


def seg(ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
    return np.hypot(xx - (ax + dx * t), yy - (ay + dy * t)), t


def ell(cx, cy, rx, ry, rot=0.0):
    """Approximate signed distance to a (rotated) ellipse."""
    c, s = np.cos(rot), np.sin(rot)
    u = (xx - cx) * c + (yy - cy) * s
    v = -(xx - cx) * s + (yy - cy) * c
    return (np.hypot(u / rx, v / ry) - 1) * min(rx, ry)


def cap(a, b, r0, r1):
    d, t = seg(a[0], a[1], b[0], b[1])
    return d - (r0 + (r1 - r0) * t)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def U(*ds, k=0.0):
    out = ds[0]
    for d in ds[1:]:
        out = smin(out, d, k) if k > 0 else np.minimum(out, d)
    return out


def poly_d(pts):
    """Signed distance (film units) to a polygon given in film coordinates."""
    img = Image.new("L", (W * R, H * R), 0)
    ImageDraw.Draw(img).polygon([(x * R, y * R) for x, y in pts], fill=255)
    m = np.asarray(img) > 127
    return (ndimage.distance_transform_edt(~m) - ndimage.distance_transform_edt(m)) / R


def polyline_d(pts, r):
    d = np.full_like(xx, 1e9)
    for a, b in zip(pts[:-1], pts[1:]):
        d = np.minimum(d, seg(a[0], a[1], b[0], b[1])[0])
    return d - r


def bone(d, wall=1.6, marrow=0.35, trab=0.0, cortex=1.0):
    """Density of a short or flat bone from its distance field."""
    inside = smooth(0.5, -0.5, d)
    depth = np.maximum(-d, 0)
    wallband = np.exp(-depth / wall) * cortex
    core = marrow * (1 - trab + trab * (0.55 + 0.9 * TRAB))
    return np.clip(inside * np.maximum(wallband, core), 0, 1)


def long_bone(d, t_along, wall_mid=2.4, wall_end=0.9, canal=0.22, ends=0.48, end_len=0.18):
    """A long bone: thick cortex and a dark canal in the shaft, spongy bone at the ends.
    t_along: 0-1 position along the bone (from seg)."""
    endness = np.maximum(smooth(end_len, 0.0, t_along), smooth(1 - end_len, 1.0, t_along))
    wall = wall_end + (wall_mid - wall_end) * (1 - endness)
    inside = smooth(0.5, -0.5, d)
    depth = np.maximum(-d, 0)
    cort = np.exp(-(depth / wall) ** 2 * 1.2)
    core = canal + (ends - canal) * endness
    core = core * (1 - 0.6 * endness + 0.6 * endness * (0.5 + TRAB))
    return np.clip(inside * np.maximum(cort * 0.95, core), 0, 1)


def edge(d, w=1.0):
    return np.exp(-(d / w) ** 2)


def save(name, dens, blur=0.45):
    dens = np.clip(dens, 0, 1)
    img = Image.fromarray((dens * 255).astype(np.uint8))
    if blur > 0:
        img = img.filter(ImageFilter.GaussianBlur(blur * R))
    a = np.asarray(img, np.float32) / 255.0
    a = np.clip(a * (0.95 + 0.1 * GRAIN), 0, 1)
    rgba = np.zeros((H * R, W * R, 4), np.uint8)
    rgba[..., :3] = 255
    rgba[..., 3] = (a * 255).astype(np.uint8)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(os.path.join(OUT, name + ".png"), optimize=True)
    print("wrote", name)


SHOULDER = 20.0                          # how far the arms sit out from the narrow original frame


def side_x(s):
    """Coordinates are written for the patient's right (viewer's left); s = -1 mirrors."""
    return lambda v: 150 - s * (150 - v)


# ---------------------------------------------------------------- soft tissue

def lung_shape(s):
    cx = 150 + s * 30
    half = np.interp(yy, [116, 128, 160, 200, 214], [5, 19, 26, 26, 16])
    d = np.maximum(np.abs(xx - cx) - half, np.maximum(116 - yy, yy - 214 + np.abs(xx - cx) * 0.25))
    if s > 0:
        d = np.maximum(d, -ell(161, 180, 17, 22))      # cardiac notch
    return d


def flesh():
    head = ell(150, 54, 37, 44)
    neck = cap((150, 90), (150, 114), 17, 19)
    tw = np.interp(yy, [106, 116, 130, 165, 215, 250, 290, 335, 348], [44, 86, 80, 70, 62, 56, 60, 62, 52])
    torso = np.maximum(np.abs(xx - 150) - tw, np.maximum(106 - yy, yy - 348))
    arms = U(*[cap((150 + s * 80, 118), (150 + s * 78, 212), 16, 11) for s in (-1, 1)],
             *[cap((150 + s * 78, 212), (150 + s * 83, 300), 11, 8) for s in (-1, 1)],
             *[ell(150 + s * 82, 320, 13, 17) for s in (-1, 1)],
             *[cap((150 + s * (78 + f * 6.5), 330), (150 + s * (77 + f * 8.0), 360), 3.4, 2.6) for s in (-1, 1) for f in (-1, 0, 1, 2)],
             *[cap((150 + s * 88, 312), (150 + s * 99, 336), 4, 3) for s in (-1, 1)])
    legs = U(*[cap((150 + s * 24, 334), (150 + s * 26, 440), 21, 12) for s in (-1, 1)],
             *[cap((150 + s * 26, 440), (150 + s * 26, 532), 13, 7) for s in (-1, 1)],
             *[cap((150 + s * 26, 532), (150 + s * 30, 556), 8, 6) for s in (-1, 1)])
    body = U(U(head, neck, k=6), U(torso, arms, k=8), legs, k=8)
    inside = smooth(2, -2, body)
    depth = np.clip(-body / 12.0, 0, 1)
    dens = inside * (0.05 + 0.1 * np.sqrt(depth)) * (0.85 + 0.3 * MOTTLE)
    # Muscle bellies and fat planes in the limbs and on the chest
    for s in (-1, 1):
        dens += 0.035 * smooth(9, 0, seg(150 + s * 22, 340, 150 + s * 25, 430)[0]) * inside
        dens += 0.03 * smooth(7, 0, seg(150 + s * 77, 130, 150 + s * 76, 200)[0]) * inside
        dens += 0.035 * smooth(10, 0, ell(150 + s * 73, 122, 14, 12)) * inside             # deltoid
        dens += 0.03 * smooth(8, 0, seg(150 + s * 25, 452, 150 + s * 26, 500)[0]) * inside
        dens += 0.03 * smooth(14, 0, ell(150 + s * 44, 136, 34, 14)) * inside           # pectorals
    # Mediastinum and below the diaphragm domes: denser
    dens += 0.06 * smooth(4, -4, np.maximum(np.abs(xx - 150) - 14, np.maximum(110 - yy, yy - 200))) * inside
    dome = np.minimum(ell(124, 218, 30, 14), ell(176, 222, 28, 12))
    below = smooth(2, -2, np.maximum(np.minimum(dome, 210 - yy), np.maximum(np.abs(xx - 150) - 62, yy - 250)))
    dens += 0.07 * below * inside
    # Abdomen: denser, with dark bowel gas loops
    abd = smooth(6, -6, ell(150, 268, 44, 34))
    gas = np.clip(np.sin((xx - 150) * 0.3 + np.sin(yy * 0.2) * 2.3) * np.sin((yy - 262) * 0.28 + np.sin(xx * 0.17) * 2.0), 0, 1)
    gas *= smooth(0.55, 0.75, noise(9, 7))
    dens += abd * (0.08 - 0.07 * gas)
    # Lungs are air: darker than the tissue round them
    for s in (-1, 1):
        dens *= 1 - 0.55 * smooth(2, -3, lung_shape(s)) * inside
    save("flesh", dens, 1.2)


def organs():
    # Brain: soft mass with faint folds
    d = ell(150, 48, 26, 28)
    folds = np.abs(np.sin(xx * 0.55 + np.sin(yy * 0.4) * 2) * np.sin(yy * 0.5 + np.sin(xx * 0.33) * 2))
    save("organ_brain", smooth(1.5, -2, d) * (0.13 + 0.07 * folds), 0.8)
    # Lungs: faint, with branching vessels from the hilum
    for name, s in (("organ_lung_r", -1), ("organ_lung_l", 1)):
        shape = lung_shape(s)
        inside = smooth(2, -2, shape)
        vessels = [np.zeros_like(xx)]
        rng = np.random.default_rng(10 + s)
        hx, hy = 150 + s * 13, 158

        def branch(x0, y0, ang, ln, w, depth):
            x1, y1 = x0 + np.cos(ang) * ln, y0 + np.sin(ang) * ln
            d_, t_ = seg(x0, y0, x1, y1)
            vessels[0] = np.maximum(vessels[0], np.exp(-(d_ / (w * (1 - 0.5 * t_))) ** 2) * (0.5 + 0.5 * w / 1.6))
            if depth > 0:
                for da in (-0.45, 0.4):
                    branch(x1, y1, ang + da + rng.uniform(-0.15, 0.15), ln * 0.68, w * 0.7, depth - 1)
        base = 0.0 if s > 0 else np.pi
        for a in (-0.95, -0.45, 0.1, 0.6, 1.05):
            branch(hx, hy, base + a * (1 if s > 0 else -1), 14, 1.6, 3)
        save(name, inside * (0.04 + 0.22 * np.clip(vessels[0], 0, 1)) + edge(shape, 1.2) * 0.07, 0.5)
    # Heart: big dense silhouette left of centre with the aortic knob above
    hd = U(ell(161, 180, 20, 24, 0.35), ell(150, 152, 9, 12), ell(140, 176, 10, 16), k=6)
    knob = ell(158, 132, 7, 6)
    save("organ_heart", smooth(1.5, -3, U(hd, knob, k=4)) * (0.3 + 0.05 * MOTTLE), 1.0)
    # Liver: dense wedge under the right diaphragm
    ld = np.maximum(ell(126, 230, 36, 20), -ell(124, 206, 32, 10))
    save("organ_liver", smooth(1.5, -3, ld) * (0.24 + 0.06 * MOTTLE), 1.0)
    # Stomach: with a gas bubble under the left diaphragm
    sd = ell(172, 236, 19, 14, 0.3)
    gas = smooth(1, -1, ell(174, 226, 11, 5))
    save("organ_stomach", smooth(1.5, -2, sd) * (0.2 - 0.17 * gas), 0.9)
    # Kidneys: beans beside the spine, the left a little higher
    kd = U(ell(128, 266, 8, 14, -0.2), ell(172, 262, 8, 14, 0.2))
    hil = U(ell(134, 266, 3, 4), ell(166, 262, 3, 4))
    save("organ_kidneys", smooth(1, -2, kd) * (0.24 - 0.12 * smooth(1, -1, hil)), 0.8)


# ---------------------------------------------------------------- skeleton

def skull():
    dens = np.zeros_like(xx)
    # Vault: thick outer table, faint diploe inside, the sagittal suture
    vault = ell(150, 46, 29, 32)
    depth = np.maximum(-vault, 0)
    inside = smooth(0.5, -0.5, vault)
    dens += inside * (0.12 + 0.75 * np.exp(-depth / 2.0) * smooth(74, 58, yy) + 0.07 * TRAB)
    sut = edge(np.abs(xx - 150 + np.sin(yy * 1.4) * 0.6), 0.5) * smooth(14, 30, yy) * smooth(48, 36, yy)
    dens -= 0.1 * sut * inside
    # Face: maxilla and zygomas
    face = ell(150, 70, 23, 17)
    dens = np.maximum(dens, smooth(2, -4, face) * (0.24 + 0.05 * TRAB))
    for sx in (-1, 1):
        zyg = polyline_d([(150 + sx * 15, 70), (150 + sx * 24, 67), (150 + sx * 30, 62)], 2.2)
        dens = np.maximum(dens, bone(zyg, 1.0, 0.4))
        # Orbits: rounded squares with dense rims; the petrous ridge crossing below
        orb = np.hypot(np.maximum(np.abs(xx - (150 + sx * 11)) - 4.0, 0), np.maximum(np.abs(yy - 57) - 3.0, 0)) - 5.0
        dens = dens * (1 - 0.55 * smooth(1, -2, orb)) + edge(orb, 1.0) * 0.55
        dens += edge(polyline_d([(150 + sx * 4, 66), (150 + sx * 14, 62), (150 + sx * 26, 60)], 0), 0.8) * 0.22
        # Maxillary sinuses: dark air under the orbits
        dens *= 1 - 0.45 * smooth(1, -2, ell(150 + sx * 11, 72, 6, 5))
    # Nasal cavity: pear-shaped, septum and turbinates
    nas = ell(150, 70, 5, 8)
    dens = dens * (1 - 0.55 * smooth(0.5, -1.5, nas)) + edge(nas, 0.9) * 0.4
    dens += smooth(0.7, 0, np.abs(xx - 150)) * smooth(1, -1, nas) * 0.35
    for sx in (-1, 1):
        dens += smooth(1, -1, ell(150 + sx * 3, 72, 1.6, 4)) * 0.12
    # Teeth with roots, upper and lower rows
    for ty, up in ((80.5, True), (85.5, False)):
        for k in range(8):
            off = (k - 3.5) * 3.0
            tx = 150 + off
            tyy = ty - abs(off) * 0.12 * (1 if up else -1)
            crown = np.maximum(np.abs(xx - tx) - 1.0, np.abs(yy - tyy) - 2.0) - 0.4
            root = cap((tx, tyy), (tx, tyy - 4.5 if up else tyy + 4.5), 0.9, 0.4)
            dens = np.maximum(dens, smooth(0.35, -0.35, crown) * (0.6 + 0.35 * np.exp(-np.maximum(-crown, 0) / 0.4)))
            dens = np.maximum(dens, smooth(0.3, -0.3, root) * 0.45)
    # Mandible: body round the lower teeth, angles, rami up to the condyles
    jaw = [(128, 54), (126, 66), (128, 82), (134, 92), (150, 97), (166, 92), (172, 82), (174, 66), (172, 54)]
    dens = np.maximum(dens, bone(polyline_d(jaw, 2.8), 0.9, 0.42))
    for sx in (-1, 1):
        dens = np.maximum(dens, bone(ell(150 + sx * 22, 52, 3, 2.4), 0.8, 0.45))
    # Cervical spine behind the jaw
    for k in range(7):
        y = 92 + k * 3.9
        cv = np.maximum(np.abs(xx - 150) - 6 - k * 0.15, np.abs(yy - y) - 1.35) - 0.5
        dens = np.maximum(dens, bone(cv, 0.6, 0.38, 0.5) * 0.85)
    save("bone_skull", dens * 0.95)


def spine():
    dens = np.zeros_like(xx)
    y = 121.0
    k = 0
    while y < 292:
        thor = y < 236
        hgt = 7.2 + k * 0.08 if thor else 10.5
        wid = (7.5 + k * 0.32) if thor else (12 + (y - 236) * 0.07)
        # Body: slightly waisted, bright endplates, spongy inside
        waist = np.clip(1 - 0.12 * (1 - ((yy - y) / (hgt * 0.5)) ** 2), 0.85, 1)
        body = np.maximum(np.abs(xx - 150) - wid * waist, np.abs(yy - y) - hgt * 0.5) - 0.8
        dens = np.maximum(dens, bone(body, 0.9, 0.3, trab=0.7))
        dens += edge(np.abs(yy - y) - hgt * 0.5 + 0.3, 0.6) * smooth(0.5, -0.5, np.abs(xx - 150) - wid) * 0.25
        for s in (-1, 1):
            # Pedicles: bright rings ("eyes")
            dens = np.maximum(dens, edge(ell(150 + s * wid * 0.62, y - hgt * 0.12, 2.0, 2.6), 0.75) * 0.65)
            # Transverse processes, bigger in the lumbar spine
            tp = cap((150 + s * wid * 0.8, y - hgt * 0.15), (150 + s * (wid + (6 if thor else 9)), y - hgt * 0.25), 1.6, 1.2)
            dens = np.maximum(dens, bone(tp, 0.7, 0.35) * 0.7)
        # Spinous process: a teardrop in the middle
        sp = ell(150, y + hgt * 0.15, 1.6, hgt * 0.32)
        dens = np.maximum(dens, edge(sp, 0.8) * 0.5 + smooth(0.5, -0.5, sp) * 0.25)
        y += hgt + (2.6 if thor else 3.4)
        k += 1
    save("bone_spine", dens)


def ribs():
    dens = np.zeros_like(xx)
    for k in range(10):
        y0 = 121 + k * 9.6
        span = 23 + 17 * np.sin(np.pi * (k + 2.0) / 13)
        drop = 11 + k * 1.2
        for s in (-1, 1):
            pts = []
            for i in range(30):
                u = i / 29
                th = -np.pi / 2 + u * (np.pi / 2 + 1.2)
                pts.append((150 + s * (6 + span * np.cos(th)), y0 + drop + drop * np.sin(th) * 0.95, u))
            d = np.full_like(xx, 1e9)
            uf = np.zeros_like(xx)
            for a, b in zip(pts[:-1], pts[1:]):
                ds, ts = seg(a[0], a[1], b[0], b[1])
                closer = ds < d
                d = np.where(closer, ds, d)
                uf = np.where(closer, a[2] + (b[2] - a[2]) * ts, uf)
            # Posterior ribs: thick and bright; anterior ribs: thin and faint
            r = 2.0 - 0.9 * smooth(0.45, 0.85, uf)
            strength = 0.85 - 0.55 * smooth(0.5, 0.85, uf)
            dens = np.maximum(dens, long_bone(d - r, np.full_like(d, 0.5), wall_mid=0.8, canal=0.25) * strength)
    # Sternum and manubrium (faint, overlapping the spine)
    st = np.maximum(np.abs(xx - 150) - 5.5 * np.interp(yy, [114, 126, 132, 196, 204], [1.8, 1.6, 1.0, 1.0, 0.4]),
                    np.maximum(114 - yy, yy - 204))
    dens = np.maximum(dens, bone(st, 1.2, 0.2) * 0.45)
    for s in (-1, 1):
        # Clavicle: an S-curve from the sternum to the acromion
        cl = polyline_d([(150 + s * 6, 113), (150 + s * 22, 108), (150 + s * 41, 106), (150 + s * 58, 110),
                         (150 + s * 68, 112)], 3.1)
        dens = np.maximum(dens, long_bone(cl, np.full_like(cl, 0.5), wall_mid=1.0, canal=0.32))
        # Scapula over the lateral ribs: thin plate, dense rims, its spine, coracoid, glenoid
        tri = np.maximum(np.maximum((150 - xx) * s + 28, (xx - 150) * s - 66 + (yy - 116) * 0.42),
                         np.maximum(114 - yy, yy - 190 + np.abs(xx - 150 - s * 46) * 0.7))
        dens = np.maximum(dens, smooth(1, -1, tri) * 0.1 + edge(tri, 1.0) * 0.32)
        spn = polyline_d([(150 + s * 32, 128), (150 + s * 51, 121), (150 + s * 68, 114)], 1.7)
        dens = np.maximum(dens, bone(spn, 0.8, 0.4) * 0.6)
        dens = np.maximum(dens, edge(ell(150 + s * 63, 122, 3.6, 7), 0.9) * 0.7)
        dens = np.maximum(dens, bone(ell(150 + s * 55, 118, 2.6, 2.2), 0.7, 0.4) * 0.6)
    save("bone_ribs", dens)


def pelvis():
    dens = np.zeros_like(xx)
    for s in (-1, 1):
        # Iliac wing: thin bone fanning up and out, thick crest, the arcuate line inside
        x = side_x(-s)
        # Iliac wing: a fan of thin bone from the sacrum out to the crest and down to the hip
        wing = poly_d([(x(133), 284), (x(124), 278), (x(110), 280), (x(98), 287), (x(92), 297), (x(95), 305),
                       (x(103), 308), (x(112), 314), (x(120), 318), (x(130), 312), (x(134), 300)])
        dens = np.maximum(dens, smooth(1, -1, wing) * (0.12 + 0.12 * TRAB) + edge(wing, 1.3) * 0.42)
        crest = polyline_d([(x(124), 278), (x(110), 280), (x(98), 287), (x(92), 297), (x(95), 305)], 1.6)
        dens = np.maximum(dens, bone(crest, 0.9, 0.5) * 0.85)
        arc = edge(ell(150 + s * 16, 312, 20, 16), 0.9) * smooth(296, 306, yy) * smooth(330, 318, yy)
        dens = np.maximum(dens, arc * 0.45 * ((xx - 150) * s > 6))
        # Acetabulum roof over the femoral head
        dens = np.maximum(dens, edge(ell(150 + s * 20, 322, 11.5, 11.5), 1.5) * smooth(326, 316, yy) * 0.85)
        # Superior and inferior pubic rami framing the obturator foramen, the ischium below
        sup = polyline_d([(x(128), 326), (x(140), 331), (x(148), 334)], 2.4)
        inf = polyline_d([(x(148), 338), (x(142), 344), (x(132), 347), (x(126), 342), (x(126), 332)], 2.2)
        dens = np.maximum(dens, long_bone(U(sup, inf, k=1.5), np.full_like(xx, 0.5), wall_mid=1.0, canal=0.3))
        dens = np.maximum(dens, bone(ell(x(129), 345, 5.5, 3.6), 1.0, 0.35, 0.5))
        # Sacroiliac joint: a thin dark gap
        dens *= 1 - 0.55 * edge(seg(150 + s * 16, 288, 150 + s * 12, 318)[0], 0.8)
    # Sacrum with its foramina in curved rows, coccyx
    sac = np.maximum(np.abs(xx - 150) - np.interp(yy, [286, 330], [21, 5]), np.maximum(286 - yy, yy - 330))
    dens = np.maximum(dens, bone(sac, 1.4, 0.3, 0.6))
    for k in range(4):
        for s in (-1, 1):
            dens *= 1 - 0.5 * smooth(1, -1, ell(150 + s * (10.5 - k * 1.8), 293 + k * 9, 2.0, 2.4))
    dens = np.maximum(dens, bone(cap((150, 331), (150, 337), 1.8, 1.0), 0.6, 0.35) * 0.7)
    save("bone_pelvis", dens)


def humerus(s):
    x0 = side_x(s)
    x = lambda v: x0(v - SHOULDER)                        # noqa: E731
    shaft = cap((x(106), 128), (x(96), 202), 5.6, 4.8)
    t = seg(x(106), 128, x(96), 202)[1]
    head = ell(x(110), 121, 10, 10.5)
    tub = ell(x(101), 122, 4.5, 5.5)
    distal = U(ell(x(89), 208, 4.5, 4), ell(x(103), 208, 4.5, 4), ell(x(96), 207, 7.5, 4.5))
    d = U(U(head, tub, k=3), shaft, distal, k=5)
    dens = long_bone(d, t, wall_mid=2.6, ends=0.5)
    dens *= 1 - 0.4 * smooth(1, -1, ell(x(96), 202, 3, 3))            # olecranon fossa
    return dens


def forearm(s):
    x0 = side_x(s)
    x = lambda v: x0(v - SHOULDER)                        # noqa: E731
    ul_d = U(cap((x(100), 216), (x(94), 296), 4.6, 2.8), ell(x(100), 214, 5, 4), k=3)
    ul_t = seg(x(100), 216, x(94), 296)[1]
    ra_d = U(cap((x(90), 220), (x(84), 294), 3.0, 5.0), ell(x(90), 219, 3.6, 2.4), k=2)
    ra_t = seg(x(90), 220, x(84), 294)[1]
    a = long_bone(ul_d, ul_t, wall_mid=1.6, ends=0.45)
    b = long_bone(ra_d, ra_t, wall_mid=1.6, ends=0.45)
    dens = np.clip(np.maximum(a, b) + a * b * 0.35, 0, 1)
    dens = np.maximum(dens, hand(x))
    return dens


HAND = 1.5                     # hand drawn this much bigger than the sketch coordinates below
WRIST = (89.0, 299.0)


def _hs(p):
    return (WRIST[0] + (p[0] - WRIST[0]) * HAND, WRIST[1] + (p[1] - WRIST[1]) * HAND)


def _finger(x, pts, radii):
    """A chain of small long bones through pts (patient-right sketch coordinates), with joint gaps."""
    dens = np.zeros_like(xx)
    pts = [_hs(p) for p in pts]
    for k in range(len(pts) - 1):
        (ax_, ay_), (bx_, by_) = pts[k], pts[k + 1]
        ln = np.hypot(bx_ - ax_, by_ - ay_)
        ux, uy = (bx_ - ax_) / ln, (by_ - ay_) / ln
        a = (ax_ + ux * 0.8, ay_ + uy * 0.8)                   # leave a joint gap at each end
        b = (bx_ - ux * 0.8, by_ - uy * 0.8)
        r0, r1 = radii[k][0] * HAND, radii[k][1] * HAND
        shaft = cap((x(a[0]), a[1]), (x(b[0]), b[1]), r0 * 0.78, r1 * 0.72)
        base = ell(x(a[0] + ux * r0 * 0.5), a[1] + uy * r0 * 0.5, r0, r0 * 0.8)
        head = ell(x(b[0] - ux * r1 * 0.5), b[1] - uy * r1 * 0.5, r1 * 0.95, r1 * 0.85)
        d = U(shaft, base, head, k=1.0)
        t = seg(x(a[0]), a[1], x(b[0]), b[1])[1]
        dens = np.maximum(dens, long_bone(d, t, wall_mid=0.9, wall_end=0.5, canal=0.26, ends=0.46, end_len=0.2))
    return dens


def hand(x):
    """Palm toward the film, thumb out to the side (lateral). Sketch coordinates for the right
    hand, scaled up by HAND round the wrist."""
    dens = np.zeros_like(xx)
    # Carpals: two rows of small rounded bones, packed, with thin gaps
    carpals = [(83.5, 301.5, 2.5, 2.1), (88.3, 301, 2.4, 2.2), (92.6, 301.5, 2.1, 1.9), (96.2, 302, 1.5, 1.5),
               (81.8, 306.5, 2.1, 2.3), (85.8, 306.8, 1.9, 2.2), (90.3, 306.8, 2.3, 2.3), (94.7, 306.6, 2.3, 2.2)]
    rng = np.random.default_rng(77)
    for cx, cy, rx, ry in carpals:
        c = _hs((cx, cy))
        cd = ell(x(c[0]), c[1], rx * HAND * 1.08, ry * HAND * 1.02, rng.uniform(-0.5, 0.5))
        cd = cd + (noise(6, 80 + int(cx))[..., ] - 0.5) * 1.2
        dens = np.maximum(dens, bone(cd, 0.8, 0.4, 0.6))
    # Metacarpals: five long bones fanning out across the palm
    mc = [((80.5, 308.5), (74.5, 319)),                               # thumb, angled out
          ((83.5, 309.5), (81.8, 324)), ((88, 309.5), (87.8, 325)), ((92.4, 309.5), (93.6, 324)), ((96, 309), (98.6, 322))]
    for k, (a, b) in enumerate(mc):
        r = (1.8, 1.5) if k == 0 else (1.6, 1.45)
        dens = np.maximum(dens, _finger(x, [a, b], [r]))
    # Phalanges: three per finger, two for the thumb
    dens = np.maximum(dens, _finger(x, [(74.5, 319), (71.6, 324.5), (69.8, 329)], [(1.35, 1.15), (1.15, 0.9)]))
    lengths = [(7.5, 4.6, 3.4), (8.2, 5.2, 3.6), (7.8, 5.0, 3.5), (6.2, 3.8, 3.0)]
    for f, (a, b) in enumerate(mc[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = np.hypot(dx, dy)
        dx, dy = dx / n, dy / n
        pts = [b]
        p = b
        for ln in lengths[f]:
            p = (p[0] + dx * ln, p[1] + dy * ln)
            pts.append(p)
        dens = np.maximum(dens, _finger(x, pts, [(1.3, 1.15), (1.1, 0.95), (0.9, 0.7)]))
    # Sesamoid at the thumb joint
    c = _hs((75.6, 318.2))
    dens = np.maximum(dens, bone(ell(x(c[0]), c[1], 1.2, 1.2), 0.5, 0.5))
    return dens


def femur(s):
    x = side_x(s)
    head = ell(x(130), 322, 9.2, 9.2)
    neck = cap((x(130), 322), (x(119), 333), 5.4, 6.4)
    gtroch = ell(x(113), 333, 6.5, 8)
    ltroch = ell(x(125), 345, 3, 3.6)
    shaft = cap((x(119), 340), (x(126), 426), 7.4, 6.6)
    t = seg(x(119), 334, x(126), 436)[1]
    condyles = U(ell(x(119), 436, 8, 7), ell(x(134), 436, 8, 7), ell(x(126), 428, 12, 7), k=3)
    notch = ell(x(126.5), 442, 3, 4)
    d = U(U(head, neck, k=3), gtroch, ltroch, shaft, k=5)
    d = U(d, condyles, k=6)
    d = np.maximum(d, -notch)
    dens = long_bone(d, t, wall_mid=3.0, ends=0.5, end_len=0.16)
    # Fovea and the compression trabeculae down the neck
    dens *= 1 - 0.3 * smooth(1, -1, ell(x(133), 321, 2, 2))
    dens = np.maximum(dens, edge(polyline_d([(x(126), 318), (x(120), 334), (x(117), 346)], 0), 0.8) * 0.4 * smooth(0.5, -0.5, d))
    # Kneecap seen through the femur
    pat = ell(x(126.5), 430, 6, 7.5)
    dens = np.maximum(dens, smooth(1, -2, pat) * 0.3 + edge(pat, 0.8) * 0.25)
    return dens


def tibia(s):
    x = side_x(s)
    plateau = np.maximum(np.abs(xx - x(126)) - 12, np.abs(yy - 449) - 3.2) - 1.2
    spikes = U(ell(x(124), 445.5, 1.6, 2.4), ell(x(128.5), 445.5, 1.6, 2.4))
    shaft = cap((x(126), 452), (x(124.5), 524), 6.4, 5.0)
    t = seg(x(126), 446, x(124.5), 534)[1]
    plafond = np.maximum(np.abs(xx - x(124.5)) - 7.5, np.abs(yy - 529) - 3.5) - 1.2
    mall = ell(x(118), 533, 3.2, 5)
    d = U(U(plateau, spikes, k=1.5), shaft, plafond, k=5)
    d = U(d, mall, k=2)
    dens = long_bone(d, t, wall_mid=2.6, ends=0.48, end_len=0.12)
    fib = U(cap((x(136), 455), (x(134), 530), 2.3, 2.3), ell(x(136.5), 454, 3.4, 3), ell(x(134), 534, 3, 5.5), k=2)
    ft = seg(x(136), 452, x(134), 538)[1]
    f = long_bone(fib, ft, wall_mid=1.0, ends=0.42)
    dens = np.clip(np.maximum(dens, f) + dens * f * 0.3, 0, 1)
    # Ankle and foot (AP): talus dome, then metatarsals and toes coming toward us
    dens = np.maximum(dens, bone(ell(x(125), 539, 7.5, 3.6), 0.9, 0.42, 0.5))
    dens = np.maximum(dens, bone(ell(x(124), 545, 9, 3), 0.8, 0.35, 0.5) * 0.8)
    for k in range(5):
        tx = x(116.5 + k * 4.0)
        bd = cap((x(122 + k * 1.2), 546), (tx, 553), 1.5, 1.3)
        dens = np.maximum(dens, long_bone(bd, seg(x(122 + k * 1.2), 546, tx, 553)[1], wall_mid=0.6, wall_end=0.45, canal=0.3))
        dens = np.maximum(dens, bone(ell(tx, 556, 1.4, 1.5), 0.5, 0.42))
    return dens


if __name__ == "__main__":
    flesh()
    organs()
    skull()
    spine()
    ribs()
    pelvis()
    for s, side in ((1, "r"), (-1, "l")):
        save("bone_%s_humerus" % side, humerus(s))
        save("bone_%s_forearm" % side, forearm(s))
        save("bone_%s_femur" % side, femur(s))
        save("bone_%s_tibia" % side, tibia(s))
