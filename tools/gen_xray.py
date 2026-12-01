#!/usr/bin/env python3
"""Renders the X-ray film layers for the medical window into assets/xray/.

    python3 tools/gen_xray.py

A front-on radiograph of a person (the patient's left on the viewer's right), drawn in
the 300 x 560 coordinates of scripts/ui/xray_view.gd at 2x resolution. Every bone group
and every organ is its own layer (white, density in the alpha channel) so the game can
add them up like film, tint damaged parts red, and split a broken bone in two.

Bones have bright cortical walls, a darker marrow cavity and trabecular texture at the
ends; soft tissue is faint; lungs are dark with vessel markings; the heart and liver are
dense shadows.
"""
import os

import numpy as np
from PIL import Image, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "xray")
W, H = 300, 560
R = 2                                   # pixels per logical unit
yy, xx = np.mgrid[0:H * R, 0:W * R].astype(np.float32) / R + 0.5 / R


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def noise(scale, seed):
    rng = np.random.default_rng(seed)
    small = rng.random((int(H * R / scale) + 2, int(W * R / scale) + 2)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((W * R, H * R), Image.BICUBIC)
    return np.asarray(im, np.float32) / 255.0


GRAIN = noise(1.2, 1)
TRAB = noise(2.0, 2) * 0.6 + noise(5.0, 3) * 0.4
MOTTLE = noise(14.0, 4)


def seg(ax, ay, bx, by):
    """Distance to a segment and the position along it (0-1)."""
    dx, dy = bx - ax, by - ay
    t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
    return np.hypot(xx - (ax + dx * t), yy - (ay + dy * t)), t


def ellipse_d(cx, cy, rx, ry):
    """Approximate signed distance to an ellipse (negative inside)."""
    k = np.hypot((xx - cx) / rx, (yy - cy) / ry)
    return (k - 1) * min(rx, ry)


def capsule_d(a, b, r0, r1):
    d, t = seg(a[0], a[1], b[0], b[1])
    return d - (r0 + (r1 - r0) * t), t


def union(*ds):
    return np.minimum.reduce(ds)


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def bone(d, wall=1.6, marrow=0.42, trab=0.0):
    """Density of a bone from its distance field: bright cortex, darker marrow, trabeculae."""
    inside = smooth(0.6, -0.6, d)
    depth = np.maximum(-d, 0)
    cortex = np.exp(-depth / wall)
    dens = inside * (marrow + (1 - marrow) * cortex)
    if trab > 0:
        dens = dens * (1 - trab * 0.5 + trab * TRAB)
    return np.clip(dens, 0, 1)


def ring(d, w=1.4):
    """A thin bright edge along a contour (for flat bones seen face-on)."""
    return np.exp(-(d / w) ** 2)


def save(name, dens, blur=0.6):
    if name.startswith("bone_"):
        dens = dens * 0.82
    dens = np.clip(dens, 0, 1)
    img = Image.fromarray((dens * 255).astype(np.uint8))
    if blur > 0:
        img = img.filter(ImageFilter.GaussianBlur(blur * R))
    a = np.asarray(img, np.float32) / 255.0
    a = np.clip(a * (0.96 + 0.08 * GRAIN), 0, 1)
    rgba = np.zeros((H * R, W * R, 4), np.uint8)
    rgba[..., :3] = 255
    rgba[..., 3] = (a * 255).astype(np.uint8)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(os.path.join(OUT, name + ".png"), optimize=True)
    print("wrote", name)


def mirror(fn):
    """Runs a builder for the patient's right (viewer's left) and left (viewer's right)."""
    return fn(1.0), fn(-1.0)


# ---------------------------------------------------------------- soft tissue

def flesh():
    head = ellipse_d(150, 56, 38, 44)
    neck = capsule_d((150, 92), (150, 112), 16, 18)[0]
    torso_w = np.interp(yy, [104, 120, 170, 230, 280, 330, 345], [44, 64, 66, 58, 56, 60, 50])
    torso = np.maximum(np.abs(xx - 150) - torso_w, np.maximum(104 - yy, yy - 345))
    arms = union(*[capsule_d((150 + s * 58, 116), (150 + s * 56, 212), 17, 12)[0] for s in (-1, 1)]
                 + [capsule_d((150 + s * 56, 212), (150 + s * 62, 300), 12, 9)[0] for s in (-1, 1)]
                 + [capsule_d((150 + s * 62, 300), (150 + s * 63, 340), 9, 7)[0] for s in (-1, 1)])
    legs = union(*[capsule_d((150 + s * 22, 330), (150 + s * 24, 440), 20, 12)[0] for s in (-1, 1)]
                 + [capsule_d((150 + s * 24, 440), (150 + s * 26, 532), 12, 7)[0] for s in (-1, 1)]
                 + [capsule_d((150 + s * 26, 532), (150 + s * 30, 552), 8, 6)[0] for s in (-1, 1)])
    body = smin(smin(smin(head, neck, 6), smin(torso, arms, 8), 6), legs, 8)
    inside = smooth(3, -3, body)
    depth = np.clip(-body / 14.0, 0, 1)
    dens = inside * (0.05 + 0.11 * np.sqrt(depth)) * (0.85 + 0.3 * MOTTLE)
    # Muscle shadows down the thighs and upper arms
    for s in (-1, 1):
        m = smooth(8, 0, seg(150 + s * 22, 340, 150 + s * 24, 430)[0]) * 0.05
        dens += m * inside
    # Intestines: a loose tangle of gas-filled loops (darker) in a denser abdomen
    abd = smooth(4, -6, ellipse_d(150, 266, 40, 30))
    loops = np.sin((xx - 150) * 0.32 + np.sin(yy * 0.21) * 2.2) * np.sin((yy - 260) * 0.3 + np.sin(xx * 0.18) * 2.0)
    dens += abd * (0.07 + 0.05 * loops)
    save("flesh", dens, 1.4)


def organs():
    # Brain: soft mass with faint folds
    d = ellipse_d(150, 50, 26, 27)
    folds = np.abs(np.sin(xx * 0.55 + np.sin(yy * 0.4) * 2) * np.sin(yy * 0.5 + np.sin(xx * 0.33) * 2))
    save("organ_brain", smooth(1.5, -2, d) * (0.16 + 0.08 * folds), 0.8)
    # Lungs: air is dark on film, so very low density, with branching vessel markings
    for name, s in (("organ_lung_r", -1), ("organ_lung_l", 1)):
        cx = 150 + s * 28
        top = 118
        half = np.interp(yy, [top, 135, 170, 200, 212], [4, 18, 24, 22, 10])
        shape = np.maximum(np.abs(xx - cx) - half, np.maximum(top - yy, yy - 212))
        if s > 0:   # the heart takes a notch out of the left lung
            shape = np.maximum(shape, -ellipse_d(162, 178, 16, 20))
        inside = smooth(2, -2, shape)
        vessels = np.zeros_like(xx)
        rng = np.random.default_rng(10 + s)
        hilum = (150 + s * 12, 160)
        for k in range(14):
            ang = (-0.9 + k * 0.14) * np.pi * 0.5 * (1 if s > 0 else -1) + (0 if s > 0 else np.pi)
            ln = rng.uniform(18, 34)
            ex = hilum[0] + np.cos(ang) * ln
            ey = hilum[1] + np.sin(ang) * ln * 1.3
            vd, vt = seg(hilum[0], hilum[1], ex, ey)
            vessels += np.exp(-(vd / (1.5 - vt)) ** 2) * (1 - vt) * 0.6
        save(name, inside * (0.06 + 0.16 * np.clip(vessels, 0, 1)) + ring(shape, 1.0) * 0.08, 0.7)
    # Heart: the big dense shadow left of centre
    hd = smin(ellipse_d(160, 176, 19, 23), ellipse_d(152, 150, 9, 10), 6)
    save("organ_heart", smooth(1.5, -2.5, hd) * (0.32 + 0.06 * MOTTLE), 1.0)
    # Liver: dense wedge under the right lung
    ld = np.maximum(ellipse_d(128, 222, 34, 18), yy - 244)
    save("organ_liver", smooth(1.5, -2.5, ld) * (0.28 + 0.06 * MOTTLE), 1.0)
    # Stomach: with a gas bubble at the top
    sd = ellipse_d(172, 228, 18, 13)
    gas = smooth(1, -1, ellipse_d(174, 220, 10, 5))
    save("organ_stomach", smooth(1.5, -2, sd) * (0.22 - 0.16 * gas), 0.9)
    # Kidneys: two beans by the spine
    kd = union(ellipse_d(128, 262, 7.5, 13), ellipse_d(172, 262, 7.5, 13))
    save("organ_kidneys", smooth(1, -2, kd) * 0.26, 0.8)


# ---------------------------------------------------------------- skeleton

def curve_d(pts, r):
    d = np.full_like(xx, 1e9)
    for a, b in zip(pts[:-1], pts[1:]):
        d = np.minimum(d, seg(a[0], a[1], b[0], b[1])[0])
    return d - r


def skull():
    cran = ellipse_d(150, 46, 29, 31)
    depth = np.maximum(-cran, 0)
    inside = smooth(0.6, -0.6, cran)
    # Thick outer table round the vault (fading out where the face begins), faint inside
    rim = np.exp(-depth / 2.2) * smooth(70, 56, yy)
    dens = inside * (0.1 + 0.75 * rim + 0.08 * TRAB)
    # Face: the maxilla and cheek mass, no hard outline of its own
    face = ellipse_d(150, 68, 21, 15)
    dens = np.maximum(dens, smooth(2, -4, face) * (0.2 + 0.06 * TRAB))
    # Orbits: dark sockets with bright rims
    for sx in (-1, 1):
        orb = ellipse_d(150 + sx * 11, 58, 8.2, 7.2)
        dens = dens * (1 - 0.65 * smooth(1, -2, orb)) + ring(orb, 1.1) * 0.6
    # Nasal aperture: a dark pear with a thin septum
    nas = ellipse_d(150, 72, 4.5, 6.5)
    dens = dens * (1 - 0.6 * smooth(0.5, -1.5, nas)) + ring(nas, 0.9) * 0.4
    dens = np.maximum(dens, smooth(0.8, 0, np.abs(xx - 150)) * smooth(1, -1, nas) * 0.3)
    # Cheekbones sweeping out under the orbits
    for sx in (-1, 1):
        zyg = curve_d([(150 + sx * 16, 68), (150 + sx * 24, 66), (150 + sx * 29, 62)], 1.8)
        dens = np.maximum(dens, bone(zyg, 0.8, 0.4) * 0.8)
    # Teeth: two rows of small rounded teeth, bright enamel
    for ty, h0 in ((79.5, 2.4), (85.0, 2.2)):
        for k in range(8):
            off = (k - 3.5) * 3.1
            tx = 150 + off
            tyy = ty - abs(off) * 0.12 * (1 if ty < 83 else -1)
            t_d = np.maximum(np.abs(xx - tx) - 0.9, np.abs(yy - tyy) - h0) - 0.45
            enamel = smooth(0.35, -0.35, t_d) * (0.45 + 0.45 * np.exp(-np.maximum(-t_d, 0) / 0.45))
            dens = np.maximum(dens, enamel)
    # Mandible: a U round the lower teeth, rising to the joints by the ears
    jaw = []
    for i in range(25):
        u = i / 24
        th = np.pi * u
        x = 150 - np.cos(th) * 22
        y = 70 + np.sin(th) * 23 if 0.15 < u < 0.85 else 70 + np.sin(th) * 23
        jaw.append((x, y))
    jaw = [(127, 58)] + jaw + [(173, 58)]
    jd = curve_d(jaw, 2.6)
    dens = np.maximum(dens, bone(jd, 0.9, 0.45))
    # Cervical vertebrae
    for k in range(6):
        y = 99 + k * 3.8
        cv = np.maximum(np.abs(xx - 150) - 5.5, np.abs(yy - y) - 1.3) - 0.5
        dens = np.maximum(dens, bone(cv, 0.7, 0.45) * 0.8)
    save("bone_skull", dens * 0.95)


def spine():
    dens = np.zeros_like(xx)
    y = 121.0
    k = 0
    while y < 292:
        thoracic = y < 234
        hgt = 7.4 if thoracic else 10.0
        wid = (8 + k * 0.35) if thoracic else (12 + (y - 234) * 0.06)
        body_d = np.maximum(np.abs(xx - 150) - wid, np.abs(yy - y) - hgt * 0.5) - 1.0
        dens = np.maximum(dens, bone(body_d, 1.3, 0.34, trab=0.25) * 0.8)
        for s in (-1, 1):     # pedicles seen end-on: bright little ovals
            dens = np.maximum(dens, ring(ellipse_d(150 + s * wid * 0.62, y - hgt * 0.1, 2.2, 2.6), 0.9) * 0.8)
        dens = np.maximum(dens, smooth(0.6, -0.6, ellipse_d(150, y + hgt * 0.15, 1.6, hgt * 0.35)) * 0.55)
        y += hgt + 2.4
        k += 1
    save("bone_spine", dens)


def ribs():
    dens = np.zeros_like(xx)
    for k in range(10):
        y0 = 120 + k * 10.0
        span = 22 + 17 * np.sin(np.pi * (k + 2.0) / 13)
        drop = 12 + k * 1.1
        for s in (-1, 1):
            # A hoop seen from the front: out from the spine, round the side, and back in
            # toward the sternum lower down (the anterior part fainter and thinner)
            pts = []
            for i in range(26):
                u = i / 25
                th = -np.pi / 2 + u * (np.pi / 2 + 1.15)
                pts.append((150 + s * (5 + span * np.cos(th)), y0 + drop + drop * np.sin(th) * 0.95, u))
            for a, b in zip(pts[:-1], pts[1:]):
                d = seg(a[0], a[1], b[0], b[1])[0]
                front = a[2] > 0.62
                r = 1.9 if not front else 1.4
                dens = np.maximum(dens, bone(d - r, 0.7, 0.4) * (0.75 if not front else 0.45))
            if k < 7:
                ex, ey = pts[-1][0], pts[-1][1]
                cd = seg(ex, ey, 150 + s * 6, 128 + k * 8.5)[0]
                dens = np.maximum(dens, smooth(2.2, 0.4, cd) * 0.12)
    # Sternum
    st = union(np.maximum(np.abs(xx - 150) - 6 * np.interp(yy, [114, 128, 190, 200], [1.6, 1.0, 1.0, 0.5]),
                          np.maximum(114 - yy, yy - 200)))
    dens = np.maximum(dens, bone(st, 1.4, 0.35) * 0.8)
    # Clavicles and the shoulder blades behind the ribs
    for s in (-1, 1):
        cd = union(capsule_d((150 + s * 6, 112), (150 + s * 26, 108), 3.2, 3.0)[0],
                   capsule_d((150 + s * 26, 108), (150 + s * 46, 112), 3.0, 3.4)[0])
        dens = np.maximum(dens, bone(cd, 1.0, 0.45))
        sc = np.maximum(np.maximum(-(xx - 150) * s + 26, (xx - 150) * s - 52 + (yy - 118) * 0.35),
                        np.maximum(114 - yy, yy - 178 + np.abs(xx - 150 - s * 36) * 0.6))
        dens = np.maximum(dens, (smooth(1, -1, sc) * 0.12 + ring(sc, 1.2) * 0.28) * smooth(180, 170, yy))
        glen = ellipse_d(150 + s * 47, 118, 4, 7)
        dens = np.maximum(dens, ring(glen, 1.0) * 0.5)
    save("bone_ribs", dens)


def pelvis():
    dens = np.zeros_like(xx)
    for s in (-1, 1):
        # Iliac wing: a fan of thin bone with a thick crest
        wing = ellipse_d(150 + s * 36, 298, 24, 20)
        wing = np.maximum(wing, (150 - xx) * s + 14)                       # meets the sacrum
        wing = np.maximum(wing, yy - 318 + np.clip(((xx - 150) * s - 22) * 1.4, 0, 60))  # narrows to the hip
        dens = np.maximum(dens, smooth(1, -1, wing) * (0.22 + 0.1 * TRAB) + ring(wing, 1.3) * 0.55)
        # Acetabulum socket around the femoral head
        dens = np.maximum(dens, ring(ellipse_d(150 + s * 20, 322, 11, 11), 1.6) * 0.7)
        # Pubic and ischial rami around the obturator foramen
        ob = ellipse_d(150 + s * 15, 333, 8, 10)
        rami = np.abs(ob + 3.5) - 3.0
        dens = np.maximum(dens, bone(rami, 1.0, 0.4))
    # Sacrum: a wedge between the wings, with its holes
    sac = np.maximum(np.abs(xx - 150) - np.interp(yy, [286, 330], [21, 6]), np.maximum(286 - yy, yy - 330))
    dens = np.maximum(dens, bone(sac, 1.6, 0.35, 0.5))
    for k in range(4):
        for s in (-1, 1):
            dens *= 1 - 0.5 * smooth(1, -1, ellipse_d(150 + s * (11 - k * 1.8), 294 + k * 9, 2.2, 2.2))
    dens = np.maximum(dens, bone(np.abs(xx - 150) - 1.6 + np.maximum(334 - yy, yy - 346) * 0, 0.6, 0.3)
                      * smooth(330, 334, yy) * smooth(348, 344, yy))
    save("bone_pelvis", dens)


def humerus(s):
    x = lambda v: 150 - s * (150 - v)                     # noqa: E731  (right side defined at x < 150)
    head = ellipse_d(x(108), 120, 10, 10.5)
    shaft = capsule_d((x(106), 126), (x(95), 204), 5.8, 5.0)[0]
    cond = union(ellipse_d(x(90), 210, 5.5, 5), ellipse_d(x(100), 210, 5.5, 5))
    d = smin(smin(head, shaft, 4), cond, 4)
    return bone(d, 1.5, 0.35, trab=0.4)


def forearm(s):
    x = lambda v: 150 - s * (150 - v)                     # noqa: E731
    radius = capsule_d((x(90), 218), (x(84), 296), 3.4, 4.6)[0]
    ulna = capsule_d((x(99), 214), (x(93), 298), 4.4, 3.0)[0]
    dens = np.maximum(bone(radius, 1.1, 0.35), bone(ulna, 1.1, 0.35))
    dens = np.clip(dens + bone(radius, 1.1, 0.35) * bone(ulna, 1.1, 0.35) * 0.3, 0, 1)
    # Hand: carpals, metacarpals, three phalanges per finger, thumb out to the side
    for i in range(8):
        cx = x(84 + (i % 4) * 3.6)
        cy = 302 + (i // 4) * 4.4
        dens = np.maximum(dens, bone(ellipse_d(cx, cy, 2.2, 2.0), 0.7, 0.5))
    for f in range(4):
        bx = x(83 + f * 3.8)
        ang = (f - 1.5) * 0.12 * (1 if s > 0 else -1)
        px_, py_ = bx, 309.0
        for k, ln in enumerate((13, 7.5, 5.5, 4.0)):
            if f in (0, 3) and k == 3:
                ln = 3.2
            nx_ = px_ + np.sin(ang) * ln
            ny_ = py_ + np.cos(ang) * ln
            rr = 1.6 - k * 0.15
            dens = np.maximum(dens, bone(capsule_d((px_, py_), (nx_, ny_), rr, rr * 0.85)[0], 0.6, 0.42))
            px_, py_ = nx_ + np.sin(ang) * 1.3, ny_ + np.cos(ang) * 1.3
    th = x(98)
    dens = np.maximum(dens, bone(capsule_d((th, 306), (x(104), 318), 1.8, 1.5)[0], 0.6, 0.45))
    dens = np.maximum(dens, bone(capsule_d((x(104), 320), (x(107), 330), 1.5, 1.3)[0], 0.6, 0.45))
    return dens


def femur(s):
    x = lambda v: 150 - s * (150 - v)                     # noqa: E731
    head = ellipse_d(x(130), 322, 9, 9)
    neck = capsule_d((x(130), 322), (x(118), 334), 5.5, 6.0)[0]
    troch = ellipse_d(x(114), 334, 6, 7)
    shaft = capsule_d((x(120), 338), (x(126), 430), 7.2, 6.2)[0]
    cond = union(ellipse_d(x(119), 438, 7.5, 6.5), ellipse_d(x(133), 438, 7.5, 6.5))
    d = smin(smin(smin(head, neck, 3), troch, 4), smin(shaft, cond, 5), 5)
    dens = bone(d, 1.8, 0.32, trab=0.5)
    dens = np.maximum(dens, smooth(1, -1, ellipse_d(x(126), 438, 5.5, 6.5)) * 0.35)      # kneecap
    return dens


def tibia(s):
    x = lambda v: 150 - s * (150 - v)                     # noqa: E731
    plateau = np.maximum(np.abs(xx - x(126)) - 11, np.abs(yy - 449) - 3.5) - 1.5
    shaft = capsule_d((x(126), 452), (x(124), 528), 6.0, 4.6)[0]
    mall = ellipse_d(x(120), 532, 4.5, 4)
    d = smin(smin(plateau, shaft, 6), mall, 3)
    dens = bone(d, 1.5, 0.33, trab=0.4)
    fib = capsule_d((x(136), 453), (x(133), 532), 2.6, 2.8)[0]
    dens = np.clip(np.maximum(dens, bone(fib, 0.8, 0.4)) + bone(fib, 0.8, 0.4) * dens * 0.3, 0, 1)
    # Foot seen from the front: talus, then the metatarsals and toes coming toward us
    dens = np.maximum(dens, bone(ellipse_d(x(126), 538, 7, 4), 1.0, 0.45))
    for t in range(5):
        tx = x(116 + t * 4.2)
        dens = np.maximum(dens, bone(capsule_d((x(124), 542), (tx, 552), 1.6, 1.5)[0], 0.6, 0.45))
        dens = np.maximum(dens, bone(ellipse_d(tx, 555, 1.6, 1.6), 0.5, 0.45))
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
