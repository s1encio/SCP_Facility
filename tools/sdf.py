"""Tiny numpy signed-distance-field renderer for realistic sprites.

Models are built from SDF primitives (spheres, ellipsoids, tapered capsules,
rounded boxes, cylinders...) blended with smooth unions. Each part has a
material: a function giving albedo, specular strength, roughness and a
subsurface (skin) amount from the hit position and normal.

The camera is orthographic and looks at the model from the front and above,
like the oblique view the game uses for furniture. Lighting: warm key light
from the top-left, cool fill from the right, sky ambient, rim light, raymarched
soft shadows, SDF ambient occlusion, Blinn-Phong specular, and a soft contact
shadow (plus optional stains) on the floor.
"""
import numpy as np
from PIL import Image, ImageFilter

# ---------------------------------------------------------------- maths

def V(*a):
    return np.array(a, np.float32)


def length(p):
    return np.sqrt(np.sum(p * p, axis=-1))


def normalize(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-8)


def clamp(x, a=0.0, b=1.0):
    return np.clip(x, a, b)


def smoothstep(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a * (1 - t) + b * t


def rot_x(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], np.float32)


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], np.float32)


def rot_z(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], np.float32)


# ---------------------------------------------------------------- noise

def _hash(ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 73856093) ^ (iy.astype(np.int64) * 19349663) ^ (iz.astype(np.int64) * 83492791) \
        ^ (seed * 2654435761)
    h = (h ^ (h >> 13)) * 1274126177
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF).astype(np.float32) / float(0xFFFFFF)


def vnoise(p, seed=0):
    """Smooth 3D value noise in [0, 1]."""
    fl = np.floor(p)
    f = p - fl
    f = f * f * (3 - 2 * f)
    i = fl.astype(np.int64)
    out = 0.0
    for dz in (0, 1):
        for dy in (0, 1):
            for dx in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) \
                    * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * _hash(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out


def fbm(p, octaves=4, seed=0, gain=0.5):
    a, s, tot = 0.5, 1.0, 0.0
    out = 0.0
    for o in range(octaves):
        out = out + a * vnoise(p * s, seed + o * 7)
        tot += a
        a *= gain
        s *= 2.03
    return out / tot


# ---------------------------------------------------------------- primitives

def sphere(c, r):
    c = V(*c)
    return lambda p: length(p - c) - r


def ellipsoid(c, r, R=None):
    c, r = V(*c), V(*r)

    def f(p):
        q = p - c
        if R is not None:
            q = q @ R
        k0 = length(q / r)
        k1 = length(q / (r * r))
        return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)
    return f


def cone(a, b, r1, r2):
    """Capsule from a (radius r1) to b (radius r2): a tapered limb."""
    a, b = V(*a), V(*b)
    ba = b - a
    l2 = float(ba @ ba)
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2

    def f(p):
        pa = p - a
        y = pa @ ba
        z = y - l2
        x2v = pa * l2 - y[..., None] * ba
        x2 = np.sum(x2v * x2v, axis=-1)
        y2 = y * y * l2
        z2 = z * z * l2
        k = np.sign(rr) * rr * rr * x2
        d1 = np.sqrt(x2 + z2) * il2 - r2
        d2 = np.sqrt(x2 + y2) * il2 - r1
        d3 = (np.sqrt(x2 * a2 * il2) + y * rr) * il2 - r1
        return np.where(np.sign(z) * a2 * z2 > k, d1, np.where(np.sign(y) * a2 * y2 < k, d2, d3))
    return f


def box(c, b, r=0.0, R=None):
    c, b = V(*c), V(*b)

    def f(p):
        q = p - c
        if R is not None:
            q = q @ R
        q = np.abs(q) - (b - r)
        return length(np.maximum(q, 0)) + np.minimum(np.max(q, axis=-1), 0) - r
    return f


def cylinder(c, r, h, axis=1, R=None, rr=0.0):
    """Capped cylinder centred at c, radius r, half height h along axis (0 x, 1 y, 2 z)."""
    c = V(*c)
    others = [i for i in range(3) if i != axis]

    def f(p):
        q = p - c
        if R is not None:
            q = q @ R
        d0 = np.sqrt(q[..., others[0]] ** 2 + q[..., others[1]] ** 2) - (r - rr)
        d1 = np.abs(q[..., axis]) - (h - rr)
        return np.minimum(np.maximum(d0, d1), 0) + np.sqrt(np.maximum(d0, 0) ** 2 + np.maximum(d1, 0) ** 2) - rr
    return f


def torus(c, R0, r, axis=1):
    c = V(*c)
    others = [i for i in range(3) if i != axis]

    def f(p):
        q = p - c
        a = np.sqrt(q[..., others[0]] ** 2 + q[..., others[1]] ** 2) - R0
        return np.sqrt(a * a + q[..., axis] ** 2) - r
    return f


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = clamp(0.5 + 0.5 * (b - a) / k)
    return mix(b, a, h) - k * h * (1 - h)


def displaced(fn, amp, freq, seed=0, octaves=3):
    """Rough surface (concrete, rot): pushes the surface in and out with fbm."""
    return lambda p: fn(p) + amp * (fbm(p * freq, octaves, seed) - 0.5)


def subtract(a, b, k=0.0):
    return lambda p: -smin(-a(p), b(p), k) if k > 0 else np.maximum(a(p), -b(p))


# ---------------------------------------------------------------- model

class Model:
    """parts: [(sdf, material, blend)] - blend is the smooth-union radius with what came before."""

    def __init__(self):
        self.parts = []
        self.ground = None     # fn(xz points) -> (rgb, alpha, gloss) stains on the floor
        self.overlay = None    # fn(ro, rd) -> (rgba) drawn over the render (glass)

    def add(self, sdf, mat, blend=0.0):
        self.parts.append((sdf, mat, blend))
        return self

    def dist(self, p):
        d = None
        for f, _m, k in self.parts:
            di = f(p)
            d = di if d is None else smin(d, di, k)
        return d

    def material_ids(self, p):
        ds = np.stack([f(p) for f, _m, _k in self.parts], axis=-1)
        return np.argmin(ds, axis=-1)


# ---------------------------------------------------------------- materials

def mat(albedo, spec=0.25, rough=0.5, sss=0.0, tex=None, bump=None):
    """tex(p, n, albedo) -> albedo array: surface pattern on top of the base colour.
    bump: (amplitude, frequency, seed) - fine surface relief (pores, pits, weave, wrinkles)
    that tilts the shading normal without changing the shape."""
    def f(p, n):
        a = np.broadcast_to(np.asarray(albedo, np.float32) / 255.0, p.shape).copy()
        if tex is not None:
            a = tex(p, n, a)
        return a, spec, rough, sss
    f.bump = bump
    return f


def bump_normal(p, n, amp, freq, seed):
    """Perturbs normals by the gradient of an fbm height field (bump mapping)."""
    e = 0.35 / freq
    h0 = fbm(p * freq, 3, seed)
    g = np.stack([(fbm((p + V(e, 0, 0)) * freq, 3, seed) - h0),
                  (fbm((p + V(0, e, 0)) * freq, 3, seed) - h0),
                  (fbm((p + V(0, 0, e)) * freq, 3, seed) - h0)], axis=-1) / e
    g = g / freq                     # slope of a unit-height bump field, scale-free
    g = g - np.sum(g * n, axis=-1, keepdims=True) * n
    return normalize(n - amp * g)


# ---------------------------------------------------------------- renderer

def render(model, out_path, width=1.1, size=192, ss=2, tilt=36.0, feet=0.93, outline=0.55,
           shadow_alpha=0.45, steps=140, floor_reach=None, light=(-0.4, 1.0, 0.5), exposure=1.6):
    """Renders the model to an RGBA sprite. width: world units across the sprite."""
    N = size * ss
    a = np.radians(tilt)
    d = V(0, -np.sin(a), -np.cos(a))
    right = V(1, 0, 0)
    up = V(0, np.cos(a), -np.sin(a))
    px = width / N
    ys, xs = np.mgrid[0:N, 0:N].astype(np.float32)
    sx = (xs + 0.5 - N / 2) * px
    sy = (N * feet - (ys + 0.5)) * px
    ro = sx[..., None] * right + sy[..., None] * up - d * 4.0
    ro = ro.reshape(-1, 3)
    rd = np.broadcast_to(d, ro.shape)
    n_rays = ro.shape[0]

    # Ground plane y = 0
    t_ground = (0 - ro[:, 1]) / rd[:, 1]

    # Bounding: only march rays that come near the model
    t = np.zeros(n_rays, np.float32)
    hit = np.zeros(n_rays, bool)
    alive = np.ones(n_rays, bool)
    for _ in range(steps):
        idx = np.nonzero(alive)[0]
        if len(idx) == 0:
            break
        p = ro[idx] + rd[idx] * t[idx, None]
        dist = model.dist(p)
        h = dist < 0.0008 * width
        hit[idx[h]] = True
        alive[idx[h]] = False
        t[idx] += np.where(h, 0, dist * 0.8)
        gone = t[idx] > t_ground[idx]
        alive[idx[gone]] = False
    obj = hit & (t < t_ground)

    rgb = np.zeros((n_rays, 3), np.float32)
    alpha = np.zeros(n_rays, np.float32)

    L = normalize(V(*light))
    L2 = normalize(V(0.8, 0.35, 0.3))

    def soft_shadow(p0, ldir, k=10.0):
        res = np.ones(len(p0), np.float32)
        tt = np.full(len(p0), 0.01 * width, np.float32)
        for _ in range(40):
            dd = model.dist(p0 + ldir * tt[:, None])
            res = np.minimum(res, k * dd / tt)
            tt += clamp(dd, 0.005 * width, 0.08 * width)
        return clamp(res)

    def ambient_occ(p0, n):
        occ = np.zeros(len(p0), np.float32)
        sc = 1.0
        for i in range(5):
            hh = 0.01 * width + 0.03 * width * i
            occ += (hh - model.dist(p0 + n * hh)) * sc
            sc *= 0.75
        return clamp(1 - 2.5 * occ / width * 1.1)

    # ---- object shading
    oi = np.nonzero(obj)[0]
    if len(oi):
        p = ro[oi] + rd[oi] * t[oi, None]
        e = 0.0015 * width
        n = np.stack([model.dist(p + V(e, 0, 0)) - model.dist(p - V(e, 0, 0)),
                      model.dist(p + V(0, e, 0)) - model.dist(p - V(0, e, 0)),
                      model.dist(p + V(0, 0, e)) - model.dist(p - V(0, 0, e))], axis=-1)
        n = normalize(n)
        mids = model.material_ids(p)
        alb = np.zeros_like(p)
        spec = np.zeros(len(p), np.float32)
        rough = np.zeros(len(p), np.float32)
        sss = np.zeros(len(p), np.float32)
        for k, (_f, m, _b) in enumerate(model.parts):
            sel = mids == k
            if not sel.any():
                continue
            bp = getattr(m, "bump", None)
            if bp is not None:
                n[sel] = bump_normal(p[sel], n[sel], bp[0], bp[1], bp[2])
            a_, s_, r_, ss_ = m(p[sel], n[sel])
            alb[sel] = a_
            spec[sel] = s_
            rough[sel] = r_
            sss[sel] = ss_
        sh = soft_shadow(p + n * 0.004 * width, L)
        ao = ambient_occ(p, n)
        ndl = n @ L
        diff = clamp(ndl)
        wrap = clamp((ndl + sss[:, None].squeeze() * 0.6) / (1 + sss * 0.6))
        diff = mix(diff, wrap, sss)
        fill = clamp(n @ L2)
        sky = 0.5 + 0.5 * n[:, 1]
        vdir = -d
        hv = normalize(L + vdir)
        shin = 2.0 / np.maximum(rough ** 4, 1e-3)
        sp = spec * np.power(clamp(n @ hv), np.minimum(shin, 400)) * (shin + 8) / 40.0
        fres = np.power(1 - clamp(n @ vdir), 4)
        key_col = V(1.0, 0.94, 0.85)
        light = (diff * sh)[:, None] * key_col * 1.15 \
            + (fill * 0.28)[:, None] * V(0.75, 0.82, 1.0) \
            + (sky * 0.32 * ao)[:, None] * V(0.82, 0.86, 0.95) \
            + (ao * 0.12)[:, None]
        col = alb * light
        # Skin: light bleeding through gives a warm, reddish glow in the shadows
        col += alb * (sss * (1 - diff) * 0.18)[:, None] * V(1.0, 0.45, 0.35)
        col += (sp * sh)[:, None] * key_col
        col += (fres * 0.18 * ao)[:, None] * V(0.8, 0.85, 1.0) * (0.5 + spec[:, None])
        # Cool rim light from behind, so dark models still read against dark floors
        rim = np.power(1 - clamp(n @ vdir), 3) * clamp(n @ normalize(V(0.3, 0.4, -1.0)) + 0.3)
        col += (rim * 0.35)[:, None] * V(0.7, 0.8, 1.0)
        rgb[oi] = col
        alpha[oi] = 1.0

    # ---- floor: contact shadow, sun shadow and stains
    gi = np.nonzero(~obj)[0]
    pg = ro[gi] + rd[gi] * t_ground[gi, None]
    near = model.dist(pg) < (floor_reach if floor_reach is not None else 0.6 * width)
    gi, pg = gi[near], pg[near]
    if len(gi):
        ao_g = ambient_occ(pg, np.broadcast_to(V(0, 1, 0), pg.shape).copy())
        sh_g = soft_shadow(pg + V(0, 0.002, 0), L, 6.0)
        # Fade the cast shadow out well inside the sprite frame
        fx = clamp(1 - np.abs(pg[:, 0]) / (0.46 * width)) ** 0.6
        dark = clamp((1 - ao_g) * 1.3 + (1 - sh_g) * 0.5 * fx) * shadow_alpha
        g_rgb = np.zeros((len(gi), 3), np.float32)
        g_a = dark.copy()
        if model.ground is not None:
            s_rgb, s_a, s_gloss = model.ground(pg)
            s_rgb = s_rgb * (0.55 + 0.45 * sh_g)[:, None]
            hv = normalize(L - d)
            s_rgb = s_rgb + (s_gloss * np.power(clamp(V(0, 1, 0) @ hv), 60) * 2.0)[:, None] * sh_g[:, None]
            g_rgb = mix(g_rgb, s_rgb, s_a[:, None])
            g_a = 1 - (1 - g_a) * (1 - s_a)
            g_rgb = g_rgb * (1 - dark * 0.8)[:, None] if True else g_rgb
        rgb[gi] = g_rgb
        alpha[gi] = g_a

    if model.overlay is not None:
        o_rgba = model.overlay(ro, rd, t, obj)
        oa = o_rgba[:, 3]
        rgb = mix(rgb, o_rgba[:, :3], oa[:, None])
        alpha = 1 - (1 - alpha) * (1 - oa)

    # Film-like tone curve
    rgb = 1 - np.exp(-rgb * exposure)
    rgb = np.power(clamp(rgb), 1 / 1.25)

    img = np.zeros((N, N, 4), np.float32)
    img[..., :3] = rgb.reshape(N, N, 3) * 255
    img[..., 3] = alpha.reshape(N, N) * 255
    # Thin dark outline around the solid object, so it reads on any floor
    if outline > 0:
        solid = (obj.reshape(N, N)).astype(np.uint8) * 255
        dil = np.asarray(Image.fromarray(solid).filter(ImageFilter.MaxFilter(2 * ss + 1)), np.float32) / 255.0
        ring = clamp(dil - solid / 255.0) * outline
        img[..., :3] *= (1 - ring)[..., None]
        img[..., 3] = np.maximum(img[..., 3], ring * 255)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA")
    im = im.resize((size, size), Image.LANCZOS)
    im.save(out_path)
    return im
